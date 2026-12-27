"""Cross-sections of yarns at the plain, twill, weft-faced and five-end satin bindings."""

import numpy as np
from PIL import Image
from catalog import FIBERS

N = 40
PP = 32


def binding(w):
    y, x = np.indices((N, N))
    if w == "plain":
        return ((x + y) % 2 == 0).astype("f")
    if w == "twill":
        return ((x - y) % 4 < 2).astype("f")
    if w == "tapestry":
        return ((x + 2 * y) % 4 == 0).astype("f")
    if w == "satin":
        return ((x - 2 * y) % 5 != 0).astype("f")
    raise KeyError(w)


def smooth(x):
    return x * x * (3 - 2 * x)


def texture(c):
    r = np.random.default_rng(c.seed + 411)
    rough, sheen, hair = FIBERS[c.fiber]
    mat = binding(c.weave)
    size = N * PP
    y, x = np.mgrid[0:size, 0:size].astype("f") / PP + 0.5 / PP
    ratio = c.mm / c.pitch

    def system(u, v, grid):
        # Yarn centres stay exactly one pitch apart on the neutral section.
        idx = u.astype(int)
        d = u - (idx + 0.5)
        phase = r.uniform(0, 6.28, size=N).astype("f")[idx]
        t = v * (2 * np.pi / N)
        d += hair * 0.154 * np.sin(t * 9 + phase) + 0.011 * np.sin(23 * t - phase)
        rad = (
            0.5 * ratio * (1 + hair * 0.57 * np.sin(t * 6 + phase) + hair * 0.129 * np.cos(27 * t + phase))
        )
        j = np.floor(v - 0.5).astype(int)
        mix = smooth(v - 0.5 - j)
        lift = (1 - mix) * grid[j % N, idx] + mix * grid[(j + 1) % N, idx]
        q = np.clip(d / rad, -1, 1)
        section = np.sqrt(np.maximum(0.0, 1 - q * q))
        slope = 38 * q + 42 * t + phase + 1.4 * np.sin(7 * t + phase)
        ply = np.sin(slope) + 0.38 * np.cos(2 * slope + phase)
        height = 0.605 * rad * section + 0.365 * ratio * lift + 0.011 * ply
        height -= np.maximum(abs(d) - rad, 0) * 3
        variation = r.uniform(-1, 1, size=N).astype("f")[idx]
        light = (
            0.649
            + 0.237 * section
            + 0.081 * lift
            + 0.043 * ply
            + 0.065 * variation
            + 0.037 * np.cos(q * 73 - t * 62 + phase)
        )
        return height, light

    a, key = system(x, y, mat)
    b, fill = system(y, x, 1 - mat.T)
    pick = smooth(np.clip((a - b) * 32 + 0.5, 0, 1))
    h = (b + pick * (a - b)).astype("f")
    light = (fill + pick * (key - fill)) * (0.724 + 0.276 * np.minimum(1, np.maximum(a, b) * 1.917))
    fibre = r.normal(0, hair * 0.25 + 0.013, (size, size)).astype("f")
    h += fibre * 0.024
    light += fibre
    if c.fiber == "silk":
        # Smooth filaments still occlude one another at a tightly packed crossing.
        light *= 1 - 0.35 * np.clip((0.831 - light) / 0.416, 0, 1)

    def diff(axis):
        return (np.roll(h, -1, axis) - np.roll(h, 1, axis)) * (0.5 * PP)

    # Tangent x, tangent y, occlusion. The texture origin is at the bottom left.
    gx = -diff(1)
    gy = -diff(0)
    strength = (0.6 + hair * 0.9) / np.sqrt(1 + gx * gx + gy * gy)
    rgb = np.stack([0.5 + 0.5 * strength * gx, 0.5 + 0.5 * strength * gy, light], axis=-1)
    return np.uint8(np.clip(rgb[::-1] * 255 + 0.5, 0, 255))


def build(c, folder):
    Image.fromarray(texture(c)).save(folder / "yarn.png", compress_level=2)
