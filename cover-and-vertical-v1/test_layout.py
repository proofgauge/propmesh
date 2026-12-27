import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from camera import example
from layout import cover, limits, reel, validate
from render import label
from tracks import source


class TestCamera(unittest.TestCase):
    def setUp(self):
        self.scene = example(0)

    def test_frames(self):
        boxes = []
        for _, g, c, d, i in reel(self.scene, (180, 320), 5):
            b = limits(g, c, (180, 320))
            for key in ("body", "head"):
                self.assertTrue(1 / 3 < (b[key][0] + b[key][2]) / 2 < 2 / 3)
            self.assertLess(b["whole"][3], 0.75)
            self.assertTrue(np.linalg.norm(d) > 0.1)
            boxes.append(i)
        self.assertEqual(set(boxes), set(range(5)))

    def test_no_word_injection(self):
        for word in ([], ["A", "B", "C", "D"], ["a b"]):
            with self.assertRaises(ValueError):
                validate(dict(self.scene.person, words=word))
        with self.assertRaises(ValueError):
            validate(dict(self.scene.person, extra="new"))

    def test_small(self):
        size = (160, 90)
        g, c, s = cover(self.scene, 2, size)
        rgb, ids = self.scene.image(g, c, s.time, size)
        im, contrast = label(self.scene, rgb, ids, s.title)
        self.assertGreater(contrast, 4.5)
        self.assertEqual(im.size, size)

    def test_female_guard(self):
        self.scene.person["female"] = True
        for i in range(8):
            g, cam, _ = cover(self.scene, i, (1600, 900))
            self.assertGreaterEqual(cam[3, 0], 0)
            _, t, _, b = limits(g, cam, (1600, 900))["head"]
            self.assertLess(b - t, 0.141)

    def test_roundtrip(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp)
            spec = json.loads(Path("examples.json").read_text())[0]
            spec["person"]["mesh"] = "body.npz"
            spec["place"]["mesh"] = "ground.npz"
            (path / "input.json").write_text(json.dumps(spec))
            frames = [self.scene.subject(t, [0, 0, 0]) for t in (0, 3, 6)]
            (v, f, c, k), _ = frames[0]
            np.savez(
                path / "body.npz",
                points=np.stack([g[0] for g, _ in frames]),
                triangles=f,
                rgb=c,
                tags=k,
                seconds=[0, 3, 6],
                target=np.stack([q for _, q in frames]),
            )
            p, f, c, k = self.scene.place
            np.savez(path / "ground.npz", points=p, triangles=f, rgb=c)
            again = source(path / "input.json")
            g, q = again.subject(3, [0, 0, 0])
            np.testing.assert_allclose(frames[1][0][0], g[0])
            np.testing.assert_allclose(again.place[0], p)


if __name__ == "__main__":
    unittest.main()
