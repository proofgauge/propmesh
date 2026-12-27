"""Offline acceptance tests. No image files, compilers, or scene labels."""

import unittest

import numpy as np
from air import Air, envelope
from geometry import sphere


def base():
    return dict(eye=[0, -2, 1], look=[0, 1, 1], lens=30, bounds=[-3, -3, 0, 3, 3, 3], seed=72)


def window():
    return dict(
        base(),
        sun=[-0.75, 1, 0.45],
        mist=True,
        apertures=[[[x, 2, z] for x, z in [(-1, 1.06), (-0.51, 1.06), (-0.51, 1.7), (-1, 1.7)]]],
    )


def light():
    return dict(base(), lamps=[dict(point=[-0.25, 0.75, 1], radius=2, color=[1, 0.47, 0.2])])


def plate():
    return np.full((96, 160, 3), 0.032, "f")


class Scattering(unittest.TestCase):
    def setUp(self):
        self.z = np.full((96, 160), 4.4, "f")
        self.fx = Air(window(), self.z)
        self.img = plate()
        self.zone = (self.fx.path > 1.0e-4) & self.fx.indoor
        self.assertTrue(0.01 < self.zone.mean() < 0.49)
        self.img[self.zone] = 0.009

    def test_no_fill_and_bright_wall(self):
        a = self.fx.prepare(self.img)
        self.assertTrue(a.stats["shaft"])
        orig = self.img.copy()
        self.assertTrue(np.array_equal(a.frame(strength=0), orig))
        out = a.frame(t=0.4)
        self.assertTrue(np.array_equal(out[~self.zone], orig[~self.zone]))
        self.assertGreater((out - orig)[self.zone].std(), 0.001)
        bright = orig.copy()
        bright[self.zone] = 0.35
        self.assertFalse(self.fx.prepare(bright).apply)
        self.assertTrue(np.array_equal(bright, self.fx.frame(bright)))
        bright = orig.copy()
        bright[::4, ::4] = 0.56
        out = self.fx.frame(bright)
        self.assertTrue(np.array_equal(out[::4, ::4], bright[::4, ::4]))
        self.assertTrue(np.array_equal(orig, self.img))

    def test_strict_half_and_even_exposure(self):
        area = np.flatnonzero(self.zone)
        rgb = plate()
        rgb.reshape(-1, 3)[area[: len(area) // 2]] = 0.004
        t = self.fx.prepare(rgb)
        self.assertLessEqual(t.stats["fraction"], 0.5)
        self.assertFalse(t.apply)
        rgb.reshape(-1, 3)[area] = 0.002
        rgb[~self.zone] = 0.4
        self.assertFalse(self.fx.prepare(rgb).apply)
        self.assertFalse(self.fx.prepare(plate()).apply)

    def test_faces_and_words(self):
        ids = np.zeros(self.z.shape, int)
        ids[30:34, :] = 1
        ids[:, 61:64] = 2
        fx = Air(window(), self.z, ids)
        out = fx.frame(self.img)
        self.assertTrue(np.array_equal(out[ids != 0], self.img[ids != 0]))
        self.assertTrue((out > self.img).any())

    def test_distance_and_shadow(self):
        np.testing.assert_array_equal(Air(window(), self.z * 0.01).path, 0)
        frame = np.array([[-5, -5, 0], [1, 0, 0], [0, 1, 0], [0, 0, 1]], "f")
        black = np.full((16, 16), -2.0, "f")
        self.assertFalse(Air(window(), self.z, shadow=(frame, black)).prepare(self.img).apply)

    def test_lamp_range(self):
        fx = Air(light(), self.z)
        self.assertEqual(fx.lamps[0, 3], 1)
        self.assertFalse(fx.prepare(plate() * 10).apply)
        rgb = plate() * 0.31
        self.assertTrue(fx.prepare(rgb).apply)
        p = np.array([[0, 0, 0], [0.5, 0, 0], [0.95, 0, 0], [1, 0, 0], [1.1, 0, 0]])
        lamp = np.array([0.0, 2.0, 0.0, 1.0, 1.0, 1.0, 1.0])
        d = np.array([[0.0, 1.0, 0.0]])
        ext = np.array([4.0])
        v = [sphere(eye, d, ext * 0, ext, lamp)[0] for eye in p]
        self.assertTrue(v[0] > v[1] > v[2] > 0)
        self.assertEqual(v[3:], [0, 0])
        self.assertEqual(sphere(p[0], d, ext * 0, ext * 0.25, lamp)[0], 0)
        np.testing.assert_array_equal(fx.energy(p[3:] + fx.lamps[0, :3]), 0)

    def test_motion_and_repeatability(self):
        tracks = [dict(point=[0, 0, 1], time=0, velocity=[0.1, 0, 0.12])]
        q = envelope(self.fx, 0, 24, 4, tracks)
        self.assertLessEqual(np.max(abs(np.diff(q, axis=0))), 1 / 6 + 1e-6)
        seq = [self.fx.frame(self.img, i / 24, actors=tracks, tint=v) for i, v in enumerate(q)]
        self.assertFalse(np.array_equal(seq[0], seq[-1]))
        self.assertTrue(
            np.array_equal(seq[0], self.fx.frame(self.img, 0, actors=tracks, tint=q[0]))
        )
        for rgb in seq:
            np.testing.assert_array_equal(rgb[~self.zone], self.img[~self.zone])

    def test_invalid(self):
        for v in (0, np.inf, np.nan):
            with self.assertRaises(ValueError):
                Air(base(), self.z * v)
        with self.assertRaises(ValueError):
            Air(window(), self.z, self.z[:3])
        with self.assertRaises(ValueError):
            self.fx.frame(self.img, strength=-1)
        with self.assertRaises(ValueError):
            self.fx.prepare(self.img[0])


if __name__ == "__main__":
    unittest.main()
