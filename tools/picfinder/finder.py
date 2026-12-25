"""The picture finder itself. Each public method is one tool: it takes parsed options, returns a dict."""
import hashlib
import json
import re
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

from . import cutout
from .common import PicError, log, slug
from .images import background, distance, download, fingerprint, grid, is_cutout, open_image
from .library import Library
from .ranking import match, rank, terms, usable
from .sites import Sites
from .sources import Openverse, Pinterest, read_page


def limit_size(im, longest):
    if max(im.size) > longest:
        im = im.copy()
        im.thumbnail((longest, longest), Image.LANCZOS)
    return im


def online(row):
    return bool(re.match(r"https?://", row["item"]["url"]))


class Finder:
    def __init__(self, settings):
        self.settings = settings
        self.library = Library(settings.database)
        self.pinterest, self.openverse, self.sites = Pinterest(), Openverse(), Sites(settings.cache)

    def gather(self, a, show, also):
        """Ask every source at once. Returns the pictures, best of each search first, and what failed."""
        if a.page:
            found = read_page(a.page, a.bike, self.settings.cache, phrases=[show, *also] if show else [])
            return [{**x, "about": "unsure"} for x in found], []
        name = a.bike or ""
        if a.bike and show:
            queries = [f"{name} {show}", *(f"{name} {x}" for x in also[:2])]
        elif a.bike:
            queries = [name, f"{name} side view white background", f"{name} official studio"]
        else:
            queries = [show, *also[:2]]
        if a.source == "sites" and not a.bike:
            raise PicError("the bike websites need a bike")
        jobs = [(self.pinterest, q, 50) for q in queries] if a.source in ("all", "pinterest") else []
        if a.source in ("all", "open"):
            jobs.append((self.openverse, queries[0], 20))
        log(f"searching: {' | '.join(queries)}")
        failed = []

        def search(job):
            try:
                return job[0].search(job[1], job[2])
            except Exception as e:
                failed.append(f"{type(job[0]).__name__}: {str(e)[:120]}")
                return []

        with ThreadPoolExecutor(5) as pool:
            pages = pool.submit(self.sites.pictures, a.bike, [show, *also] if show else []) if a.bike and a.source in ("all", "sites") else None
            lists = list(pool.map(search, jobs))
            from_sites, problems = pages.result() if pages else ([], [])
        if len(failed) == len(jobs) and not from_sites and (jobs or problems):
            failed += problems
            raise PicError(f"no source answered, so try again later. {failed[0]}")
        failed += problems
        found = {x["id"]: x for x in from_sites}
        for i in range(max(map(len, lists), default=0)):
            for results in lists:
                if i < len(results):
                    found.setdefault(results[i]["id"], results[i])
        return list(found.values()), failed

    def look(self, x):
        """Load a small copy to show and compare."""
        if x.get("copy") and Path(x["copy"]).exists():
            return open_image(Path(x["copy"]))
        for link in (x["thumb"], x.get("backup")):
            try:
                im = open_image(download(link)) if link else None
            except Exception:
                continue
            if im:
                if not x["width"]:
                    x["width"], x["height"] = im.size
                x["background"], x["print"] = background(im), fingerprint(im)
                im.thumbnail((480, 480))
                return im

    def find(self, a):
        show = a.show or a.query or ""
        also = [x.strip() for x in (a.also or "").split(",") if x.strip()]
        if not (a.bike or show or a.page):
            raise PicError("say what to find, with bike, show or a query")
        phrases = [show, *also] if show else []
        request = {"bike": a.bike, "show": show, "also": also, "source": a.source, "page": a.page}
        code = hashlib.sha1(json.dumps(request).encode()).hexdigest()[:6]
        path = self.settings.cache / f"request-{code}.json"

        failed, dropped = [], 0
        rejected_ids, rejected_prints = self.library.rejected()
        if a.more and path.exists():
            saved = json.loads(path.read_text())
            picks, queue = saved["picks"], saved["queue"]
        else:
            found, failed = self.gather(a, show, also)
            wanted = " ".join([a.bike or "", *phrases])
            real = [x for x in found if usable(x, wanted)]
            dropped = len(found) - len(real)
            queue = rank([x for x in real if x["id"] not in rejected_ids], a.bike, phrases)
            picks = []

        start, cells = len(picks), []
        while queue and len(cells) < a.count:
            group, queue = queue[:max(3, a.count - len(cells))], queue[max(3, a.count - len(cells)):]
            with ThreadPoolExecutor(6) as pool:
                ready = list(zip(group, pool.map(self.look, group)))
            for n, (x, im) in enumerate(ready):
                if len(cells) == a.count:
                    queue = [y for y, _ in ready[n:]] + queue
                    break
                if im and not any(distance(x["print"], p) <= 6 for p in [*rejected_prints, *(p["print"] for p in picks)]):
                    picks.append({**x, "n": len(picks) + 1})
                    cells.append((f"#{len(picks)} {x['width']}x{x['height']}", im))
        self.settings.cache.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"request": request, "picks": picks, "queue": queue}, ensure_ascii=False))

        new = picks[start:]
        status = "none" if not new else "strong" if any(x["strong"] for x in new) else "weak"
        out = {"status": status, "pics": [self.brief(x, code, a.full) for x in new]}
        if cells:
            out["preview_image"] = grid(cells, self.settings.cache / f"find-{code}-{start + 1}.jpg")
        if failed:
            out["failed_sources"] = failed
        if a.full:
            out["left_out"] = dropped
        if status == "none":
            out["hint"] = "nothing found: try other words in also, or the manufacturer's page for the bike in page"
        return out

    @staticmethod
    def brief(x, code, full):
        out = {"pick": f"{code}:{x['n']}", "title": x["title"][:60], "background": x["background"]}
        if x["bike"] != "yes":
            out["bike"] = x["bike"]
        if x.get("variant"):
            out["variant"] = x["variant"]
        if x["source"] == "official":
            out["official"] = True
        if x.get("license"):
            out["license"] = x["license"]
        if full:
            out.update({k: x.get(k) for k in ("source", "url", "page", "width", "height", "creator")})
        return out

    def from_pick(self, a):
        """The picture behind a code from find, a link, or a file on this computer."""
        if m := re.fullmatch(r"([0-9a-f]{6}):(\d+)", a.pic):
            path = self.settings.cache / f"request-{m[1]}.json"
            if not path.exists():
                raise PicError(f"unknown pick: {a.pic}. Run find again")
            saved = json.loads(path.read_text())
            item = next((x for x in saved["picks"] if x["n"] == int(m[2])), None)
            if not item:
                raise PicError(f"pick {m[1]} has no number {m[2]}")
            a.bike, a.show = a.bike or saved["request"]["bike"], a.show or saved["request"]["show"]
            return {k: item.get(k) for k in ("id", "source", "url", "backup", "page", "title", "license", "creator", "print")}
        if re.match(r"https?://", a.pic):
            url, name = a.pic, a.pic.rsplit("/", 1)[-1][:60]
        else:
            file = Path(a.pic).expanduser().resolve()
            if not file.is_file():
                raise PicError(f"not a pick, link or file: {a.pic}")
            url, name = str(file), file.stem
        return {"id": "u" + hashlib.sha1(url.encode()).hexdigest()[:12], "source": "link", "url": url, "backup": None,
                "page": url, "title": name}

    @staticmethod
    def original(item):
        """The full picture, or Pinterest's smaller copy when the full one is gone."""
        if not re.match(r"https?://", item["url"]):
            return open_image(Path(item["url"])), False
        try:
            return open_image(download(item["url"])), False
        except Exception as e:
            if not item.get("backup"):
                raise PicError(str(e), gone=True)
        try:
            return open_image(download(item["backup"])), True
        except Exception as e:
            raise PicError(str(e), gone=True)

    def make(self, item, im, no_bg, bike, show, max_size, folder):
        """Write the picture and its check image. Returns the file, the picture and notes."""
        notes = {}
        if no_bg and is_cutout(im):  # already a real cutout
            area = cutout.box(np.asarray(im.getchannel("A")))
            result, notes["already_transparent"] = im.crop(area), True
        elif no_bg:
            result, notes = cutout.remove_background(limit_size(im, 4096), self.settings.models)
        else:
            result = im
        result = limit_size(result, max_size)
        if max(result.size) < 700:
            notes["low_res"] = True
        folder = Path(folder).expanduser().resolve()
        folder.mkdir(parents=True, exist_ok=True)
        key = self.library.make_id(item, no_bg)
        name = f"{slug(' '.join(x for x in (bike, show) if x) or item['title'] or 'pic')}-{key}"
        file = folder / f"{name}{'-cutout' if no_bg else ''}.{'png' if result.mode == 'RGBA' else 'jpg'}"
        result.save(file, **({} if file.suffix == ".png" else {"quality": 95}))
        cells = [("whole", im), ("cutout", result)] if no_bg else [("whole", result)]
        check = grid(cells, self.settings.cache / f"check-{key}.jpg", 2, 560, 480)
        return file, check, result, notes

    def save(self, a):
        item = self.from_pick(a)
        im, smaller = self.original(item)
        file, check, result, notes = self.make(item, im, a.no_bg, a.bike, a.show, a.max_size, a.folder)
        key = self.library.add(item, bike=a.bike, shows=a.show or item["title"], no_bg=int(a.no_bg), width=result.width,
                               height=result.height, max_size=a.max_size, fingerprint=fingerprint(im), file=str(file))
        out = {"id": key, "file": str(file), "check_image": check, "width": result.width, "height": result.height,
               "page": item["page"], **notes}
        for k in ("license", "creator"):
            if item.get(k):
                out[k] = item[k]
        if smaller:
            out["smaller_copy"] = True
        return out

    def reject(self, a):
        done, unknown = [], []
        for key in a.pics:
            row = self.library.one(key)
            if not row and re.fullmatch(r"[0-9a-f]{6}:\d+", key):  # a pick that was never saved
                item = self.from_pick(type(a)(pic=key, bike=None, show=None))
                self.library.add(item, no_bg=0, status="rejected", fingerprint=item["print"])
                done.append(key)
            elif row:
                self.library.change(row["id"], status="rejected")
                if row["file"] and online(row):
                    Path(row["file"]).unlink(missing_ok=True)
                done.append(row["id"])
            else:
                unknown.append(key)
        if not done:
            raise PicError(f"not saved here: {', '.join(unknown)}")
        return {"rejected": done, **({"unknown": unknown} if unknown else {})}

    def get(self, a):
        def one(key):
            row = self.library.one(key)
            if not row or not row["max_size"]:  # rejected without being saved
                return {"id": key, "error": "not in the library"}
            try:
                im, _ = self.original(row["item"])
                if distance(fingerprint(im), row["fingerprint"]) > 8:
                    raise PicError("the link now shows a different picture", gone=True)
                file, _, result, _ = self.make(row["item"], im, bool(row["no_bg"]), row["bike"], row["shows"],
                                               row["max_size"], a.folder)
            except Exception as e:
                out = {"id": key, "error": str(e)[:200]}
                if getattr(e, "details", {}).get("gone"):
                    out["find_again"] = {k: v for k, v in (("bike", row["bike"]), ("show", row["shows"])) if v}
                return out
            self.library.change(row["id"], file=str(file))
            return {"id": row["id"], "file": str(file), "width": result.width, "height": result.height}

        got = [one(k) for k in a.pics]
        if all("error" in g for g in got):
            raise PicError("; ".join(f"{g['id']}: {g['error']}" for g in got), pics=got)
        return {"pics": got}

    def search_library(self, a):
        text = terms(a.query or "")
        rows = [r for r in self.library.rows("status = 'saved'")
                if (not a.bike or match(a.bike, r["bike"] or "") == "yes")
                and text <= terms(f"{r['bike'] or ''} {r['shows'] or ''} {r['item']['title']}")]
        return {"total": len(rows), "pics": [
            {"id": r["id"], "bike": r["bike"], "shows": r["shows"], "no_bg": bool(r["no_bg"]), "width": r["width"],
             "height": r["height"], "page": r["item"]["page"], **({"license": r["item"]["license"]}
                                                                  if r["item"].get("license") else {})}
            for r in rows[:a.limit]]}

    def clean(self, a):
        """Delete saved pictures in one folder. Only touches files that save or get made."""
        folder = Path(a.folder).expanduser().resolve()
        if not folder.is_dir():
            raise PicError(f"no such folder: {folder}")
        # pictures made from a file on this computer are kept
        made = {Path(r["file"]).name for r in self.library.rows("file is not null") if online(r)}
        found = [p for p in folder.rglob("*") if p.name in made and p.is_file()]
        freed = sum(p.stat().st_size for p in found)
        for file in found:
            file.unlink()
        return {"deleted": len(found), "freed_mb": round(freed / 1e6, 1)}
