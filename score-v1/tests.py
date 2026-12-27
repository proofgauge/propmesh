"""Small deterministic tests, separate from long render and listening gates."""

from pathlib import Path
import json, tempfile, unittest
import numpy as np
from scipy.io.wavfile import write
from conductor import align, score, accompany, perform
from contours import compare, material
from meter import decode
from phrases import PALETTES, Scene, theme
from score import render
from dsp import samples, silence, FS


class Checks(unittest.TestCase):
    def test_forms(self):
        for raw in (True, False):
            data = material(raw)
            self.assertEqual(len(data), 21)
            self.assertEqual(len(set(map(tuple, data.values()))), 21)

    def test_matching(self):
        a = theme("end", 1)
        self.assertEqual(compare(a, [(p - 6, 1.8 * t) for p, t in a]), (9, 9, 1, 1))
        self.assertLess(compare(a, theme("end", 3))[2], 0.2)

    def test_cuts(self):
        v = np.full(FS * 4, 0.11, dtype="f")
        plan = [Scene(2, "grief"), Scene(2, "light")]
        self.assertEqual(align(plan, v)[1][0][2], "no pause")
        v[samples(1.45) : samples(1.9)] = 0
        stops, cuts = align(plan, v)
        self.assertTrue(1.54 < stops[1] < 1.82 and stops[-1] == 4)
        self.assertEqual(cuts[0][2], "pause")
        self.assertEqual(align(plan, v, [[2.1, 2.4]])[1][0][2], "no pause")

    def test_silent_voice(self):
        a = silence(2)
        b = a + 0.015
        self.assertTrue(np.array_equal(accompany(b, a)[0], b))

    def test_deterministic(self):
        a = [Scene(1.27, "end", 2), Scene(1.05, "morning", 3)]
        x, _ = score(a, 29)
        self.assertTrue(np.array_equal(x, score(a, 29)[0]))
        self.assertFalse(np.array_equal(x, score(a, 28)[0]))
        self.assertEqual(len(x), samples(2.32))
        self.assertTrue(np.max(abs(x[[0, -1]])) < 1e-6 and np.isfinite(x).all())

    def test_six(self):
        for i, k in enumerate([67, 43, 59, 64, 72, 35]):
            x = perform([(0, FS, i, k, 0.26, 0, 1, 447)], 2 * FS)
            self.assertTrue(np.max(abs(x)) > 0.03)
            self.assertTrue(np.isfinite(x).all())

    def test_invalid(self):
        for args in [(0, "end"), (1, "unknown"), (2, "end", 4), (float("nan"), "end")]:
            with self.assertRaises(ValueError):
                Scene(*args)
        with self.assertRaises(ValueError):
            align([Scene(4, "grief")], np.ones(FS, "f"))
        with self.assertRaises(ValueError):
            align([])

    def test_local_file(self):
        with tempfile.TemporaryDirectory() as root:
            folder = Path(root)
            spec = folder / "test.json"
            spec.write_text(json.dumps({"scenes": [{"mood": "end", "seconds": 2.25}]}))
            target = folder / "test.m4a"
            input_file = folder / "signal.wav"
            x = np.zeros(samples(2.25), "f")
            x[FS : FS * 2] = 0.15 * np.sin(np.arange(FS) * 2 * np.pi * 173 / FS)
            write(input_file, FS, x)
            r = render(spec, target, input_file)
            self.assertAlmostEqual(r["seconds"], 2.25, places=3)
            self.assertTrue(-24 < r["LUFS"] < -22 and r["clips"] == 0)
            with self.assertRaises(FileExistsError):
                render(spec, target)
            render(spec, folder / "music.wav", input_file, True)
            self.assertEqual(len(decode(folder / "music.wav")), len(x))
            spec.write_text(
                json.dumps({"scenes": [{"mood": "morning", "seconds": 0.25}]})
            )
            self.assertEqual(render(spec, folder / "short.wav")["seconds"], 0.25)


if __name__ == "__main__":
    unittest.main()
