"""Periodic mineral, earth, textile and grain fields. Distances on maps in metres."""

from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import map_coordinates

ROOT = Path(__file__).resolve().parent.parent
# Base texture, linear scale, roughness, metal fraction
MATS = {
    "Tuff": ("tuff", 1.65, 0.92, 0),
    "Brick": ("brick", 1.66, 0.87, 0),
    "Lime": ("lime", 1.74, 0.81, 0),
    "Paving": ("flag", 1.45, 0.71, 0),
    "Chalk": ("flag", 1.07, 0.57, 0),
    "Mortar": ("earth", 1.22, 0.96, 0),
    "Road": ("earth", 2.35, 0.94, 0),
    "Stucco": ("stucco", 2.9, 0.85, 0),
    "Timber": ("wood", 1.52, 0.62, 0),
    "Reed": ("wood", 0.45, 0.72, 0),
    "Ash": ("ash", 0.68, 0.97, 0),
    "Carbon": ("carbon", 0.28, 0.96, 0),
    "Ember": ("carbon", 0.18, 0.88, 0),
    "Terracotta": ("stucco", 0.48, 0.69, 0),
    "Bronze": ("stucco", 0.33, 0.4, 0.72),
    "Iron": ("lime", 0.48, 0.58, 0.68),
    "Wool": ("wool", 0.68, 0.96, 0),
    "Leaf": ("stucco", 0.085, 0.74, 0),
    "Water": (None, 1, 0.12, 0.05),
    "WickLight": (None, 1, 0.65, 0),
}


def pack(name, base, heights, marks=0):
    # JPEG row 0 is v=0. Positive green in the tangent basis points towards -V.
    v = heights
    dx = (np.roll(v, 1, 1) - np.roll(v, -1, 1)) * 0.5
    dy = (np.roll(v, -1, 0) - np.roll(v, 1, 0)) * 0.5
    n = np.stack((dx, dy, np.ones_like(v)), 2)
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    for kind, rgb, q in [
        ("color", np.float32(base) + marks, 93),
        ("normal", 127.5 * n + 127.5, 91),
    ]:
        Image.fromarray(np.clip(rgb, 0, 255).astype("uint8")).save(
            ROOT / "maps" / f"{name}_{kind}.jpg", quality=q - 4, subsampling=0
        )


def material(name, size, seed):
    rng = np.random.default_rng(seed)
    y, x = np.indices((size, size), dtype="f")

    def field(scale, vs=None, u=x, v=y):
        w, h = max(2, round(size / scale)), max(2, round(size / (vs or scale)))
        if h == w == size and u is x:
            return rng.standard_normal(x.shape, dtype="f")
        coarse = rng.standard_normal((h, w), dtype="f")
        return map_coordinates(
            coarse, [v * (h / size), u * (w / size)], order=3, mode="grid-wrap"
        )

    def ramp(f):
        return np.clip(f, 0, 1)

    def color(a, b=0):
        return a[..., None] + np.asarray(b)[..., None] * np.float32([0.92, 0, -1])

    f, g, grain = field(1), field(2.5), field(6)
    d, p, q = field(24), field(84), field(262)
    fracture = field(157) + 0.55 * p + 0.24 * d + 0.075 * grain + 0.03 * g + 0.01 * f
    pit = ramp((g * 0.88 + grain * 0.49 + 0.53 * d + 0.24 * f - 1.77) * 1.55)
    if name in ("lime", "flag"):
        flag = name == "flag"
        u = x * 0.07 + grain * 0.36 + g * 0.2
        r = field(6, 2.9, x + q * 16 + d * 3, y + 0.25 * u + 2 * grain)
        seam = np.exp(-np.abs(fracture) * 90) * ramp(d + 0.38)
        fossils = ramp((grain + 0.39 * g + 0.21 * f - 1.55) * 2)
        stain = ramp(
            (p * 0.74 + q * 0.55 + 0.67 * d + 0.53 * grain + 0.24 * f - 0.8) * 1.32
        )
        blush = field(120, 40)
        veining = np.sin(
            6.28318 * (y * 11 / size + 0.44 * p + 0.14 * d + 0.032 * grain)
        )
        chisel = ramp(0.69 * field(155) + 0.37 * d - 0.53) * field(
            12, 2, x, y + 6 * np.sin(x * 6.28318 * 4 / size) + d + g * 0.3
        )
        l = (
            8 * q
            + 7 * p
            + 8 * d
            + 5 * grain
            + 5 * g
            + 8 * f
            + 5 * r
            - 45 * pit
            - 33 * seam
            + 21 * fossils
            - 25 * stain
            + 3 * veining
            + 10 * chisel
        )
        height = (
            2.1 * d
            + 2.4 * p
            + 0.91 * grain
            + 0.32 * g
            + 0.115 * f
            + 0.13 * r
            - 1.15 * pit
            - 0.78 * seam
            + 0.44 * chisel
            - 0.59 * stain
        )
        pack(
            name,
            [194, 179, 153] if flag else [195, 174, 144],
            height * (0.48 if flag else 0.85),
            color(l * (0.79 if flag else 0.98), blush * 3 + 4 * stain - 4 * q),
        )
    elif name in ("tuff", "brick"):
        if name == "tuff":
            s = ramp(1.8 * (grain + 0.44 * g + d * 0.4 - 1.1))
            pack(
                name,
                [164, 121, 87],
                3 * d + 2.6 * p + grain + 0.5 * g + 0.25 * f - 1.7 * s - 1.9 * pit,
                color(
                    10 * p + 13 * d + 11 * grain + 11 * g + 11 * f - 33 * s - 55 * pit,
                    8 * q,
                ),
            )
        else:
            # Horizontal fired-clay courses in chalk mortar.
            v = y / 54 + 0.011 * grain + 0.025 * d + 0.006 * g
            u = x / 216 + 0.5 * (np.floor(v) % 2) + 0.009 * d + 0.002 * grain
            edge = np.minimum(
                np.abs(v - np.round(v)) * 54, np.abs(u - np.round(u)) * 216
            )
            t = ramp((edge - 2.8 - 0.42 * g - 0.27 * f) / 1.78)
            h = rng.uniform(-1, 1, (16, 4))[
                np.int32(np.floor(v)) % 16, np.int32(np.floor(u)) % 4
            ]
            pack(
                name,
                [187, 161, 132],
                t * (1.94 + 0.45 * d)
                + 0.21 * grain
                + 0.15 * g
                + 0.154 * f
                - 0.51 * pit,
                color(
                    7 * q
                    + 4 * d
                    + 8 * grain
                    + 11 * g
                    + 14 * f
                    - 22 * pit
                    + (22 * h - 36) * t,
                    32 * t,
                ),
            )
    elif name == "stucco":
        # Older red coat showing through limewash along worn edges.
        band = (
            field(58, 142) + 0.42 * q + 0.31 * d + 0.21 * grain + 0.115 * g + 0.08 * f
        )
        through = ramp((band - 1.35) * 6)
        scab = ramp((band - 1.12) * 5)
        fleck = ramp((g + f * 0.45 + grain * 0.65 - 1.78) * 2)
        pack(
            name,
            [222, 205, 177],
            0.67 * d
            + 0.23 * grain
            + 0.12 * g
            + 0.09 * f
            - 0.84 * through
            - 0.48 * scab
            - 0.3 * fleck,
            color(
                7 * q
                + 6 * p
                + 5 * d
                + 5 * grain
                + 7 * f
                - 15 * scab
                - 29 * through
                - 25 * fleck,
                4 * q + 7 * through,
            ),
        )
    elif name == "earth" or name == "ash":
        ash = name == "ash"
        stone = ramp((grain + 0.37 * g + 0.14 * f - 1.42) * 3)
        fleck = ramp((g + 0.56 * f + 0.38 * grain - 1.67) * 3)
        height = (
            0.84 * d + 0.54 * grain + 0.43 * g + 0.22 * f + stone * 0.83 + fleck * 0.54
        )
        k = (
            12 * q
            + 9 * p
            + 9 * d
            + 9 * grain
            + 11 * g
            + 12 * f
            + 24 * stone
            + 27 * fleck
        )
        if ash:
            k += 9 * f - 53 * pit - 49 * ramp((-g - 0.58 * f - d * 0.3 - 1.35) * 2)
        pack(
            name,
            [170, 162, 149] if ash else [140, 115, 89],
            height,
            color(k, 1 if ash else 4 * q),
        )
    elif name == "wood":
        # Cut across growth rings, deflect fibres around a few knots.
        v = y + 4 * p + d * 1.3 + g * 0.2 + f * 0.08 + field(226) * 16
        heart = 0
        knots = 0
        for i in range(7):
            px, py = rng.random(2) * size
            a, b = (
                (t - j + size * 0.5) % size - size * 0.5 for t, j in ((x, px), (y, py))
            )
            r = np.hypot(a * 0.5, b)
            c = rng.uniform(12, 37)
            v += b * np.exp(-((r / (2 * c)) ** 2)) * 1.32
            heart += np.exp(-((r / (c * 0.71)) ** 2))
            knots += np.exp(-((r / (c * 1.1)) ** 2)) * np.sin(0.49 * r + 0.3 * grain)
        long = field(234, 4, x, v)
        fiber = field(80, 1.55, x, v)
        ring = 2 * np.pi * v * (43 / size) + long * 0.76 + fiber * 0.22
        streak = ramp((field(138, 1.8, x, v) + 0.34 * g - 0.88) * 2)
        split = ramp((field(227, 2, x, v) + 0.46 * long + 0.15 * g - 1.63) * 4)
        marks = (
            10 * p
            + 7 * d
            + 6 * f
            + 8 * long
            + 7 * fiber
            + 5 * np.cos(ring)
            + 7 * knots
            - 41 * heart
            - 16 * streak
            - 38 * split
        )
        pack(
            name,
            [158, 110, 68],
            0.24 * long
            + 0.22 * fiber
            + 0.137 * np.cos(ring)
            - 0.26 * heart
            - 0.41 * streak
            - 0.8 * split
            + 0.094 * f,
            color(marks, 5 * p),
        )
    elif name == "carbon":
        from scipy.spatial import cKDTree

        # Shrinkage checks. Thin cracks emit, broad faces carry cinders.
        u = (x + 4 * d + 1.7 * grain + 0.45 * g + 0.14 * f) % size
        v = (y + 4 * p + 2 * d + grain + 0.54 * g + 0.19 * f) % size
        ds, _ = cKDTree(
            rng.random((218, 2)) * [size * 0.45, size], boxsize=[size * 0.45, size]
        ).query(np.stack([u * 0.45, v], 2), k=2)
        fissure = ds[:, :, 1] - ds[:, :, 0]
        line = np.exp(-fissure * 0.45)
        red = (line * 0.94 + 0.44 * np.exp(-fissure * 0.09)) * ramp(
            0.61 + q * 0.38 + p * 0.38 + d * 0.21 + grain * 0.2
        )
        red += ramp((d * 0.55 + p * 0.33 + 0.37 * g - 1.15) * 3) * 0.65
        red *= 1 + f * 0.13
        ash = ramp(
            (grain * 0.43 + d * 0.52 + q * 0.4 + 0.26 * g + 0.18 * f - 0.34) * 1.8
        )
        marks = (
            7 * grain + 9 * f + 6 * g + 7 * d + 88 * ash - line * 27 + 11 * field(36, 4)
        )
        pack(
            name,
            [42, 36, 34],
            0.32 * grain + 0.19 * g + 0.15 * f - 1.8 * line + 0.36 * field(42, 3),
            color(marks),
        )
        glow = np.stack(
            (ramp(red * 1.6), ramp(red * 0.92) ** 1.4, ramp(red * 0.62) ** 2), 2
        )
        Image.fromarray((255 * glow).astype("uint8")).save(
            ROOT / "maps" / "carbon_glow.jpg", quality=96, subsampling=0
        )
    else:
        a = np.sin(2 * np.pi * x * 161 / size + grain * 0.12)
        b = np.cos(2 * np.pi * y * 169 / size + grain * 0.13)
        pack(
            name,
            [213, 197, 169],
            0.23 * a * b + 0.07 * g + 0.12 * f,
            color(18 * a * b + 5 * q + 5 * d + 12 * f),
        )


def clouds(size, kind):
    rng = np.random.default_rng(411)
    y, x = (np.indices((size, size), dtype="f") + 0.5) / size - 0.5
    noise = np.zeros_like(x)
    for i in range(7):
        n = 6 * 2**i
        noise += np.asarray(
            Image.fromarray(rng.standard_normal((n, n), dtype="f")).resize(
                (size, size), Image.Resampling.BICUBIC
            )
        ) * (0.52**i)
    a = (
        np.abs(x + 0.33 * y + 0.024 * noise)
        if kind == "band"
        else np.hypot(x, y) + 0.021 * noise
    )
    width = 0.044 if kind == "band" else 0.088
    q = np.clip((a - width + 0.043) / 0.086, 0, 1)
    return Image.fromarray(
        np.uint8((q * q * (3 - 2 * q)) * (220 if kind == "band" else 245))
    )


if __name__ == "__main__":
    (ROOT / "maps").mkdir(exist_ok=True)
    for i, (name, size) in enumerate(
        dict(
            lime=1024, flag=1024, stucco=1024, earth=768, tuff=1024, wood=1024, wool=512
        ).items()
    ):
        material(name, size, 2460 + i)
    clouds(1024, "gap").save(ROOT / "maps/old_gap.png")
