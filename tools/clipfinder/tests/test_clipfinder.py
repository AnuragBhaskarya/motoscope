"""Offline tests. Run: python -m unittest discover clipfinder/tests"""
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

from clipfinder import ClipError, ClipFinder, bikes, guide, settings
from clipfinder.cutting import pick_shot
from clipfinder.finder import Finder
from clipfinder.frames import board_step
from clipfinder.ranking import covers, rank
from clipfinder.tools import TOOLS, schemas


class Logic(unittest.TestCase):
    def test_bikes(self):
        for bike, title, want in (
                ("BMW R1300GS", "BMW R 1300 GS review", "yes"), ("KTM 390 Adventure", "KTM 1390 Super Adventure", "unsure"),
                ("Triumph Speed Triple 1200", "Triumph vs BMW: Speed Triple 1200", "comparison"),
                ("Bimota Tesi H2", "Kawasaki Ninja 400", "no"), ("Yamaha MT-07", "Yamaha MT07", "yes")):
            self.assertEqual(bikes.match(bike, title), want, title)

    def test_games_and_toys(self):
        for title in ("RIDE 5 | customize BIMOTA Tesi H2", "Ducati V4 - Ride 4 gameplay", "GTA 5 Hayabusa", "LEGO Ducati"):
            self.assertFalse(bikes.is_real(title), title)
        for title in ("First ride 5 days with the MT-07", "KTM 390 Duke test ride", "Test ride: 5 best bikes",
                      "BMW R 1300 GS review", "MV Agusta Superveloce", "Ride 3 hours on the Himalayan"):
            self.assertTrue(bikes.is_real(title), title)

    def test_pick_shot(self):
        self.assertEqual([round(x, 2) for x in pick_shot([3.87, 6.43], 8, 4, 2.5, 4)[:2]], [3.94, 6.36])
        self.assertFalse(pick_shot([3.9, 4.4], 8, 4.1, 2.5, 4)[3])
        self.assertFalse(pick_shot([1, 2, 3, 4, 5, 6, 7], 8, 4.5, 2.5, 4)[2])

    def test_preview_frame_times_do_not_drift(self):
        self.assertEqual([board_step(1 / x) for x in (4.964, 9.914, 0.9)], [5, 10, 1])

    def test_rank_and_words(self):
        said = [[t, w] for t, w in enumerate("this has hub-center steering which is rare".split())]
        info = {"id": "a", "title": "Bimota", "channel": "", "chapters": [], "duration": 60}
        top = rank([{"info": info, "words": said, "bike": "yes"}], ["hub center steering"], 10, 2)[0]
        self.assertEqual((top["rating"], top["matched"]), ("strong", "hub center steering"))
        self.assertTrue(covers(["माइलेज"], "बाइक माइलेज"))


class Tools(unittest.TestCase):
    def test_schemas_match_methods(self):
        for tool in TOOLS.values():
            self.assertTrue(callable(getattr(ClipFinder, tool.name)))
        for style in ("anthropic", "openai"):
            json.dumps(schemas(style))
        self.assertIn("approve", guide())

    def test_bad_calls_are_explained(self):
        with tempfile.TemporaryDirectory() as home:
            clips = ClipFinder(home=home)
            for name, options, word in (("nope", {}, "no tool"), ("clip_cut", {}, "needs video"),
                                        ("find", {"colour": 1}, "no option"), ("cut", {"video": "x", "folder": "f", "at": "abc"}, "at:"),
                                        ("cut", {"video": "x", "folder": "f", "fit": "zoom"}, "fit:"), ("get", {"clips": []}, "clips:")):
                result = clips.call(name, options)
                self.assertFalse(result["ok"])
                self.assertIn(word, result["error"])
            with self.assertRaises(ClipError):
                clips.cut("missing.mp4", folder=home, at=1)


class Folders(unittest.TestCase):
    def setUp(self):
        self.old, self.env = os.getcwd(), os.environ.pop("CLIPFINDER_HOME", None)
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name).resolve()

    def tearDown(self):
        os.chdir(self.old)
        os.environ.pop("CLIPFINDER_HOME", None)
        if self.env:
            os.environ["CLIPFINDER_HOME"] = self.env
        self.tmp.cleanup()

    def test_order(self):
        (self.root / "a/b").mkdir(parents=True)
        (self.root / "clipfinder.toml").write_text('home = "data"\nsize = "1080x1920"\n')
        os.chdir(self.root / "a/b")
        self.assertEqual((settings.load().home, settings.load().size), (self.root / "data", (1080, 1920)))
        os.environ["CLIPFINDER_HOME"] = str(self.root / "env")
        self.assertEqual(settings.load().home, self.root / "env")
        self.assertEqual(settings.load(home=self.root / "arg").database, self.root / "arg/library.db")

    def test_own_settings_used_from_anywhere(self):
        own = Path(settings.__file__).parent
        if not (own / "clipfinder.toml").exists():
            self.skipTest("installed without its settings file")
        os.chdir(self.root)
        self.assertEqual(settings.load().home, own / "data")

    def test_two_projects_stay_apart_and_full_cycle(self):
        video = self.root / "ride.mp4"
        subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc=size=640x360:rate=30:duration=4",
                        "-f", "lavfi", "-i", "mandelbrot=size=640x360:rate=30", "-filter_complex",
                        "[1]trim=duration=5[b];[0][b]concat=n=2:v=1", "-pix_fmt", "yuv420p", str(video)], check=True)
        one, two = ClipFinder(home=self.root / "one"), ClipFinder(home=self.root / "two")
        clip = one.cut(str(video), folder=self.root / "video/clips", at=6, bike="Test 1", show="fractal", size="320x180")
        self.assertTrue(clip["file"].startswith(str(self.root / "video/clips")))
        self.assertEqual(len(list((self.root / "video/clips").iterdir())), 1)  # the check image goes to the cache
        self.assertGreaterEqual(clip["length"], 2.5)
        self.assertEqual(one.library()["total"], 0)  # not approved yet
        one.approve([clip["clip"]])
        self.assertEqual((one.library("fractal")["total"], two.library()["total"]), (1, 0))
        Path(clip["file"]).unlink()
        again = one.get(clip["clip"], folder=self.root / "other")["clips"][0]
        self.assertTrue(Path(again["file"]).exists())
        self.assertEqual(one.reject([clip["clip"]])["rejected"], [clip["clip"]])

    def test_get_never_swaps_clips(self):
        def film(source):
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"{source}=size=320x180:rate=30",
                            "-t", "6", "-pix_fmt", "yuv420p", str(self.root / "a.mp4")], check=True)
        film("mandelbrot")
        (self.root / "b.mp4").write_bytes((self.root / "a.mp4").read_bytes())
        clips = ClipFinder(home=self.root / "home")
        ids = [clips.cut(str(self.root / f), folder=self.root / "out", start=1, end=4, bike="Test 1", show="fractal", size="320x180")["clip"]
               for f in ("a.mp4", "b.mp4")]
        clips.approve(ids)
        film("testsrc")  # the first source now shows something else
        got = clips.get(ids, folder=self.root / "out")["clips"]
        self.assertTrue(got[0]["gone"])
        self.assertEqual(got[0]["find_again"], {"bike": "Test 1", "show": "fractal"})
        self.assertNotIn("file", got[0])
        self.assertEqual(got[1]["clip"], ids[1])
        self.assertFalse(clips.call("get", {"clips": ids[:1], "folder": str(self.root / "out")})["ok"])
        self.assertIn("folder", clips.call("get", {"clips": ids})["error"])

    def test_clean_and_reject_stay_in_their_folder(self):
        clips, files = ClipFinder(home=self.root / "home"), [self.root / v / "clips/a-1.mp4" for v in ("one", "two")]
        own = self.root / "one/clips/mine.mp4"
        for file in (*files, own):
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_bytes(b"x")
        key = clips._finder.library.add({"source": "https://x.test/v", "video": "v", "start": 1, "end": 4,
                                         "shows": "a", "status": "approved", "file": str(files[1])})
        self.assertEqual(clips.clean(self.root / "one")["deleted_clips"], 1)
        self.assertEqual([f.exists() for f in (*files, own)], [False, True, True])
        clips.reject([key])
        self.assertEqual([f.exists() for f in (files[1], own)], [False, True])


class Finding(unittest.TestCase):
    """find with the network parts replaced."""
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.finder = Finder(settings.load(home=self.tmp.name))
        self.finder.gather = lambda *a: []
        self.finder.library.mark([self.save("vid1", 10, "p1")], "approved")

    def save(self, video, start, project=None):
        return self.finder.library.add({"source": video, "video": video, "start": start, "end": start + 3,
                                        "bike": "KTM 390 Duke", "shows": "exhaust"}, project)

    def find(self, **options):
        return self.finder.find(TOOLS["find"].options(options))

    def test_saved_clips_are_never_offered(self):
        result = self.find(bike="KTM 390 Duke", show="exhaust")
        self.assertEqual(result["status"], "none")
        self.assertNotIn("clips", result)

    def test_fallback_is_suggested_and_usable(self):
        result = self.find(bike="KTM 390 Duke", show="exhaust", project="p1")
        self.assertEqual(result["fallback"], {"bike": "KTM 390 Duke", "broll": "any", "project": "p1"})
        self.assertNotIn("fallback", self.find(**result["fallback"]))
        self.assertNotIn("fallback", self.find(query="city traffic"))

    def test_used_moments_are_skipped_per_project(self):
        self.assertEqual(self.finder.library.used_up("p1"), [("vid1", 10, 13)])
        self.assertEqual(self.finder.library.used_up("p2"), [])
        self.finder.library.mark([self.save("vid2", 5)], "rejected")
        self.assertEqual(self.finder.library.used_up(), [("vid2", 5, 8)])


if __name__ == "__main__":
    unittest.main()
