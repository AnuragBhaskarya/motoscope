import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np

import mapmaker
from mapmaker import maps


def country(name, x, y, w):
    ring = [[x, y], [x + w, y], [x + w, y + w], [x, y + w], [x, y]]
    return {"properties": {"ADMIN": name, "ADM0_A3": name[:3].upper()}, "geometry": {"type": "Polygon", "coordinates": [ring]}}


class Test(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        d = Path(self.dir.name)
        (d / "w.geojson").write_text(json.dumps({"features": [country("Boxland", 70, 10, 20), country("Nextland", 91, 10, 5), country("Farland", -60, 0, 10)]}))
        for p in (mock.patch.object(maps, "DATA", d), mock.patch.dict(maps.VIEWS, {"ind": "w.geojson"}, clear=True)):
            p.start()
            self.addCleanup(p.stop)

    def make(self, **o):
        return mapmaker.call("make", {"country": "Boxland", "folder": self.dir.name + "/out", **o})

    def test_dots_are_exact_inside_and_start_at_the_right_place(self):
        r = self.make(dots=250, start=[71, 11])
        self.assertTrue(r["ok"], r)
        m = json.loads(Path(r["file"]).read_text())
        d = np.array(m["dots"])
        self.assertEqual(len(d), 250)
        self.assertTrue(((d >= [70, 10]) & (d <= [90, 30])).all())
        self.assertLess(np.hypot(*(d[0] - [71, 11])), 2)
        self.assertGreater(np.hypot(*(d[-1] - [71, 11])), 20)

    def test_neighbours_and_far_countries_are_kept_apart(self):
        m = json.loads(Path(self.make()["file"]).read_text())
        self.assertEqual((len(m["target"]), len(m["near"]), len(m["world"])), (1, 1, 1))

    def test_errors_say_what_to_do(self):
        self.assertIn("Boxland", self.make(country="Boxxx")["error"])
        self.assertIn("view", self.make(view="xyz")["error"])
        self.assertIn("folder", mapmaker.call("make", {"country": "Boxland"})["error"])
        self.assertIn("no option", self.make(size=3)["error"])

    def test_simplify_keeps_corners(self):
        p = np.array([[0, 0], [1, .001], [2, 0], [2, 2]], float)
        self.assertEqual(maps.simplify(p, .1).tolist(), [[0, 0], [2, 0], [2, 2]])


if __name__ == "__main__":
    unittest.main()
