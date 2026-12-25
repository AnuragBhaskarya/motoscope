"""Where pictures come from. Every source returns a list of the same kind of dict:

id, url (full size), thumb, backup, width, height, title, text (everything written about it), page,
source, domain, ai, and license when it is known.
"""
import hashlib
import html
import json
import re
import threading
import time
import urllib.parse
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser

import requests

from .common import PicError
from .images import background, download, fetch, fingerprint, peek, size_of
from .ranking import match, shown

BROWSER = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) "
                         "Chrome/140.0 Safari/537.36", "Accept-Language": "en-IN,en;q=0.9"}

# the plain name: some sites stall for ones that pretend to be a browser
AGENT = {"User-Agent": "picfinder/1.0", "Accept-Language": "en-IN,en;q=0.9"}
# parts of a page that are not pictures of a bike
JUNK = re.compile(r"logo|icon|badge|sprite|app-?store|google-?play|qr-?code|\bflag|award|offer|\bprice|\bemi\b|avatar"
                  r"|author|dealer|coupon|placeholder|loader|arrow|social|facebook|instagram|youtube|whatsapp|insurance", re.I)


class Pinterest:
    """Anonymous pin search."""
    root = "https://in.pinterest.com"

    def __init__(self):
        self.session, self.token, self.started = None, None, 0
        self.lock = threading.Lock()

    def start(self, fresh=False):
        with self.lock:  # searches run side by side and share one session
            if self.token and not fresh and time.time() - self.started < 600:
                return
            self.session = requests.Session()
            for path in ("/", "/search/pins/?q=motorcycle&rs=typed"):
                page = self.session.get(self.root + path, headers=BROWSER, timeout=20)
                found = re.search(r'"csrfToken"\s*:\s*"([^"]+)"', page.text)
                self.token = self.session.cookies.get("csrftoken") or (found[1] if found else None)
                if self.token:
                    self.started = time.time()
                    return
            raise PicError("Pinterest did not start a session")

    def request(self, query, limit):
        source = f"/search/pins/?q={urllib.parse.quote(query)}&rs=typed"
        options = {"query": query, "scope": "pins", "rs": "typed", "source_url": source, "page_size": limit,
                   "auto_correction_disabled": True, "redux_normalize_feed": True}
        return self.session.get(
            f"{self.root}/resource/BaseSearchResource/get/", timeout=15,
            params={"source_url": source, "data": json.dumps({"options": options, "context": {}}),
                    "_": int(time.time() * 1000)},
            headers={**BROWSER, "Accept": "application/json", "Referer": self.root + source,
                     "X-Pinterest-AppState": "active", "X-Pinterest-PWS-Handler": "www/search/[scope].js",
                     "X-Pinterest-Source-Url": source, "X-Requested-With": "XMLHttpRequest",
                     "X-CSRFToken": self.token})

    def search(self, query, limit=50):
        self.start()
        r = self.request(query, limit)
        if r.status_code in (401, 403):
            self.start(fresh=True)
            r = self.request(query, limit)
        if r.status_code != 200:
            raise PicError(f"Pinterest answered {r.status_code}")
        results = ((r.json().get("resource_response") or {}).get("data") or {}).get("results") or []
        return [x for x in map(self.read, results) if x]

    @staticmethod
    def read(pin):
        images = (pin.get("images") or {}) if isinstance(pin, dict) else {}
        full = images.get("orig") or images.get("736x")
        if not full or not pin.get("id") or full["url"].lower().endswith(".gif"):
            return None
        said = [pin.get(k) or "" for k in ("grid_title", "title", "seo_alt_text", "auto_alt_text", "description")]
        link = pin.get("link") or ""
        return {"id": f"p{pin['id']}", "source": "pinterest", "url": full["url"],
                "thumb": (images.get("474x") or images.get("736x") or full)["url"],
                "backup": (images.get("736x") or {}).get("url"),
                "width": int(full.get("width") or 0), "height": int(full.get("height") or 0),
                "title": next((s.strip() for s in said if s.strip()), ""),
                "text": " | ".join([*said, urllib.parse.unquote(urllib.parse.urlparse(link).path)]),
                "page": link or f"https://www.pinterest.com/pin/{pin['id']}/",
                "domain": pin.get("domain") or "",
                # Pinterest codes pictures made or changed with AI or design tools. Real photos rarely have one
                "ai": pin.get("digital_media_source_type") is not None}


class Openverse:
    """Openly licensed photos from Flickr, Wikimedia and others that may be edited and used commercially."""

    def search(self, query, limit=20):
        r = requests.get("https://api.openverse.org/v1/images/", timeout=20, headers={"User-Agent": "picfinder/1.0"},
                         params={"q": query, "page_size": min(limit, 20), "license_type": "commercial,modification"})
        if r.status_code != 200:
            raise PicError(f"Openverse answered {r.status_code}")
        return [{"id": f"o{x['id']}", "source": "openverse", "url": x["url"], "thumb": x["url"],
                 "backup": x.get("thumbnail"), "width": x.get("width") or 0, "height": x.get("height") or 0,
                 "title": x.get("title") or "", "domain": x.get("source") or "", "ai": False,
                 "text": " | ".join([x.get("title") or "", *(t["name"] for t in x.get("tags") or [])]),
                 "page": x.get("foreign_landing_url") or x["url"], "creator": x.get("creator"),
                 "license": f"{x['license']} {x.get('license_version') or ''}".strip()}
                for x in r.json().get("results", []) if x.get("url")]


class PageReader(HTMLParser):
    """Collects picture links and their descriptions."""

    def __init__(self, base):
        super().__init__()
        self.base, self.found = base, {}

    def add(self, url, text=""):
        url = urllib.parse.urljoin(self.base, html.unescape(url.strip()))
        if url.startswith("http") and not re.search(r"\.(svg|gif|ico|js|css)(\?|$)", url, re.I):
            self.found[url] = self.found.get(url) or text

    def handle_starttag(self, tag, attrs):
        a = {k: v or "" for k, v in attrs}
        if tag == "meta" and a.get("property", a.get("name")) in ("og:image", "twitter:image"):
            self.add(a.get("content", ""))
        if tag in ("img", "source"):
            text = a.get("alt") or a.get("title") or ""
            sizes = re.findall(r"(\S+)\s+([\d.]+)[wx]", a.get("srcset") or a.get("data-srcset") or "")
            if sizes:  # only the largest version of each picture
                self.add(max(sizes, key=lambda s: float(s[1]))[0].lstrip(","), text)
                return
            for k in ("data-src", "data-original", "data-lazy-src", "src"):
                if a.get(k) and not a[k].startswith("data:"):
                    self.add(a[k], text)
                    return


def said_by(link, text):
    """What a picture's description and file name say, without codes that only look like model numbers."""
    name = urllib.parse.unquote(urllib.parse.urlparse(link).path.rsplit("/", 1)[-1])
    name = re.sub(r"\d+x\d+|(?<![a-z0-9])[a-f0-9]{9,}(?![a-z0-9])|media_\w+|\d{5,}|%\w\w", " ", name, flags=re.I)
    return f"{text} | {name}"


def read_page(url, bike=None, cache=None, limit=30, bigger=None, wait=lambda: None,
              phrases=()):
    """The large pictures on a web page, such as a manufacturer's page for a bike. Pictures described as
    another bike are left out, and ones that mention a wanted phrase are read first. bigger is a [pattern, replacement] that turns small copies into large ones."""
    if not re.match(r"https?://", url):
        url = "https://" + url
    saved = cache / "pages" / f"{hashlib.sha1(f'{url}|{bike}|{limit}|{list(phrases)}'.encode()).hexdigest()[:16]}.json" if cache else None
    if saved and saved.exists() and time.time() - saved.stat().st_mtime < 7 * 86400:
        return json.loads(saved.read_text())
    wait()
    r = fetch(url, headers=AGENT)
    if r.status_code != 200:
        raise PicError(f"{urllib.parse.urlparse(url).netloc} answered {r.status_code}")
    reader = PageReader(r.url)
    reader.feed(r.text)
    # pages built by scripts keep their picture links in the script
    for link in re.findall(r'https?:(?:\\?/){2}[^\s"\'<>()\\]+?(?:\\/[^\s"\'<>()\\]+?)*\.(?:jpe?g|png|webp|avif)', r.text):
        reader.add(link.replace("\\/", "/"))
    order, links = {"yes": 0, "unsure": 1, "no": 2}, {}
    for link, text in reader.found.items():
        if "/_next/image" in link:  # a resized copy that names its original
            link = urllib.parse.parse_qs(urllib.parse.urlparse(link).query).get("url", [link])[0]
            link = urllib.parse.urljoin(r.url, link)
        said = said_by(link, text)
        about = match(bike, said) if bike else "yes"
        if about != "no" and not JUNK.search(said):
            large = re.sub(bigger[0], bigger[1], link) if bigger else link
            links.setdefault(large, ((-shown(phrases, said), order[about]), link, text, said))
    links = sorted(links.items(), key=lambda x: x[1][0])[:limit]

    def load(item):
        large, (_, link, text, said) = item
        key = "w" + hashlib.sha1(large.encode()).hexdigest()[:12]
        note = cache / "thumbs" / f"{key}.json" if cache else None
        if note and note.exists():  # seen before, perhaps by a search that ran out of time
            x = json.loads(note.read_text())
        else:
            try:
                size, im = peek(download(link))
            except Exception:
                return None
            if large != link:  # only the start of the large one is needed to know its size
                larger = size_of(large)
                size, large = (larger, large) if larger and larger[0] >= size[0] else (size, link)
            x = {"url": large, "width": size[0], "height": size[1], "background": background(im),
                 "print": fingerprint(im)}
            if note:
                copy = note.with_suffix(".png" if im.mode == "RGBA" else ".jpg")
                copy.parent.mkdir(parents=True, exist_ok=True)
                im.save(copy)
                x["copy"] = str(copy)
                note.write_text(json.dumps(x))
        if min(x["width"], x["height"]) < 300 or max(x["width"], x["height"]) < 500:
            return None  # buttons and small previews
        return {**x, "id": key, "source": "page", "thumb": link, "backup": link if link != x["url"] else None,
                "title": text.strip() or said.strip(" |"), "text": said, "page": r.url, "ai": False,
                "domain": urllib.parse.urlparse(r.url).netloc}

    with ThreadPoolExecutor(4) as pool:
        found = [x for x in pool.map(load, links) if x]
    if saved and found:
        saved.parent.mkdir(parents=True, exist_ok=True)
        saved.write_text(json.dumps(found, ensure_ascii=False))
    return found
