"""Visual consistency and animation tests. Run after preparing fixtures."""

import json
import unittest
from pathlib import Path

import numpy as np
from engine import Library, Scene, camera
from gltf import interpolate
from timeline import timeline


class TestPreview(unittest.TestCase):
    def test_poses(self):
        k = np.array([0.0, 1.0])
        vals = np.array([[2.0, 0.5, 3.0], [1.0, 0.5, 2.0]])
        np.testing.assert_allclose(interpolate(("STEP", k, vals, False), 0.6), vals[0])
        np.testing.assert_allclose(interpolate(("LINEAR", k, vals, False), 0.6), [1.4, 0.5, 2.4])
        v = np.zeros((6, 3))
        v[[1, 4]] = vals
        np.testing.assert_allclose(interpolate(("CUBICSPLINE", k, v, False), 0.5), [1.5, 0.5, 2.5])
        rot = np.array([[0.0, 0.0, 0.0, 1.0], [0.0, 0.0, -1.0, 0.0]])
        np.testing.assert_allclose(
            interpolate(("LINEAR", k, rot, True), 0.5), [0, 0, -(2**-0.5), 2**-0.5]
        )

    def test_invalid(self):
        with self.assertRaises(ValueError):
            timeline(dict(fps=24, end=2, cuts=[dict(at=0), dict(at=0.001)]))
        with self.assertRaises(ValueError):
            camera(dict(eye=[0, 0, 3], aim=[0, 0, 0], mm=34), 640)

    def test_geometry(self):
        lib = Library("example")
        i = dict(file="blocks.glb")
        self.assertIs(lib.get(i["file"]), lib.get(i["file"]))
        self.assertEqual(lib.reads, 1)
        with Scene(lib, [i]) as q:
            c = dict(eye=[0, -6, 1], aim=[0, 0, 1], mm=38)
            im = q.draw(c, {}, 0, (321, 181))
            self.assertEqual(im.object[90, 160], 3)
            self.assertAlmostEqual(im.depth[90, 160], 5.68, places=4)
            self.assertTrue(not np.any(im.flow))
            c["eye"][0] = 0.02
            c["aim"][0] = 0.02
            moved = q.draw(c, {}, 0.5, (321, 181))
            np.testing.assert_allclose(
                moved.flow[90, 160], [-0.02 * 321 * 38 / 36 / 5.68, 0], atol=5e-5
            )
            again = q.draw(c, {}, 0.5, (321, 181))
            self.assertTrue(not np.any(again.flow))

    def test_motion(self):
        lib = Library("fixtures")
        s = json.loads(Path("setups.json").read_text())["01"]
        frames = {}
        for mode in [False, True]:
            with Scene(lib, s["items"]) as stage:
                for t in [0, 0.271, 1.3, 1.301, 2.0, 2.873, 5.94, 6.0, 7.0]:
                    args = s["camera"], s["light"], t, (640, 360)
                    r = stage.draw(*args, reuse=mode)
                    if not t:
                        base = stage.positions(1)[:, :3].copy()
                        self.assertTrue(np.all(r.flow == 0))
                    if t == 1.3:
                        vertices = stage.positions(1)[:, :3]
                        mask = base[:, 2] < 1.3
                        np.testing.assert_allclose(base[mask], vertices[mask], atol=1e-6)
                        self.assertGreater(abs(vertices - base).max(), 0.04)
                        self.assertGreater(abs(r.flow[r.person == 1]).max(), 0.4)
                    if not mode:
                        frames[t] = r
                    else:
                        for attr in ("rgb", "depth", "object", "person", "sun"):
                            self.assertTrue(
                                np.array_equal(getattr(frames[t], attr), getattr(r, attr)),
                                (t, attr),
                            )
                        np.testing.assert_allclose(r.flow, frames[t].flow, atol=0.001)
                    self.assertEqual(set(np.unique(r.person)), {0, 1, 2, 3})
                    self.assertTrue(np.isfinite(r.depth).all() and np.isfinite(r.flow).all())
        self.assertEqual(lib.reads, 4)
        self.assertTrue(np.array_equal(frames[0].rgb, frames[6].rgb))


if __name__ == "__main__":
    unittest.main()
