import unittest
import numpy as np
from ambient import ambience, people
from rain import SURFACES, storm, intensity
from village import ACTIONS, schedule
from soak import range60, COUNTS
from dsp import level, db, FS
from sound import track


class Changes(unittest.TestCase):
    def test_schedule(self):
        orders = set()
        for seed in range(128):
            e = list(schedule(600, seed))
            a, b = range60(e, 600)
            self.assertTrue(12 <= a <= b <= 25)
            self.assertGreater(np.std(np.diff([j[0] for j in e])), 0.4)
            keys = [j[1] for j in e]
            self.assertEqual(set(keys[:7]), set(ACTIONS))
            self.assertTrue(all(x != y for x, y in zip(keys, keys[1:])))
            orders.add(tuple(keys))
        self.assertEqual(len(orders), 128)

    def test_rain(self):
        self.assertFalse(ambience("rain", 1, rain=0).any())
        with self.assertRaises(ValueError):
            ambience("rain", 1, surface="other")
        a, b = storm(600, 1204)
        np.testing.assert_allclose(intensity(a, (a, b)), b)
        self.assertEqual(len(set(b)), 3)
        self.assertTrue(np.all((np.diff(a) >= 20) & (np.diff(a) <= 60)))
        clips = [ambience("rain", 3, surface=k) for k in SURFACES]
        self.assertTrue(
            all(
                abs(np.corrcoef(x.ravel(), y.ravel())[0, 1]) < 0.84
                for i, x in enumerate(clips)
                for y in clips[i + 1 :]
            )
        )

    def test_levels(self):
        levels = []
        for n in COUNTS:
            log = []
            y = people(7.5, n, 272, events=log)
            self.assertEqual(len(set(e[3] for e in log if e[6] == "near")), 2 if n == 4 else 3)
            levels.append(db(level(y)))
        print("raw 7.5s dBFS", levels)
        self.assertTrue(np.all(np.diff(levels) > 0))

    def test_changes(self):
        spec = {"count": 40, "changes": [dict(at=2, state="quiet", fade=0.9), dict(at=5, state="rise")]}
        y = track(dict(seconds=9, room=None, people=spec, seed=41))[0]
        self.assertGreater(db(level(y[7 * FS : 8 * FS]) / level(y[3 * FS : 5 * FS])), 18)
        with self.assertRaises(ValueError):
            people(2, 4, changes=[dict(at=1, fade=0.12, state="quiet")])
        with self.assertRaises(ValueError):
            people(2, 4, changes=[dict(at=1, state="quiet"), dict(at=1.06, state="rise")])

    def test_town(self):
        y = ambience("town", 20, seed=1205)
        a = y.reshape(50, -1)
        self.assertGreater(np.ptp(db(np.sqrt((a * a).mean(1)))), 8)
        v = abs(np.fft.rfft(y.mean(1))) ** 2
        self.assertLess(v[20 * 4000 :].sum() / v.sum(), 0.02)
