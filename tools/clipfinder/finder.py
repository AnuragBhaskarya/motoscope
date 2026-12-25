"""The clip finder itself. Each public method is one tool: it takes parsed options, returns a dict."""
import hashlib
import json
import math
import re
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image

from . import bikes, guards
from .common import ClipError, clock, log, slug
from .cutting import (download_window, encode, fingerprints, media_length, out_path, pick_shot,
                      scene_cuts)
from .frames import clean_frames, frames, grab, grid, nearby_clean_times, thin, verify
from .library import Library, fingerprint_distance
from .ranking import rank, terms
from .sources import Sources, is_local, link

# errors that mean a video is gone for good, not just slow
GONE = re.compile(r"unavailable|private video|removed|terminated|not available|not a video id", re.I)


def brief(c):
    return {"clip": c["id"], "bike": c["bike"], "shows": c["shows"], "length": round(c["end"] - c["start"], 1),
            "times_used": c["times_used"]}


class Finder:
    def __init__(self, settings):
        self.settings = settings
        self.sources = Sources(settings)
        self.library = Library(settings.database)

    def gather(self, queries, bike, a, known):
        """Search several ways at once, keep titles that fit the bike, and load those videos."""
        with ThreadPoolExecutor(4) as pool:
            lists = list(pool.map(lambda q: self.sources.search(q, a.videos, a.max_minutes), queries))
        fresh = {}
        for i in range(max(map(len, lists), default=0)):  # best result of each query first
            for results in lists:
                if i < len(results) and results[i]["video"] not in known:
                    fresh.setdefault(results[i]["video"], results[i])
        if all(map(bikes.is_real, queries)):  # unless a game or toy was asked for
            fresh = {k: x for k, x in fresh.items() if bikes.is_real(x["title"])}
        for x in fresh.values():
            x["bike"] = bikes.match(bike, x["title"]) if bike else "yes"
        order = {"yes": 0, "comparison": 1, "unsure": 2}
        picked = sorted((x for x in fresh.values() if x["bike"] in order), key=lambda x: order[x["bike"]])
        picked = picked[:a.videos]
        log(f"reading {len(picked)} videos for: {' | '.join(queries)}")
        problems = []

        def load(x):
            try:
                info = self.sources.video_info(x["video"])
                return {"info": info, "words": [] if a.broll else self.sources.words(info), "bike": x["bike"]}
            except Exception as e:
                problems.append(str(e)[:200])

        with ThreadPoolExecutor(4) as pool:
            got = [v for v in pool.map(load, picked) if v]
        if picked and not got:
            raise ClipError(f"could not read any video: {problems[0]}")
        known.update({v["info"]["id"]: v for v in got})
        return got

    def offer(self, info, m, a):
        """Find up to three B-roll frames near a moment, best first, all checked in HD."""
        try:
            if m["said_at"] is None:  # nothing was said, so sample the video without intro and end screen
                got = clean_frames(info, info["duration"] * 0.04, info["duration"] * 0.94, 12)
                got = thin(got, 3)
            else:
                got = clean_frames(info, m["said_at"] - a.reach, m["said_at"] + a.reach, 16)
                got = sorted(got, key=lambda f: abs(f[0] - m["said_at"]))[:6]
        except Exception as e:
            log(f"no frames for {m['video']}: {e}")
            return None
        got = [f for f in got if not any(v == m["video"] and lo <= f[0] <= hi for v, lo, hi in a.avoid)]
        with ThreadPoolExecutor(2) as pool:
            hd = list(pool.map(lambda f: verify(info, f[0]), got[:3]))
        good = [(t, im) for (t, _), im in zip(got, hd) if im]
        return {**m, "times": [round(t, 1) for t, _ in good], "_shots": good} if good else None

    def accept(self, candidates, chosen, limit, known, a):
        """Check candidates in small parallel groups until there are enough."""
        queue = list(candidates)
        while queue and len(chosen) < limit:
            group, queue = queue[:max(2, limit - len(chosen))], queue[max(2, limit - len(chosen)):]
            with ThreadPoolExecutor(3) as pool:
                for m in pool.map(lambda m: self.offer(known[m["video"]]["info"], m, a), group):
                    if m and len(chosen) < limit and not any(
                            o["video"] == m["video"] and abs(o["times"][0] - m["times"][0]) < 8 for o in chosen):
                        chosen.append(m)

    def find_said(self, rounds, phrases, known, shown, a):
        """Moments near the words that were asked for, trying wider searches only when needed."""
        show = phrases[0]
        tried, chosen, want = set(), [], a.moments

        def fresh(moments, tried):
            out = []
            for m in moments:
                key = (m["video"], m["said_at"])
                if key not in tried:
                    tried.add(key)
                    out.append(m)
            return out

        for queries in rounds:
            self.gather(queries, a.bike, a, known)
            ranked = rank(list(known.values()), phrases, a.window, a.per_video)
            self.accept(fresh([m for m in ranked if m["rating"] == "strong"], tried), chosen, want, known, a)
            if chosen:
                break
        if len(chosen) < want:
            self.accept(fresh(rank(list(known.values()), phrases, a.window, a.per_video), tried),
                   chosen, want, known, a)
        if a.similar and not any(m["rating"] == "strong" for m in chosen):
            others = {}
            self.gather([f"{a.similar} {show}", f"{a.similar} review"], a.similar, a, others)
            found = [{**m, "rating": "substitute", "bike": a.similar}
                     for m in rank(list(others.values()), phrases, a.window, a.per_video)
                     if m["rating"] == "strong" and m["video"] not in known]
            known.update({k: v for k, v in others.items() if k not in known})
            extra = []
            self.accept(found, extra, max(1, want - len(chosen)), known, a)
            chosen = chosen[:want - 1] + extra if extra else chosen
        if len(chosen) < want:  # videos where nothing matching was said may still show it
            used = {m["video"] for m in chosen + shown}
            silent = [{"video": k, "title": v["info"]["title"], "channel": v["info"]["channel"],
                       "bike": v["bike"], "said_at": None, "said": "", "score": 0, "rating": "weak"}
                      for k, v in sorted(known.items(), key=lambda kv: (kv[1]["bike"] != "yes", bool(kv[1]["words"])))
                      if k not in used and v["bike"] != "comparison"]
            self.accept(silent[:want * 2], chosen, want, known, a)
        return chosen

    def broll_shots(self, info, m, a):
        """The best-looking, clearly different shots from across a video, ignoring what is said."""
        length = info["duration"]
        try:
            got = clean_frames(info, length * 0.04, length * 0.94, 18)
        except Exception as e:
            log(f"no frames for {info['id']}: {e}")
            return None
        share = len(got) / 18
        got = [f for f in got if not any(v == info["id"] and lo <= f[0] <= hi for v, lo, hi in a.avoid)]
        picked = []
        for f in sorted(got, key=lambda f: -guards.appeal(f[1])):
            if len(picked) < 4 and all(guards.different(f[1], p[1]) for p in picked):
                picked.append(f)
        if not picked:
            return None
        quality = sum(guards.appeal(im) for _, im in picked) / len(picked)
        # a video that is mostly free of faces is a better source
        return {**m, "score": round(share * quality * (1 if m["bike"] == "yes" else 0.5), 3), "_found": picked}

    def find_broll(self, known, limit, a):
        base = [{"video": k, "title": v["info"]["title"], "channel": v["info"]["channel"], "bike": v["bike"],
                 "said_at": None, "said": "", "rating": "broll"} for k, v in known.items()]
        with ThreadPoolExecutor(3) as pool:
            found = [m for m in pool.map(lambda m: self.broll_shots(known[m["video"]]["info"], m, a), base) if m]
        found.sort(key=lambda m: -m["score"])
        chosen = []
        while found and len(chosen) < limit:
            group, found = found[:limit - len(chosen)], found[limit - len(chosen):]
            jobs = [(m, f) for m in group for f in m["_found"][:3]]
            with ThreadPoolExecutor(4) as pool:
                hd = list(pool.map(lambda j: verify(known[j[0]["video"]]["info"], j[1][0]), jobs))
            for m in group:
                good = [(f[0], im) for (o, f), im in zip(jobs, hd) if o is m and im]
                m.pop("_found")
                if good:
                    chosen.append({**m, "times": [round(t, 1) for t, _ in good], "_shots": good})
        return chosen

    def find(self, a):
        show = a.broll or a.show or a.query
        if a.broll == "any":
            show = a.query or "riding"
        if not show:
            raise ClipError("say what the clip should show, with show or broll")
        also = [x.strip() for x in (a.also or "").split(",") if x.strip()]
        phrases = [show, *also]

        request = {"bike": a.bike, "show": show, "also": also, "query": a.query, "similar": a.similar,
                   "kind": "broll" if a.broll else "part"}
        code = hashlib.sha1(json.dumps(request).encode()).hexdigest()[:6]
        path = self.settings.cache / f"request-{code}.json"
        shown = json.loads(path.read_text())["moments"] if a.more and path.exists() else []
        # moments already offered, rejected before, or already cut for this project
        avoid = [(m["video"], t - 3, t + 3) for m in shown for t in m["times"]]
        a.avoid = avoid + self.library.used_up(a.project)

        name = a.bike or ""
        if a.bike:
            rounds = [[f"{name} {show}", f"{name} review"],
                      [f"{name} {x}" for x in also[:2]] + [f"{name} walkaround", f"{name} official"]]
        else:
            rounds = [[a.query or show]] + ([also[:3]] if also else [])
        known = {}
        want = a.moments
        if a.broll:
            rounds = [[f"{name} {show}".strip(), f"{name or show} cinematic 4k"]]
            if a.bike:
                rounds.append([f"{name} b roll", f"{name} walkaround", f"{name} official"])
            for queries in rounds:
                self.gather(queries, a.bike, a, known)
                chosen = self.find_broll(known, want, a)
                if chosen:
                    break
        else:
            chosen = self.find_said(rounds, phrases, known, shown, a)

        cells, result = [], []
        for n, m in enumerate(chosen, len(shown) + 1):
            got = m.pop("_shots")
            blank = Image.new("RGB", got[0][1].size)
            cells += [(f"#{n} {clock(t)}", im) for t, im in got] + [("", blank)] * (3 - len(got))
            m.pop("nth", None)
            m["n"] = n
            item = {"pick": f"{code}:{n}", "rating": m["rating"], "title": (m["title"] or "")[:60],
                    "times": [clock(t) for t in m["times"]]}
            if m["said"]:
                item["said"] = m["said"][:90]
            if m["rating"] == "broll":
                pass
            elif m["said_at"] is None:
                item["note"] = "nothing was said about it, judge by the picture"
            elif m["score"] <= 0.95:
                item["note"] = f"only part of '{m['matched']}' was said"
            elif not m["main"]:
                item["matched"] = m["matched"]
            if m["bike"] != "yes":
                item["bike"] = m["bike"]
            result.append({**item, **m, "times": item["times"], "url": link(known[m["video"]]["info"], m["times"][0])}
                          if a.full else item)
        self.settings.cache.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"request": request, "moments": shown + chosen}, ensure_ascii=False))
        ratings = [m["rating"] for m in chosen]
        status = next((x for x in ("strong", "broll", "weak", "substitute") if x in ratings), "none")
        out = {"status": status, "moments": result}
        if cells:
            out["preview_image"] = grid(cells, self.settings.cache / f"find-{code}-{len(shown) + 1}.jpg", 3)
        if status == "none":
            out["hint"] = ("no footage found: try another kind of broll, or report that there is no clip" if a.broll
                           else "nothing found: try other words in also, or a related bike in similar")
        if a.bike and not a.broll and status != "strong":
            # only a suggestion: the caller knows whether general footage suits the scene
            out["fallback"] = {"bike": a.bike, "broll": "any", **({"project": a.project} if a.project else {})}
        return out

    def from_pick(self, a):
        """Fill in the video, time and labels from a code that find returned."""
        code, _, n = a.video.partition(":")
        n, _, frame = n.partition(".")
        path = self.settings.cache / f"request-{code}.json"
        if not path.exists():
            raise ClipError(f"unknown pick: {a.video}. Run find again")
        saved = json.loads(path.read_text())
        m = next((m for m in saved["moments"] if m["n"] == int(n)), None)
        if not m:
            raise ClipError(f"pick {code} has no number {n}")
        a.video = m["video"]
        if a.at is None and a.start is None and a.end is None:
            nth = int(frame or 1)
            if not 1 <= nth <= len(m["times"]):
                raise ClipError(f"result {n} has {len(m['times'])} frames, not {nth}")
            a.at = m["times"][nth - 1]
        a.kind = saved["request"].get("kind", "part")
        # a substitute must never be saved under the name of the bike that was asked for
        a.bike = a.bike or (m["bike"] if m["rating"] == "substitute" else saved["request"]["bike"])
        a.show = a.show or saved["request"]["show"]

    def download_retry(self, info, video, start, length, out, fps):
        """Download part of a video, getting a new stream link if the saved one has expired."""
        log(f"downloading {clock(start)} to {clock(start + length)}")
        try:
            download_window(info, start, length, out, fps)
        except ClipError:
            if info["local"]:
                raise
            log("stream link failed, getting a new one")
            info = self.sources.video_info(video, fresh=True)
            download_window(info, start, length, out, fps)
        return info

    def cut(self, a):
        a.kind = "broll" if a.broll else "part"
        a.size, a.fps = a.size or self.settings.size, a.fps or self.settings.fps
        if re.fullmatch(r"[0-9a-f]{6}:\d+(\.\d+)?", a.video):
            self.from_pick(a)
        a.note = a.note or " ".join(x for x in (a.bike, a.show) if x) or None
        info = self.sources.video_info(a.video)
        exact = a.at is None
        if exact:
            if a.start is None or a.end is None:
                raise ClipError("give at, or both start and end")
            if a.end <= a.start:
                raise ClipError("end must be after start")
            lo, hi = a.start, a.end
        else:
            if a.min > a.max:
                raise ClipError("min is larger than max")
            lo, hi = max(0, a.at - a.max), a.at + a.max
        if info["duration"]:
            hi = min(hi, info["duration"])
        if hi - lo < 0.2:
            raise ClipError(f"that time is outside the video ({info['duration']}s long)")

        with tempfile.TemporaryDirectory(prefix="clipfinder-") as tmp:
            raw = Path(tmp) / "raw.mp4"
            info = self.download_retry(info, a.video, lo, hi - lo, raw, a.fps)
            total = media_length(raw)
            if total < 0.2:
                raise ClipError("no video at that time")
            cuts = [c for c in scene_cuts(raw) if 0.1 < c < total - 0.1]
            if exact:
                s, e, clean, on_target = 0, total, not cuts, True
            else:
                s, e, clean, on_target = pick_shot(cuts, total, a.at - lo, a.min, a.max)

            raw_info = {"url": str(raw), "local": True}
            with ThreadPoolExecutor(3) as pool:
                looks = list(pool.map(lambda i: grab(raw_info, s + (e - s) * (i + 0.5) / 8, 1280), range(8)))
            looks = [im for im in looks if im]
            if not looks:
                raise ClipError("could not read frames from the clip")
            if all(guards.is_blank(im) for im in looks):
                raise ClipError("rejected: the clip is blank", rejected="blank",
                                try_instead=nearby_clean_times(info, lo + s))
            face = guards.talking_head(looks)
            if face and not a.allow_faces:
                raise ClipError("rejected: a person's face is visible, so this is not B-roll",
                                rejected="face", source_start=round(lo + s, 2), source_end=round(lo + e, 2),
                                try_instead=nearby_clean_times(info, lo + s))

            still = guards.is_still(looks)
            if still and a.kind == "broll" and not a.allow_still:
                raise ClipError("rejected: nothing moves in this shot. Set allow_still to keep it",
                                rejected="still", try_instead=nearby_clean_times(info, lo + s))

            final = out_path(a.folder, a.note or info["title"], info["id"], lo + s)
            encode(raw, s, e - s, final, a.size, a.fit, a.fps)
            prints = fingerprints(raw, s, e - s)

        length = media_length(final)
        shots = [(length * f, looks[int(f * len(looks))]) for f in (0.05, 0.3, 0.6, 0.9)]
        clip = self.library.add({"source": info["page"], "video": info["id"], "start": round(lo + s, 3),
                            "end": round(lo + e, 3), "bike": a.bike, "shows": a.show or a.note or info["title"],
                            "kind": a.kind, "title": info["title"], "channel": info["channel"],
                            "license": info.get("license"), "note": a.note, "width": a.size[0],
                            "height": a.size[1], "fit": a.fit, "fps": a.fps, "fingerprint": prints,
                            "file": str(final)}, a.project)
        self.settings.cache.mkdir(parents=True, exist_ok=True)
        check = grid(shots, self.settings.cache / f"check-{clip}.jpg")
        result = {"clip": clip, "file": str(final), "check_image": check, "length": round(length, 2),
                  "single_shot": clean, "on_target": on_target, "face_visible": face, "still_image": still,
                  "source_start": round(lo + s, 2), "source_end": round(lo + e, 2), "title": info["title"],
                  "channel": info["channel"], "license": info.get("license"), "url": link(info, lo + s)}
        if a.full:
            return result
        short = {k: result[k] for k in ("clip", "file", "check_image", "length")}
        # mention only what is unusual
        if not clean:
            short["single_shot"] = False
        if not on_target:
            short["on_target"] = False
        if face:
            short["face_visible"] = True
        if result["still_image"]:
            short["still_image"] = True
        return short

    def marked(self, a, status):
        done, unknown = self.library.mark(a.clips, status)
        if not done:
            raise ClipError(f"not in the library: {', '.join(unknown)}")
        return {status: done, **({"unknown": unknown} if unknown else {})}

    def approve(self, a):
        return self.marked(a, "approved")

    def reject(self, a):
        files = [c["file"] for c in map(self.library.find_one, a.clips) if c and c["file"] and not is_local(c["source"])]
        out = self.marked(a, "rejected")
        for file in files:
            Path(file).unlink(missing_ok=True)
        return out

    def fetch_clip(self, c, a):
        """Download a library clip again and confirm it is still the same shot."""
        info = self.sources.video_info(c["source"])
        size_, fit = a.size or (c["width"], c["height"]), a.fit or c["fit"]
        length = c["end"] - c["start"]
        if info["duration"] and c["end"] > info["duration"] + 1:
            raise ClipError("the video is now shorter than this clip", gone=True)
        with tempfile.TemporaryDirectory(prefix="clipfinder-") as tmp:
            raw = Path(tmp) / "raw.mp4"
            info = self.download_retry(info, c["source"], c["start"], length, raw, c["fps"])
            prints = fingerprints(raw)
            if c["fingerprint"] and fingerprint_distance(c["fingerprint"], prints) > 12:
                raise ClipError("the video has changed: this is no longer the same shot", gone=True)
            final = out_path(a.folder, c["note"] or c["shows"], c["video"], c["start"])
            encode(raw, 0, length, final, size_, fit, c["fps"])
        self.library.change(c["id"], fingerprint=prints, file=str(final), confirmed=time.time())
        return final

    def get(self, a):
        def one(key):
            c = self.library.find_one(key)
            if not c:
                return {"clip": key, "error": "not in the library"}
            try:
                final = self.fetch_clip(c, a)
            except Exception as e:
                out = {"clip": key, "error": str(e)[:200]}
                if getattr(e, "details", {}).get("gone") or GONE.search(str(e)):
                    self.library.change(c["id"], status="gone")
                    # never swap in another clip: say what was lost, so the caller can search again
                    out.update(gone=True, find_again={
                        **({"bike": c["bike"]} if c["bike"] else {}),
                        "broll" if c["kind"] == "broll" else "show" if c["bike"] else "query": c["shows"]})
                return out
            if a.project:
                self.library.record_use(c["id"], a.project)
            return {"clip": c["id"], "file": str(final), "length": round(media_length(final), 2)}

        with ThreadPoolExecutor(2) as pool:
            got = list(pool.map(one, a.clips))
        if all("error" in g for g in got):
            raise ClipError("; ".join(f"{g['clip']}: {g['error']}" for g in got), clips=got)
        return {"clips": got}

    def search_library(self, a):
        text = a.query or ""
        found = self.library.approved(lambda c: (not a.bike or bikes.match(a.bike, c["bike"] or "") == "yes")
                                 and terms(text) <= terms(f"{c['bike'] or ''} {c['shows']} {c['note'] or ''} {c['kind']}"))
        return {"total": len(found), "clips": [
            {**brief(c), **({"source": f"{c['source']}", "start": c["start"], "end": c["end"], "channel": c["channel"],
                             "title": c["title"], "license": c["license"]} if a.full else {})}
            for c in found[:a.limit]]}

    def clean(self, a):
        """Delete copies of approved and rejected clips in one folder. Only touches files that cut or get made."""
        folder = Path(a.folder).expanduser().resolve()
        if not folder.is_dir():
            raise ClipError(f"no such folder: {folder}")
        # clips whose source is on this computer are kept
        made = {Path(c["file"]).name for c in self.library.with_files() if not is_local(c["source"])}
        found = [p for p in folder.rglob("*.mp4") if p.name in made]
        freed = sum(p.stat().st_size for p in found)
        for path in found:
            path.unlink()
        return {"deleted_clips": len(found), "freed_mb": round(freed / 1e6, 1)}

    def preview(self, a):
        info = self.sources.video_info(a.video)
        end = a.end if a.end is not None else info["duration"]
        got = frames(info, a.start, end, a.frames)
        path = self.settings.cache / f"preview-{slug(info['id'])}-{int(a.start)}-{int(end)}-{a.frames}{'-all' if a.all else ''}.jpg"
        clean, hidden = [f for f in got if guards.usable(f[1])], []
        if not a.all:
            hidden = [clock(t) for t, im in got if not guards.usable(im)]
            got = clean
            if not got:
                raise ClipError("no B-roll here: every frame shows a face or is blank", rejected="face")
        return {"video": info["id"], "title": info["title"], "duration": info["duration"],
                "preview_image": grid(got, path, 6 if len(got) > 16 else 4),
                "clean_times": [clock(t) for t, _ in clean], "hidden_times": hidden}

    def read(self, a):
        info = self.sources.video_info(a.video)
        lines, end = [], a.end if a.end is not None else math.inf
        for t, w in self.sources.words(info):
            if a.start <= t <= end:
                if not lines or t - lines[-1]["at"] >= 6:
                    lines.append({"at": round(t, 1), "text": w})
                else:
                    lines[-1]["text"] += " " + w
        return {"video": info["id"], "title": info["title"], "duration": info["duration"],
                "language": (info["caption"] or {}).get("lang"),
                "chapters": [{"at": c["start_time"], "title": c.get("title")} for c in info["chapters"]],
                "lines": lines}

    def search(self, a):
        return {"results": self.sources.search(a.query, a.videos, a.max_minutes)}
