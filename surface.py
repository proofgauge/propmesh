"""Hand-laid fibre, vellum, cut wax and clay surfaces. No scanned textures."""

from dataclasses import dataclass

import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import map_coordinates, maximum_filter, minimum_filter

from letters import Lettering


def clamp(a):
    return np.clip(a, 0, 1)


def bytes_rgb(a):
    return np.clip(a + 0.5, 0, 255).astype("uint8")


@dataclass(eq=False)
class Surface:
    name: str
    color: np.ndarray
    normal: np.ndarray
    base: np.ndarray | None = None
    clock: np.ndarray | None = None
    roughness: float = 0.85
    metallic: float = 0.0

    def at(self, fraction):
        if self.clock is None or fraction >= 1:
            return self.color
        if fraction <= 0:
            return self.base
        t = round(fraction * 65534)
        return np.where((self.clock <= t)[:, :, None], self.color, self.base)


def gradients(h):
    v, u = np.gradient(h.astype("f"))
    scale = 127.49 / np.sqrt(1 + u * u + v * v)
    return bytes_rgb(127.5 + np.stack([-u * scale, v * scale, scale], -1))


def noise(rng, w, h):
    def band(sx, sy=None):
        sy = sy or sx
        a = rng.standard_normal((int(h / sy) + 3, int(w / sx) + 3), dtype="f")
        y, x = np.mgrid[:h, :w].astype("f")
        return map_coordinates(a, [y / sy, x / sx], order=1, mode="nearest")

    return band


def fill(rgb, lum):
    return np.stack([lum * k for k in rgb], axis=2)


def slab(name, hue, seed=0, rough=0.73, metal=0.0):
    rng = np.random.default_rng(seed)
    w = 384
    h = 384
    field = noise(rng, w, h)
    u = field(64)
    v = field(14)
    grain = field(1.7)
    fine = field(1)
    q = 0.054 * u + 0.036 * v + 0.051 * fine + 0.063 * grain
    relief = 0.071 * grain + 0.066 * fine
    if name in ("desk", "board", "rule"):
        stripes = field(2.4, 96) + 0.73 * field(5, 164) + 1.16 * field(19, 278)
        q += 0.081 * stripes
        relief += 0.108 * stripes
    if name in ("hide", "binding", "strap"):
        folds = np.maximum(abs(field(6)) - 0.89, 0)
        q -= folds * 0.166
        relief -= folds * 0.67
    if name in ("fired", "pumice"):
        pore = clamp((field(4) - 0.74) * 2.74)
        q -= 0.391 * pore
        relief -= 1.45 * pore
    if metal:
        q += 0.086 * field(2, 218)
        relief *= 0.21
    return Surface(
        name,
        bytes_rgb(fill(hue, 1 + q)),
        gradients(relief),
        roughness=rough,
        metallic=metal,
    )


SIZE = {
    "papyrus": (1920, 1088),
    "skin": (1792, 1220),
    "codex": (1088, 1456),
    "letter": (1408, 1104),
    "wax": (1232, 896),
    "sherd": (1344, 1056),
}
AREAS = {
    "papyrus": (0.16, 0.17, 0.85, 0.868),
    "skin": (0.196, 0.127, 0.861, 0.91),
    "codex": (0.112, 0.119, 0.911, 0.862),
    "letter": (0.134, 0.194, 0.86, 0.839),
    "wax": (0.124, 0.127, 0.902, 0.863),
    "sherd": (0.219, 0.318, 0.775, 0.763),
}


def paper(kind, text, style, age, seed, index=0, opposite="", side=0):
    rng = np.random.default_rng(seed + index * 1381 + side * 41)
    w, h = SIZE[kind]
    x = (np.arange(w, dtype="f") / w)[None, :]
    y = (np.arange(h, dtype="f") / h)[:, None]
    band = noise(rng, w, h)
    macro = band(138)
    middle = band(37)
    small = band(7)
    fine = band(1)
    grit = band(2)
    wear = clamp(0.572 * middle + 0.14 * small + 0.36 * macro - 0.427)
    edge = np.minimum(np.minimum(x, 1 - x), np.minimum(y, 1 - y))
    edge = np.exp(-edge * 26)
    spots = clamp((grit + 0.311 * small - 1.78) * 1.83)
    lum = (
        1 + 0.031 * macro + 0.019 * middle + 0.017 * small + 0.026 * fine + 0.023 * grit
    )
    lum -= age * (0.129 * wear + 0.217 * edge + 0.119 * spots)
    height = 0.052 * grit + 0.087 * fine + 0.079 * small
    if kind in ("papyrus", "letter"):
        warp = band(1.66, 41)
        weft = band(93, 1.72)
        # Two orthogonal plies. Short gaps expose the vertical backing.
        strips = band(34, 412)
        fibre = band(211, 10) + 0.68 * band(481, 24)
        top = clamp(1.25 + 0.52 * strips)
        fibres = (
            0.067 * top * weft
            + 0.066 * (1.24 - top) * warp
            + 0.024 * fibre
            + 0.013 * strips
        )
        lum += fibres
        height += 0.163 * weft + 0.062 * warp + 0.25 * fibre
        base = [226 - 37 * age, 196 - 49 * age, 142 - 54 * age]
        if kind == "papyrus":
            for k in [0.118, 0.53, 0.895]:
                d = x - k + 0.0011 * np.sin(31 * y) + 0.0016 * band(152)
                h1 = clamp(1 - abs(d) / 0.0021)
                lum -= h1 * 0.213 + 0.076 * ((d > 0) & (d < 0.024))
                height += 0.985 * clamp(d / 0.003) * clamp((0.018 - d) / 0.012)
        else:
            for v, k in [(y, 0.33), (y, 0.667), (x, 0.499)]:
                d = v - k
                lum += 0.095 * np.exp(-abs(d + 0.004) * 206) - 0.162 * np.exp(
                    -abs(d) * 383
                )
                height -= 1.846 * np.exp(-abs(d) * 306)
    elif kind in ("codex", "skin"):
        coarse = (side + index) % 2 == 0
        base = (
            [236 - 21 * age, 223 - 35 * age, 183 - 44 * age]
            if kind == "codex"
            else [211 - 44 * age, 168 - 39 * age, 112 - 34 * age]
        )
        pits = clamp((grit * 1.13 + small * 0.229 - 1.59) * 3.0)
        amount = (0.698 + 0.22 * age) if coarse else 0.171
        follicles = amount * pits * (0.521 + 0.24 * clamp(macro))
        height -= follicles * 0.971
        lum -= follicles * 0.309 + 0.039 * clamp(band(52, 13))
        if coarse:
            lum *= 0.969
        if kind == "skin":
            d = x - 0.129 - 0.0016 * np.sin(9 * y)
            lum -= 0.238 * np.exp(-abs(d) * 440)
            height -= 0.86 * np.exp(-abs(d) * 470)
    elif kind == "wax":
        base = [115.0, 64.0, 36.0]
        polish = band(119, 6)
        lum += 0.046 * polish + 0.066 * middle
        height = 0.116 * polish + 0.018 * fine + 0.065 * grit
    else:
        base = [194.0, 105.0, 69.0]
        ring = band(191, 4.8)
        lum += 0.052 * ring + 0.056 * grit - 0.32 * spots
        height += 0.149 * ring + 0.117 * grit - 0.87 * spots
    hand = Lettering(text, style, seed + 71 + index, w, h, AREAS[kind])
    ink, clock = hand.layers()
    # Score baselines with a shallow stylus before any pigment is deposited.
    ruling = Image.new("L", (w, h))
    brush = ImageDraw.Draw(ruling)
    if kind not in ("wax", "sherd"):
        for x0, b, x1, amp in hand.baselines:
            line = [
                (x0 + (x1 - x0) * u, b + amp * 4 * u * (1 - u))
                for u in np.linspace(0, 1, 57)
            ]
            brush.line(line, fill=170, width=2)
    ruling = np.asarray(ruling, dtype="f") / 255
    height -= 0.323 * ruling
    lum -= ruling * 0.131
    if opposite and kind == "codex":
        reverse = Lettering(
            opposite, style, seed + 72 + index, w, h, AREAS[kind]
        ).layers()[0]
        lum -= reverse[:, ::-1] * (0.069 + 0.027 * age)
    raw = bytes_rgb(fill(base, lum))
    if kind == "wax":
        rim = maximum_filter(ink, 9) - ink
        height -= 2.77 * ink
        height += 0.884 * rim
        cut = clamp(ink * 1.35)
        color = raw.astype("f") * (1 - 0.74 * cut[:, :, None] + 0.376 * rim[:, :, None])
        clock = minimum_filter(clock, 9)
    else:
        # Mild capillary spread follows the support. Preserve the dry nib edge.
        size = (3, 7) if kind in ("papyrus", "letter") else (3, 3)
        fringe = maximum_filter(ink, size)
        border = fringe - ink
        stain = clamp(0.23 + 0.114 * grit + 0.093 * fine + 0.103 * small)
        absorb = clamp(
            ink * (1.07 + 0.059 * grit + 0.045 * fine - 0.142 * age * wear)
            + stain * border
        )
        pigment = fill(
            [38.0 + age * 19, 26.0 + age * 10, 18.0 + age * 7],
            1 + 0.085 * grit + 0.086 * fine + 0.113 * small,
        )
        color = raw * (1 - absorb[:, :, None]) + pigment * absorb[:, :, None]
        height += 0.076 * ink
        clock = minimum_filter(clock, size)
    return Surface(
        kind + str(index) + "_" + str(side),
        bytes_rgb(color),
        gradients(height),
        raw,
        clock,
        0.48 if kind == "wax" else 0.89,
    )
