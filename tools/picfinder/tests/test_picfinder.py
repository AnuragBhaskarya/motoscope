"""Offline tests. Run: python -m unittest discover picfinder/tests"""
import io
import json
import os
import tempfile
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import numpy as np
from PIL import Image, ImageDraw

from picfinder import PicError, PicFinder, cutout, guide, images, ranking, settings
from picfinder import sites, sources
from picfinder.sources import PageReader, Pinterest
from picfinder.tools import TOOLS, schemas


def picture(path, seed=0, size=(900, 700), background="white"):
    im = Image.new("RGB", size, background)
    d, rng = ImageDraw.Draw(im), np.random.default_rng(seed)
    for _ in range(12):
        x, y = rng.integers(150, 600), rng.integers(150, 450)
        d.rectangle((x, y, x + 120, y + 90), fill=tuple(int(c) for c in rng.integers(0, 200, 3)))
    im.save(path)
    return im


class Matching(unittest.TestCase):
    def test_bikes(self):
        for bike, text, want in (
                ("Royal Enfield Himalayan 450", "RE Himalayan 450 in the hills", "yes"),
                ("Royal Enfield Himalayan 450", "Royal Enfield Himalayan 411 review", "no"),
                ("Royal Enfield Himalayan 450", "Royal Enfield Himalayan", "unsure"),
                ("KTM 390 Duke", "KTM Duke 125 2024", "no"), ("KTM 390 Duke", "KTM 1390 Super Duke", "no"),
                ("KTM 390 Duke", "Yamaha MT-03", "no"), ("KTM 390 Duke", "a red motorcycle on a white background", "unsure"),
                ("KTM 390 Duke", "KTM Duke 2024, 160 kg", "unsure"), ("Bimota Tesi H2", "bimota TESI H2 Carbon", "yes")):
            self.assertEqual(ranking.match(bike, text), want, text)

    def test_fakes_are_left_out(self):
        def pic(title, **more):
            return {"title": title, "text": title, "ai": False, "domain": "", "url": "", "page": "", "width": 900,
                    "height": 900, **more}
        self.assertTrue(ranking.usable(pic("KTM 390 Duke"), "KTM 390 Duke"))
        for x in (pic("KTM", ai=True), pic("hyper realistic ducati"), pic("Ducati Futurista"), pic("LEGO Ducati"),
                  pic("KTM", domain="shutterstock.com"), pic("KTM", width=200)):
            self.assertFalse(ranking.usable(x, "KTM 390 Duke"), x)
        self.assertTrue(ranking.usable(pic("LEGO Ducati"), "lego ducati"))

    def test_views_are_not_required_in_titles(self):
        self.assertEqual(ranking.shown(["side view white background"], "KTM 390 Duke"), 1)
        self.assertEqual(ranking.shown(["exhaust", "silencer"], "KTM 390 Duke silencers"), 1)
        self.assertEqual(ranking.shown(["exhaust"], "KTM 390 Duke"), 0)


class Reading(unittest.TestCase):
    def test_pin(self):
        size = {"url": "https://i.pinimg.com/originals/a.jpg", "width": 1200, "height": 800}
        pin = {"id": "1", "images": {"orig": size}, "grid_title": "KTM 390 Duke"}
        self.assertFalse(Pinterest.read(pin)["ai"])
        self.assertTrue(Pinterest.read({**pin, "digital_media_source_type": 11})["ai"])
        self.assertIsNone(Pinterest.read({"id": "2", "images": {}}))

    def test_page(self):
        reader = PageReader("https://bikes.test/duke/")
        reader.feed('<img src="/s.jpg" srcset="/s.jpg 400w, /l.jpg 1600w" alt="Duke"><img data-src="b.png" src="data:x">'
                    '<img src="x.svg"><meta property="og:image" content="https://cdn.test/o.jpg">')
        self.assertEqual(reader.found, {"https://bikes.test/l.jpg": "Duke", "https://bikes.test/duke/b.png": "",
                                        "https://cdn.test/o.jpg": ""})


class Websites(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.cache = Path(tmp.name)

    def site(self, pages=(), age=0, **options):
        site = sites.Site(self.cache, "bikes.test", **options)
        site.saved = {"time": time.time() - age, "robots": "", "delay": 0, "pages": list(pages)}
        return site

    def answers(self, texts):
        def fetch(url, *a, **k):
            text = texts.get(url.split("bikes.test")[1])
            r = mock.Mock(ok=text is not None, status_code=200 if text else 404, text=text or "", url=url,
                          content=(text or "").encode())
            r.raise_for_status.side_effect = None if text else sites.requests.HTTPError()
            return r
        return mock.patch.object(sites, "fetch", fetch)

    def test_sister_models(self):
        for bike, text, want in (
                ("Bimota Tesi H2", "tesi-h2-tera", "tera"), ("Honda CB350", "Honda CB350K3", "k3"),
                ("Kawasaki Ninja H2", "ninja-h2-sx-se", "sx"), ("Hero Xtreme 160R", "Xtreme 160R 4V", "4v"),
                ("Yamaha MT-15", "yamaha-mt-15-v2", None), ("Bimota Tesi H2 Tera", "tesi-h2-tera", None),
                ("Royal Enfield Himalayan 450", "himalayan-450-mana-black", None)):
            self.assertEqual(ranking.variant(bike, text), want, text)
        self.assertEqual(ranking.match("Bimota Tesi H2", "/2020/02/bimota-tesih2/"), "yes")

    def test_page_choice(self):
        base = "https://bikes.test"
        pages = [base + p for p in ("/en/tesi-h2", "/en/tesi-h2-tera", "/news/tesi-h2-price", "/en/kb4",
                                    "/en/tesi-h2-hub-center-steering")]
        site = self.site(pages)
        self.assertEqual(site.pages("Bimota Tesi H2")[0], pages[0])
        self.assertNotIn(pages[1], site.pages("Bimota Tesi H2"))
        self.assertEqual(site.pages("Bimota Tesi H2", ["hub center steering"])[0], pages[4])
        self.assertEqual(site.pages("Bimota Tesi H2 Tera"), [pages[1]])
        self.assertEqual(site.pages("KTM 390 Duke"), [])

    def test_page_lists(self):
        links = "".join(f"<url><loc>https://bikes.test{p}</loc></url>" for p in ("/duke", "/used/duke"))
        lists = {"/robots.txt": "User-agent: *\nDisallow: /private", "/sitemap.xml": links}
        with self.answers(lists), mock.patch.object(sites, "PAUSE", 0):
            site = self.site(age=1e9)
            site.index()
            self.assertEqual(site.saved["pages"], ["https://bikes.test/duke"])
            self.assertFalse(site.rules.can_fetch("picfinder", "https://bikes.test/private/x"))
        with self.answers({}), mock.patch.object(sites, "PAUSE", 0):
            old = self.site(["https://bikes.test/old"], age=1e9)
            self.assertTrue(old.ready())  # a failed refresh keeps the old list
            self.assertEqual(old.saved["pages"], ["https://bikes.test/old"])
        with self.answers({"/robots.txt": "User-agent: *\nCrawl-delay: 30"}), mock.patch.object(sites, "PAUSE", 0):
            with self.assertRaisesRegex(PicError, "30 seconds"):
                self.site().index()

    def test_a_slow_or_broken_site_does_not_stop_the_rest(self):
        group = sites.Sites(self.cache)
        good, bad, slow = (SimpleNamespace(host=h, saved=True) for h in ("good", "bad", "slow"))

        def visit(site, bike, phrases):
            if site is bad:
                raise PicError("broken")
            if site is slow:
                time.sleep(1)
            return [{"id": site.host}]
        with mock.patch.object(group, "chosen", lambda bike: [good, bad, slow]), \
                mock.patch.object(group, "visit", visit), mock.patch.object(sites, "WAIT", 0.2):
            found, problems = group.pictures("KTM 390 Duke")
        self.assertEqual(([x["id"] for x in found], len(problems)), (["good"], 2))

    def test_only_the_right_manufacturer_is_asked(self):
        chosen = [s.host for s in sites.Sites(self.cache).chosen("Bimota Tesi H2")]
        self.assertIn("www.bimota.com", chosen)
        self.assertNotIn("www.ktm.com", chosen)

    def test_pictures_on_a_page(self):
        page = """<img src="/logo.png" alt="Bimota logo"><img src="/z.jpg" alt="Kawasaki Z900">
                  <img src="/one.jpg?width=750"><img src="/hub.jpg?width=750" alt="Tesi H2 hub steering">"""
        file = io.BytesIO()
        Image.new("RGB", (750, 500), "red").save(file, "JPEG")
        with mock.patch.object(sources, "fetch", lambda *a, **k: mock.Mock(status_code=200, text=page, url=a[0])), \
                mock.patch.object(sources, "download", lambda url: file.getvalue()), \
                mock.patch.object(sources, "size_of", lambda url: (2000, 1333)):
            found = sources.read_page("https://bikes.test/h2", "Bimota Tesi H2", self.cache, limit=5,
                                      bigger=[r"width=\d+", "width=2000"], phrases=["hub steering"])
        self.assertEqual([x["url"] for x in found], ["https://bikes.test/hub.jpg?width=2000", "https://bikes.test/one.jpg?width=2000"])
        self.assertEqual((found[0]["width"], Path(found[0]["copy"]).exists()), (2000, True))

    def test_official_pictures_come_first(self):
        def pic(id, source, title, **more):
            return {"id": id, "source": source, "title": title, "text": title, "ai": False, "domain": id, "url": "",
                    "page": "", "width": 1600, "height": 900, **more}
        order = ranking.rank([pic("pin", "pinterest", "KTM 390 Duke"), pic("own", "official", "", about="yes"),
                              pic("ad", "site", "Child riding a pony", about="yes")], "KTM 390 Duke", [])
        self.assertEqual([x["id"] for x in order], ["own", "pin", "ad"])


class Pictures(unittest.TestCase):
    def test_background(self):
        with tempfile.TemporaryDirectory() as d:
            im = picture(Path(d) / "a.png")
        self.assertEqual(images.background(im), "plain")
        noise = Image.fromarray(np.random.default_rng(1).integers(0, 255, (80, 80, 3), dtype=np.uint8))
        self.assertEqual(images.background(noise), "busy")
        clear = im.convert("RGBA")
        clear.putalpha(Image.new("L", im.size, 0))
        self.assertEqual(images.background(clear), "transparent")

    def test_cutout_helpers(self):
        alpha = np.zeros((200, 200), np.uint8)
        alpha[50:150, 0:100] = 255
        alpha[5:8, 190:193] = 255  # a speck
        cleaned, pieces = cutout.drop_specks(alpha)
        self.assertEqual((pieces, cleaned[6, 191], cutout.touching(cleaned)), (1, 0, ["left"]))
        self.assertEqual(cutout.box(cleaned), (0, 50, 100, 150))


class Tools(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve()
        self.pics = PicFinder(home=self.root / "home")

    def test_schemas_match_methods(self):
        for tool in TOOLS.values():
            self.assertTrue(callable(getattr(PicFinder, tool.name)))
        for style in ("anthropic", "openai"):
            json.dumps(schemas(style))
        self.assertIn("no_bg", guide())

    def test_bad_calls_are_explained(self):
        for name, options, word in (("nope", {}, "no tool"), ("find", {}, "say what"), ("save", {}, "needs pic"),
                                    ("find", {"colour": 1}, "no option"), ("save", {"pic": "abcdef:1"}, "needs folder"),
                                    ("save", {"pic": "abcdef:1", "folder": "f"}, "unknown pick"),
                                    ("get", {"pics": ["i1"], "folder": "f"}, "not in the library")):
            result = self.pics.call(name, options)
            self.assertFalse(result["ok"])
            self.assertIn(word, result["error"])
        with self.assertRaises(PicError):
            self.pics.save("missing.png", folder=self.root)

    def found(self, n):
        out = []
        for i in range(n):
            file = self.root / f"{i}.png"
            picture(file, i)
            out.append({"id": f"p{i}", "source": "pinterest", "url": str(file), "thumb": f"t{i}", "backup": None,
                        "width": 900, "height": 700, "title": "KTM 390 Duke", "text": "KTM 390 Duke", "domain": "",
                        "page": "https://x.test", "ai": False})
        return out

    def test_find_more_save_reject_get(self):
        found, finder = self.found(6), self.pics._finder
        found.append({**found[0], "id": "copy", "thumb": "t0"})  # the same picture pinned twice
        load = lambda url: (self.root / f"{url[1:]}.png").read_bytes()
        with mock.patch.object(finder, "gather", lambda *a: (found, [])), mock.patch("picfinder.finder.download", load):
            first = self.pics.find(bike="KTM 390 Duke", count=4)
            more = self.pics.find(bike="KTM 390 Duke", count=4, more=True)
            self.assertEqual((first["status"], len(first["pics"]), len(more["pics"])), ("strong", 4, 2))
            self.assertEqual(self.pics.find(bike="KTM 390 Duke", count=4, more=True)["status"], "none")
            saved = self.pics.save(more["pics"][0]["pick"], folder=self.root / "video/pics")
            self.assertTrue(Path(saved["file"]).name.startswith("ktm-390-duke"))
            self.assertEqual(Path(saved["file"]).parent, self.root / "video/pics")
            self.assertTrue(Path(saved["check_image"]).exists())
            self.pics.reject([saved["id"], first["pics"][0]["pick"]])
            self.assertEqual(self.pics.library()["total"], 0)
            self.assertEqual(len(self.pics.find(bike="KTM 390 Duke", count=9)["pics"]), 4)

    def test_get_never_swaps_pictures(self):
        file = self.root / "a.png"
        picture(file)
        saved = self.pics.save(str(file), folder=self.root / "out", bike="KTM 390 Duke", show="tank")
        Path(saved["file"]).unlink()
        self.assertTrue(Path(self.pics.get([saved["id"]], folder=self.root / "out")["pics"][0]["file"]).exists())
        picture(file, 99, background="black")
        result = self.pics.call("get", {"pics": [saved["id"]], "folder": str(self.root / "out")})
        self.assertFalse(result["ok"])
        self.assertEqual(result["pics"][0]["find_again"], {"bike": "KTM 390 Duke", "show": "tank"})

    def test_clean_and_reject_stay_in_their_folder(self):
        files = [self.root / v / "pics/a-i1.png" for v in ("one", "two")]
        own = self.root / "one/pics/mine.png"
        for file in (*files, own):
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_bytes(b"x")
        key = self.pics._finder.library.add({"id": "1", "url": "https://x.test/a.png", "title": "a"}, no_bg=0,
                                            max_size=1, file=str(files[1]))
        self.assertEqual(self.pics.clean(self.root / "one")["deleted"], 1)
        self.assertEqual([f.exists() for f in (*files, own)], [False, True, True])
        self.pics.reject([key])
        self.assertEqual([f.exists() for f in (files[1], own)], [False, True])

    def test_no_bg(self):
        file = self.root / "a.png"
        im = picture(file)

        def alpha(picture_):
            mask = Image.new("L", picture_.size, 0)
            ImageDraw.Draw(mask).rectangle((40, 40, 860, 660), fill=255)
            return mask, {}
        with mock.patch.object(cutout, "load", lambda folder: SimpleNamespace(estimate_alpha=alpha)):
            saved = self.pics.save(str(file), folder=self.root / "out", no_bg=True)
        cut = Image.open(saved["file"])
        self.assertEqual((cut.mode, cut.size), ("RGBA", (821, 621)))
        self.assertNotEqual(self.pics.save(str(file), folder=self.root / "out")["id"], saved["id"])  # the whole picture is a separate one
        cut = im.convert("RGBA")
        cut.putalpha(alpha(im)[0])
        cut.save(self.root / "real.png")
        self.assertTrue(self.pics.save(str(self.root / "real.png"), folder=self.root / "out", no_bg=True)["already_transparent"])


class Folders(unittest.TestCase):
    def test_order(self):
        old = os.getcwd()
        with tempfile.TemporaryDirectory() as d, mock.patch.dict(os.environ):
            os.environ.pop("PICFINDER_HOME", None)
            root = Path(d).resolve()
            try:
                os.chdir(root)
                own = Path(settings.__file__).parent
                if (own / "picfinder.toml").exists():
                    self.assertEqual(settings.load().home, own / "data")
                (root / "picfinder.toml").write_text('home = "here"\n')
                self.assertEqual(settings.load().home, root / "here")
                os.environ["PICFINDER_HOME"] = str(root / "env")
                self.assertEqual(settings.load().home, root / "env")
                self.assertEqual(settings.load(home=root / "arg").cache, root / "arg/cache")
            finally:
                os.chdir(old)


if __name__ == "__main__":
    unittest.main()
