"""Regression checks with generated signals only. Run with python -m unittest."""

import unittest
from pathlib import Path
import json
import numpy as np
from ambient import PLACES, ambience, people
from objects import OBJECTS, INSTRUMENTS, instrument, action
from sound import track, render
from dsp import FS, frame_sample, silence, rng, level, clock, TWOPI
from space import ROOMS, Chamber, response, reflect, duck
from checks import arrival, bands
from meter import measure
from examples import examples, ORDER


class Tests(unittest.TestCase):
    def test_determinism(self):
        for name in OBJECTS + INSTRUMENTS:
            fn = action if name in OBJECTS else instrument
            x = fn(name, 481)
            self.assertTrue(np.array_equal(x, fn(name, 481)))
            self.assertFalse(np.array_equal(x, fn(name, 482)))
            self.assertLess(np.max(abs(x)), 1)
            if name in OBJECTS:
                from objects import MASS

                self.assertFalse(
                    np.array_equal(x, fn(name, 481, mass=MASS[name] * 1.777)), name
                )

    def test_sites(self):
        for name in PLACES:
            x = ambience(name, 1.51, seed=4)
            self.assertEqual(x.shape, (72480, 2))
            self.assertTrue(np.array_equal(x, ambience(name, 1.51, seed=4)))
            self.assertGreater(level(x), 1e-5)
            self.assertLess(np.max(abs(x)), 1.0)
        self.assertGreater(
            level(ambience("wind", 1, wind=6)), level(ambience("wind", 1, wind=0.5))
        )

    def test_count(self):
        self.assertEqual(level(people(2, 0)), 0)
        self.assertGreater(level(people(2, 25)), level(people(2, 4)))
        with self.assertRaises(ValueError):
            people(2, 301)

    def test_time(self):
        self.assertEqual(frame_sample(30000, "30000/1001"), FS * 1001)
        assert sorted(OBJECTS) == sorted(ORDER)
        for fps in [24, "24000/1001", "30000/1001", 50, 60]:
            for name in OBJECTS:
                cue = dict(frame=19, kind=name)
                if name in ("door", "stone"):
                    cue["stop_frame"] = 42
                y, marks = track(dict(fps=fps, cues=[cue], seconds=3, room=None))
                expected = (
                    round(19 * FS * 1001 / int(fps.split("/")[0]))
                    if isinstance(fps, str)
                    else round(19 * FS / fps)
                )
                self.assertEqual(marks[0][1], expected)
                self.assertLess(abs(arrival(y) - expected), FS / 60)
                self.assertFalse(y[:expected].any())

    def test_room(self):
        tail = []
        for k in ("outside", "small", "hall"):
            h = response(k)
            self.assertTrue(np.array_equal(h[0], [1.0, 1.0]))
            tail.append(np.sum(h[1200:] ** 2))
        self.assertTrue(tail[0] < tail[1] < tail[2])
        self.assertLess(
            Chamber((9.0, 13.0, 6.5), "cloth", "stone", "wood").time(),
            ROOMS["hall"].time(),
        )

    def test_voice(self):
        t = clock(3.163)
        speech = np.column_stack([0.09 * np.sin(TWOPI * 219 * t)] * 2).astype("f")
        speech[:FS] = 0
        bed = rng(2).normal(0, 0.032, speech.shape).astype("f")
        reduced = duck(bed, speech)
        self.assertLess(np.max(abs(bed[: FS // 2] - reduced[: FS // 2])), 2e-6)
        self.assertTrue(np.array_equal(duck(bed, np.zeros_like(bed)), bed))
        main, side, all_band = bands(bed, reduced, speech)
        self.assertLess(main, side - 4)
        y, _ = render(dict(seconds=3.163, room=None), speech)
        self.assertEqual(speech.shape, y.shape)

    def test_example(self):
        scene = json.loads(Path("example.json").read_text(encoding="utf-8"))
        x, _ = render(scene)
        i, l, tp = measure(x)
        self.assertLess(tp, 0)
        self.assertTrue(-50 < i < -15)
        self.assertEqual(len(list(examples())), 47)
        self.assertTrue(np.array_equal(x, render(scene)[0]))

    def test_invalid(self):
        for item in (
            dict(frame=100, kind="coin"),
            dict(frame=-1, kind="pen"),
            dict(frame=2, stop_frame=1, kind="door"),
        ):
            with self.assertRaises(ValueError):
                track(dict(seconds=1.0, cues=[item]))


if __name__ == "__main__":
    unittest.main()
