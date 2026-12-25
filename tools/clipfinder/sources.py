"""Looking up videos: search, details, captions and preview sheets. Results are cached."""
import hashlib
import json
import re
import time
import urllib.request
from functools import lru_cache
from pathlib import Path

import yt_dlp

from .common import ClipError, log, run, slug

CACHE_SECONDS = 3 * 3600  # YouTube stream links expire after about 6 hours
FORMAT = ("bv*[height<=1080][protocol=https][vcodec^=avc1]/bv*[height<=1080][protocol=https]"
          "/bv*[height<=1080]/b[height<=1080]/bv*/b")
# videos that are mostly people talking
TALK_TITLES = re.compile(r"\b(podcast|giveaway|interview|reacts?|reaction|livestream|q\s?&\s?a)\b", re.I)


class QuietLogger:
    def debug(self, m): pass
    def info(self, m): pass
    def warning(self, m): pass
    def error(self, m): log(m)


def ydl(**extra):
    return yt_dlp.YoutubeDL({"quiet": True, "no_warnings": True, "logger": QuietLogger(),
                             "js_runtimes": {"node": {}}, "noplaylist": True,
                             "socket_timeout": 20, **extra})


@lru_cache(maxsize=64)
def fetch(url):
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            return urllib.request.urlopen(req, timeout=25).read()
        except Exception as e:
            if attempt == 2:
                raise ClipError(f"download failed: {e}")
            time.sleep(1.5 * (attempt + 1))


def is_local(video):
    return "://" not in video and Path(video).expanduser().is_file()


def pick_caption(d):
    """Original-language captions only: YouTube rate-limits the translated ones."""
    subs, auto = d.get("subtitles") or {}, d.get("automatic_captions") or {}
    lang = (d.get("language") or "en").split("-")[0]
    options = [(subs, k) for k in subs if k.split("-")[0] == "en"]
    options += [(subs, k) for k in subs if k.split("-")[0] == lang]
    options += [(auto, k) for k in auto if k.endswith("-orig")] + [(auto, lang)]
    for group, key in options:
        for f in group.get(key) or []:
            if f.get("ext") == "json3" and "tlang=" not in f["url"]:
                return {"lang": key.replace("-orig", ""), "auto": group is auto, "url": f["url"]}
    return None


def link(info, t):
    if info["local"] or "youtube.com/watch" not in info["page"]:
        return info["page"]
    return f"{info['page']}&t={int(t)}s"


class Sources:
    def __init__(self, settings):
        self.settings = settings

    def video_info(self, video, fresh=False):
        if is_local(video):
            p = Path(video).expanduser().resolve()
            d = json.loads(run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                "-of", "json", p]).stdout)
            return {"id": slug(p.stem), "title": p.stem, "channel": None, "page": str(p), "url": str(p),
                    "duration": float(d["format"].get("duration") or 0), "local": True,
                    "headers": {}, "chapters": [], "caption": None, "storyboard": None}
        url = f"https://www.youtube.com/watch?v={video}" if re.fullmatch(r"[\w-]{11}", video) else video
        if "://" not in url:
            raise ClipError(f"not a video id, URL or existing file: {video}")
        path = self.settings.cache / f"info-{hashlib.sha1(url.encode()).hexdigest()[:16]}.json"
        if not fresh and path.exists() and time.time() - path.stat().st_mtime < CACHE_SECONDS:
            return json.loads(path.read_text())
        try:
            with ydl(format=FORMAT) as y:
                d = y.extract_info(url, download=False)
        except yt_dlp.utils.DownloadError as e:
            raise ClipError(str(e))
        if d.get("entries"):
            d = next(iter(d["entries"]))
        boards = [f for f in d.get("formats") or [] if f.get("format_id") == "sb0" and f.get("fps")]
        board = None
        if boards:
            b = boards[0]
            board = {k: b[k] for k in ("fps", "rows", "columns", "width", "height")}
            board["pages"] = [x["url"] for x in b["fragments"]]
        info = {"id": d["id"], "title": d.get("title"), "channel": d.get("channel") or d.get("uploader"),
                "page": d.get("webpage_url") or url, "url": d.get("url"), "duration": d.get("duration") or 0,
                "ready_at": d.get("available_at") or 0,
                "headers": d.get("http_headers") or {}, "license": d.get("license"),
                "chapters": d.get("chapters") or [], "caption": pick_caption(d), "storyboard": board,
                "local": False}
        self.settings.cache.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(info))
        return info

    def words(self, info):
        """[(time, word)] from captions, or [] when the video has none."""
        cap = info.get("caption")
        if not cap:
            return []
        path = self.settings.cache / f"cap-{info['id']}-{cap['lang']}.json"
        if path.exists():
            return json.loads(path.read_text())
        out = []
        for ev in json.loads(fetch(cap["url"])).get("events", []):
            segs, t0 = ev.get("segs") or [], ev.get("tStartMs", 0)
            for s in segs:
                parts = s.get("utf8", "").split()
                for i, w in enumerate(parts):
                    # manual captions have one time per line, so spread words across it
                    spread = i * ev.get("dDurationMs", 0) / len(parts) if len(segs) == 1 else 0
                    out.append([(t0 + s.get("tOffsetMs", 0) + spread) / 1000, w])
        self.settings.cache.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(out, ensure_ascii=False))
        return out

    def search(self, query, n, max_minutes):
        key = hashlib.sha1(json.dumps([query, n, max_minutes]).encode()).hexdigest()[:16]
        path = self.settings.cache / f"search-{key}.json"
        if path.exists() and time.time() - path.stat().st_mtime < 24 * 3600:
            return json.loads(path.read_text())
        with ydl(extract_flat=True) as y:
            try:
                d = y.extract_info(f"ytsearch{min(n * 2, 50)}:{query}", download=False)
            except yt_dlp.utils.DownloadError as e:
                raise ClipError(str(e))
        out = []
        for e in d.get("entries") or []:
            if not e or not e.get("duration") or e["duration"] > max_minutes * 60:
                continue  # no duration means live or a channel
            if TALK_TITLES.search(e.get("title") or ""):
                continue
            out.append({"video": e["id"], "title": e["title"], "channel": e.get("channel"),
                        "duration": e["duration"], "views": e.get("view_count"),
                        "url": f"https://www.youtube.com/watch?v={e['id']}"})
        self.settings.cache.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(out[:n], ensure_ascii=False))
        return out[:n]
