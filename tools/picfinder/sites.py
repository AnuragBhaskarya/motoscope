"""Bike websites: finding the page about a bike, and the pictures on it.

Each site publishes a list of its pages. That list is saved and refreshed every two weeks, so a search
only has to open one or two pages. Every site's robots.txt is followed.
"""
import gzip
import json
import re
import threading
import time
import tomllib
import urllib.parse
import urllib.robotparser
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import requests

from .common import PicError, log
from .images import fetch
from .ranking import VIEW, match, model_words, shown, terms, variant, words
from .sources import AGENT, read_page

FRESH = 14 * 86400  # seconds
LIMIT = 40          # longest a search waits for one site's page list
WAIT = 12           # longest a search waits for the pages themselves
PAUSE = 0.4         # between requests to one site, unless it asks for more
# pages that never help
SKIP = re.compile(r"dealer|showroom|service-cent|price-in-|/used|career|investor|accessor|apparel|clothing|merch"
                  r"|bikes-for-sale|insurance|privacy|/docs?/|\.pdf|enquir|test-?ride|book", re.I)
# pages that are about the bike but have few pictures of it
POOR = re.compile(r"video|offer|campaign|upsell|spec|technical|compar|mileage|price|\bvs\b|-vs-|recall|manual|warranty"
                  r"|finance|emi|press-release|blog|user-review|expert|faq|service", re.I)


def words_of(url):
    return urllib.parse.unquote(urllib.parse.urlparse(url).path)


class Site:
    def __init__(self, folder, host, brands=(), maps="", bigger=None):
        self.host, self.brands, self.maps, self.bigger = host, set(brands), maps, bigger
        self.file = folder / f"{host}.json"
        self.lock = threading.Lock()
        self.last = 0
        self.saved = json.loads(self.file.read_text()) if self.file.exists() else None

    @property
    def official(self):
        return bool(self.brands)

    @property
    def rules(self):
        parser = urllib.robotparser.RobotFileParser()
        parser.parse(self.saved["robots"].splitlines())
        return parser

    def wait(self):
        delay = max(PAUSE, self.saved["delay"] if self.saved else 0)
        time.sleep(max(0, self.last + delay - time.time()))
        self.last = time.time()

    def fetch(self, url):
        self.wait()
        return fetch(url, 15, headers=AGENT)

    def write(self):
        self.file.parent.mkdir(parents=True, exist_ok=True)
        part = self.file.with_suffix(".part")
        part.write_text(json.dumps(self.saved))
        part.replace(self.file)

    def index(self, patient=False):
        """Read the site's page lists. Without patient, stop after a while and use what was read so far."""
        r = self.fetch(f"https://{self.host}/robots.txt")
        if r.status_code in (401, 403, 429):
            raise PicError(f"{self.host} does not allow this ({r.status_code})")
        robots = r.text if r.ok and "<html" not in r.text[:500].lower() else ""
        old = self.saved
        self.saved = {"time": 0, "robots": robots, "delay": 0, "pages": old["pages"] if old else []}
        rules = self.rules
        self.saved["delay"] = float(rules.crawl_delay("picfinder") or 0)
        if self.saved["delay"] > 5:  # every picture would take that long
            delay, self.saved = self.saved["delay"], old
            raise PicError(f"{self.host} asks for {delay:.0f} seconds between requests, too slow to search")
        queue = list(dict.fromkeys(re.findall(r"(?im)^sitemap:\s*(\S+)", robots))) or [f"https://{self.host}/sitemap.xml"]
        first, seen, pages, missed, start = set(queue), set(), set(), 0, time.time()
        while queue and len(seen) < 60:
            if not patient and time.time() - start > LIMIT:
                missed += 1
                break
            url = queue.pop(0)
            # the first lists may only point to others, so those are always read when there is just one
            if url in seen or not rules.can_fetch("picfinder", url) or \
                    self.maps and not re.search(self.maps, url) and not (url in first and len(first) <= 2):
                continue
            seen.add(url)
            try:
                r = self.fetch(url)
                r.raise_for_status()
            except requests.RequestException:
                missed += 1
                continue
            text = gzip.decompress(r.content).decode("utf-8", "ignore") if r.content[:2] == b"\x1f\x8b" else r.text
            links = [x.strip().replace("&amp;", "&") for x in re.findall(r"<loc>\s*(?:<!\[CDATA\[)?([^<\]]+)", text)]
            if "<sitemapindex" in text:
                queue += links
            else:
                pages.update(x for x in links if not SKIP.search(words_of(x)))
        if not pages:
            raise PicError(f"{self.host} gave no page list")
        if missed:  # keep what was known before, and try again tomorrow
            pages.update(old["pages"] if old else [])
        self.saved.update(time=time.time() - (FRESH - 86400 if missed else 0), pages=sorted(pages))
        self.write()

    def ready(self):
        """Make sure there is a page list. An old one is better than none."""
        with self.lock:
            if self.saved and time.time() - self.saved["time"] < FRESH:
                return bool(self.saved["pages"])
            log(f"reading the page list of {self.host}")
            try:
                self.index()
            except Exception as e:
                if not (self.saved and self.saved["pages"]):
                    raise
                log(f"keeping the old page list of {self.host}: {e}")
            return bool(self.saved["pages"])

    def pages(self, bike, phrases=()):
        """Pages about this bike, best first. One that names the part that is wanted wins."""
        found, need = [], model_words(bike)
        for url in self.saved["pages"]:
            if not all(w in url.lower() for w in need):  # quick check first, some sites list 60,000 pages
                continue
            path = words_of(url)
            if match(bike, path) != "yes":
                continue
            other = variant(bike, path)
            if other and not self.official:
                continue
            last = [p for p in path.split("/") if p][-1]
            extra = [w for w in words(last) if w not in words(bike) and not re.fullmatch(r"20\d\d|html?|review|gallery", w)]
            score = (-(4 if other else 0) - (3 if POOR.search(path) else 0) - 0.3 * len(extra) - 0.2 * path.count("/")
                     - (2 if match(bike, last) != "yes" else 0) - (3 if self.official and "news" in path else 0)
                     + (5 * shown(phrases, path) if phrases and shown(phrases, path) > 0.6 else 0)
                     + (1.5 if re.search(r"/in/|en-in", path) else 0.5 if re.search(r"/en/|/en-", path) else 0) - (1 if re.search(r"^/(hi|ta|te|mr|bn|kn)/", path) else 0))
            found.append((-score, len(path), url))
        found.sort()
        best = {}
        for score, _, url in found:
            if score < found[0][0] + 3:  # the same page in another language has the same name
                best.setdefault(words_of(url).rstrip("/").rsplit("/", 1)[-1].lower(), url)
        return list(best.values())


class Sites:
    def __init__(self, cache):
        self.cache = cache
        listed = tomllib.loads(Path(__file__).with_name("sites.toml").read_text())["site"]
        self.all = [Site(cache / "sites", **s) for s in listed]

    def chosen(self, bike):
        """The bike's manufacturer and every news site."""
        named = set(words(bike))
        return [s for s in self.all if not s.official or s.brands & named]

    def visit(self, site, bike, phrases):
        """Pictures from one site. Goes on to its next page when one is missing or empty."""
        if not site.ready():
            return []
        out, rules, good, problem = [], site.rules, 0, None
        pages = site.pages(bike, phrases)
        if phrases:  # the page about the part, then the one about the whole bike
            pages = list(dict.fromkeys([*pages[:1], *site.pages(bike)[:3], *pages[1:3]]))
        for page in pages[:4]:
            if good == (2 if site.official or phrases else 1):
                break
            if not rules.can_fetch("picfinder", page):
                continue
            try:
                found = read_page(page, bike, self.cache, 12 if site.official else 6, site.bigger, site.wait, phrases)
            except requests.Timeout:
                raise  # the site is slow, so do not ask it again
            except Exception as e:
                problem = e
                continue
            good += bool(found)
            about = "unsure" if variant(bike, words_of(page)) else "yes"
            out += [{**x, "source": "official" if site.official else "site", "about": about,
                     # a page named after the part vouches for pictures that say nothing themselves
                     "text": x["text"] if words(x["text"]) else words_of(page)} for x in found if x["id"] not in {o["id"] for o in out}]
        if problem and not out:
            raise problem
        return out

    def pictures(self, bike, phrases=()):
        """Pictures from the pages about this bike, from every site that answers in time. Returns them and
        what went wrong. Slow sites keep loading for the next search while the program runs."""
        phrases = [p for p in phrases if terms(p) - VIEW]
        sites, results = self.chosen(bike), {}

        def one(site):
            try:
                results[site.host] = self.visit(site, bike, phrases)
            except Exception as e:
                results[site.host] = str(e)[:100]

        threads = [threading.Thread(target=one, args=(s,), daemon=True) for s in sites]
        for t in threads:
            t.start()
        # the very first search also has to read the page lists
        end = time.time() + (WAIT if all(s.saved for s in sites) else LIMIT + WAIT)
        for t in threads:
            t.join(max(0, end - time.time()))
        done = {s.host: results.get(s.host, "too slow this time") for s in sites}
        return ([x for r in done.values() if isinstance(r, list) for x in r],
                [f"{host}: {r}" for host, r in done.items() if isinstance(r, str)])

    def refresh(self):
        def one(site):
            try:
                site.index(patient=True)
                return {"site": site.host, "pages": len(site.saved["pages"])}
            except Exception as e:
                return {"site": site.host, "error": str(e)[:150]}

        with ThreadPoolExecutor(6) as pool:
            return list(pool.map(one, self.all))

    def status(self):
        return [{"site": s.host, "pages": len(s.saved["pages"]) if s.saved else 0,
                 "days_old": round((time.time() - s.saved["time"]) / 86400, 1) if s.saved and s.saved["time"] else None}
                for s in self.all]
