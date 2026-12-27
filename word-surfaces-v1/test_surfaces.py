import unittest

import cv2
import numpy as np
import strokes
import surfaces
from gallery import SPEC


class OpticalTests(unittest.TestCase):
    def setUp(self):
        self.rgb = np.random.default_rng(111).integers(0, 255, (180, 320, 3), "uint8")
        self.mask = strokes.mask(self.rgb.shape, "rest", 0.5, 0.48, 0.19)[0]
        self.core = cv2.resize(self.mask, (320, 180), interpolation=cv2.INTER_AREA) == 1

    def test_centres_do_not_swim(self):
        for name in SPEC:
            func = getattr(surfaces, name)
            first = func(self.rgb, self.mask, 0.1)
            last = func(self.rgb, self.mask, 3.4)
            self.assertEqual(first.shape, self.rgb.shape)
            self.assertEqual(first.dtype, self.rgb.dtype)
            np.testing.assert_array_equal(first[self.core], last[self.core])
            np.testing.assert_array_equal(first, func(self.rgb, self.mask, 0.1))
            if name in ("glass", "river", "night", "dusk", "wool"):
                self.assertFalse(np.array_equal(first, last))

    def test_invalid_masks(self):
        for bad in (self.mask[::2], self.mask * 2, self.mask - 1, self.mask * np.nan):
            with self.assertRaises(ValueError):
                surfaces.wood(self.rgb, bad, 0)

    def test_protected_region(self):
        for name in SPEC:
            with self.assertRaises(ValueError):
                getattr(surfaces, name)(self.rgb, self.mask, 1, exclude=self.core)
