"""Periodic inclusions, cuts and strikes. All dimensions below are millimetres."""

import numpy as np
from numpy import abs, cos, exp, sin
from .fields import TAU, sat, smooth, pulse


def strokes(t, density, span, thick, angle=None, spread=0.1, tile_mm=None):
    """Short anti-aliased strokes, toroidally wrapped even at tile corners."""
    mm = tile_mm or 1000 * t.spec.period
    n = t.size
    count = max(1, int((mm * 0.001) ** 2 * density))
    a, b = span
    u = t.rng.uniform
    out = np.zeros((n, n), dtype="f")
    # Bound temporary storage even on a four-kilopixel tile.
    steps = max(3, int(1.5 * b * n / mm) + 1)
    ticks = np.linspace(-0.5, 0.5, steps, dtype="f")[None, :]
    for i in range(0, count, 4096):
        m = min(4096, count - i)

        def draw(lo, hi):
            return u(lo, hi, (m, 1)).astype("f")

        d = draw(a, b) * n / mm
        phi = draw(0, np.pi) if angle is None else angle + draw(-spread, spread)
        c, s = cos(phi), sin(phi)
        x = draw(0, n) + ticks * d * c
        y = draw(0, n) + ticks * d * s
        width = thick * n / mm
        strength = (1 - 0.83 * abs(ticks) ** 1.4) * draw(0.63, 1) * min(1, width * 1.4)
        for off in np.arange(-int(0.5 * width), int(0.5 * width) + 1):
            px = x - s * off
            py = y + c * off
            j, k = np.floor(px).astype("i"), np.floor(py).astype("i")
            for dx, dy in [(0, 0), (1, 0), (0, 1), (1, 1)]:
                weight = (1 - abs(px - j - dx)) * (1 - abs(py - k - dy))
                np.maximum.at(
                    out, ((k + dy) % n, (j + dx) % n), strength * np.sqrt(weight)
                )
    return np.roll(out, t.shift, (1, 0)) if any(t.shift) else out


def scatter(t, lo, hi):
    """Sample independent shard centres, then rasterize short straight
    cuts on a periodic domain. Keep the most opaque shard at overlaps."""
    n = t.size
    scale = n / (t.spec.period * 1000)
    count = max(1, int((t.spec.period * 1000 / (hi * 1.81)) ** 2))
    # One float radius and tone per inclusion. Work in small blocks so
    # the largest close-up does not allocate a dense neighbourhood image.
    u, v, rad, aspect, heading, tint, keep = t.rng.random((7, count), dtype="f")
    u *= n
    v *= n
    rad = (lo + (hi - lo) * rad) * (0.5 * scale)
    heading *= TAU
    step = int(np.ceil(hi * 0.72 * scale + 0.6))
    x0, y0 = np.mgrid[-step : step + 1, -step : step + 1].reshape((2, -1))
    x0 = x0.astype("i")
    y0 = y0.astype("i")
    pixels = np.zeros(n * n, dtype="i8")
    # Sort by coverage, then by sample number to make overlap deterministic.
    block = max(16, 300000 // len(x0))
    for start in range(0, count, block):
        ids = np.arange(start, min(count, start + block))[:, None]
        x = x0 + np.floor(u[ids]).astype("i")
        y = y0 + np.floor(v[ids]).astype("i")
        vx = x.astype("f") + 0.5 - u[ids]
        vy = y.astype("f") + 0.5 - v[ids]
        co = cos(heading[ids])
        si = sin(heading[ids])
        dx = vx * co + vy * si
        dy = (vy * co - vx * si) * (0.98 + 0.67 * aspect[ids])
        r = rad[ids]
        dist = np.maximum.reduce(
            [
                abs(dx + 0.23 * dy),
                abs(dy),
                0.77 * (dx - dy) + 0.29 * tint[ids] * r,
                -0.66 * (dx + dy) + 0.31 * keep[ids] * r,
            ]
        )
        w = smooth(-0.48, 0.48, r - dist)
        good = w > 0
        flat = (y[good] % n) * n + (x[good] % n)
        packed = (np.rint(65535 * w[good]).astype("i8") << 32) + np.broadcast_to(
            ids, w.shape
        )[good]
        np.maximum.at(pixels, flat, packed)
    pixels = np.roll(pixels.reshape(n, n), t.shift, (1, 0))
    which = pixels & 0xFFFFFFFF
    return (pixels >> 32).astype("f") / 65535, tint[which], aspect[which], keep[which]


def chips(t, lo, hi):
    """Angular fragments cut by two planes and four unequal sides."""
    if t.spec.family == "marble":
        return scatter(t, lo, hi)
    n = max(1, int(1000 * t.spec.period / (hi * 1.77)))
    u, v = t.x * n, t.y * n
    x, y = u % 1 - 0.5, v % 1 - 0.5
    i, j = np.floor(u).astype("i") % n, np.floor(v).astype("i") % n
    grid = t.rng.random((6, n, n), dtype="f")
    a, b, c, d, e, f = grid[:, j, i]
    size = (lo + (hi - lo) * a) * n / (2000 * t.spec.period)
    x = (x + 0.18 * (b - 0.5)) / size
    y = (y + 0.18 * (c - 0.5)) / size
    heading = TAU * d
    dx = cos(heading) * x + sin(heading) * y
    dy = (-sin(heading) * x + cos(heading) * y) * (0.98 + 0.65 * b)
    dist = np.maximum.reduce(
        [
            abs(dx + 0.31 * dy),
            abs(dy),
            0.72 * (dx - dy) + 0.38 * e,
            -0.57 * (dx + dy) + 0.29 * f,
        ]
    )
    width = np.minimum(0.56, 0.08 + 0.49 * n / (t.size * size))
    return smooth(1 + width, 1 - width, dist), e, sat(0.63 + 0.29 * dy + 0.13 * dx), f


def track(t):
    """A compacted path with displaced aggregate on its shoulders."""
    grit = t.noise(1021)
    tread = smooth(
        -0.31,
        0.48,
        0.79 * sin(TAU * (2 * t.x + 0.075 * t.low)) + 0.27 * t.mid + 0.11 * t.fine,
    )
    crumb = sat(1 - 0.84 * tread)
    t.mix(0.36 * tread, "ac9070")
    t.tone(
        0.041 * t.low
        + 0.042 * t.mid
        + 0.018 * t.fine
        + (0.029 * t.grit + 0.039 * grit) * (0.52 + 0.48 * crumb)
    )
    t.h += (
        0.073 * t.low
        + 0.035 * t.mid
        - 0.123 * tread
        + crumb * (0.05 * t.fine + 0.04 * t.grit + 0.023 * grit)
    )
    cluster = sat(0.31 + 0.47 * t.mid + 0.33 * t.fine + 0.26 * t.grit - 0.21 * t.low)
    for lo, hi, p in [(3, 9, 0.98), (9, 19, 0.76), (21, 46, 0.50)]:
        stone, c, slope, keep = chips(t, lo, hi)
        cover = stone * smooth(keep - 0.08, keep + 0.08, p * cluster * crumb)
        t.mix(0.87 * cover, "827566")
        t.tone(cover * (0.35 * (c - 0.51) + 0.117 * (slope - 0.51)))
        t.h += cover * (0.045 + 0.0068 * hi * slope)
        t.r -= cover * 0.124
    t.r += 0.038 * t.fine - 0.105 * tread


def basalt(t):
    # Shallow dark shoulders. Suppress the bright rim by reducing normal
    # deflection and specular return in the shoulder, not by adding a rim.
    grain = t.noise(932)
    field = t.fine + 0.32 * t.grit - 0.19 * t.mid
    bubble = smooth(0.67, 1.31, field)
    pit = smooth(1.02, 1.72, t.grit + 0.26 * t.mid + 0.21 * grain)
    t.tone(0.026 * t.mid + 0.023 * t.fine + 0.015 * t.grit + 0.027 * grain)
    t.mix(0.9 * sat(0.98 * bubble + 0.88 * pit), "131418")
    t.h += (
        0.05 * t.low
        + 0.018 * t.mid
        + 0.008 * t.grit
        + 0.007 * grain
        - 0.072 * bubble
        - 0.047 * pit
    )
    t.r += 0.16 * sat(bubble + pit) + 0.028 * t.grit


def marble(t):
    x, y = t.x, t.y
    t.tone(0.023 * t.low + 0.016 * t.mid + 0.011 * t.fine + 0.009 * t.grit)
    t.h += 0.007 * t.fine + 0.009 * t.grit
    t.r += 0.022 * t.mid + 0.017 * t.fine
    if t.k == "marble_green":
        # Fractured dark fragments, pale cement and a finer generation
        # of angular chips within the gaps.
        _, joint, tint = t.cell(24, 36, warp=0.048)
        _, crack, speck = t.cell(62, 79, warp=0.073)
        cement = smooth(
            0.124, -0.015, joint + 0.043 * t.fine + 0.034 * t.grit - 0.051 * t.mid
        )
        fleck = smooth(0.09, 0.002, crack + 0.025 * t.grit) * sat(
            0.45 + t.mid + 0.23 * t.fine
        )
        cement *= sat(0.62 + 0.37 * t.low + 0.35 * t.fine + 0.19 * t.mid + 0.48 * speck)
        fleck *= sat(0.39 + 0.58 * t.low - 0.25 * t.mid)
        t.mix(0.5 * sat(0.56 + t.low + 0.48 * t.fine), "4d684b")
        t.mix(0.43 * sat(0.36 + t.fine + 0.23 * t.grit + 0.3 * t.mid), "122424")
        t.mix(0.78 * smooth(0.17, 0.93, tint), "101f1c")
        t.mix(0.77 * smooth(0.48, 0.93, speck) * cement, "73856b")
        t.mix(sat(0.32 - tint + 0.25 * t.low), "739071")
        t.mix(sat(0.78 * cement * (0.53 + 0.59 * speck) + 0.75 * fleck), "cbceac")
        chip, shade, _, keep = chips(t, 3, 21)
        t.mix(
            sat(
                chip
                * (0.49 + 0.39 * shade)
                * smooth(0.47, 0.16, keep + 0.24 * t.mid + 0.37 * t.low)
            ),
            "d4d9b7",
        )
        t.tone(0.053 * (tint - 0.5) + 0.015 * t.grit + 0.016 * t.fine)
        t.h -= 0.042 * (cement + fleck)
        t.r += 0.053 * cement
    elif t.k == "marble_purple":
        t.mix(0.47 * sat(0.73 + t.dirt), "612433")
        for lo, hi, p in [(1.0, 2.45, 0.69), (2.5, 6.0, 0.41)]:
            chip, tone, plane, keep = chips(t, lo, hi)
            m = chip * smooth(keep - 0.09, keep + 0.09, p + 0.14 * t.mid + 0.1 * t.fine)
            t.mix(m * (0.64 + 0.35 * tone), "f5e6d6")
            t.h += 0.027 * m * plane
            t.r -= 0.027 * m
        t.tone(0.017 * t.grit)
    else:
        # Several bundles with related but unequal paths; each can die
        # out and rejoin the parent seam on a cloudy calcite ground.
        axis = (
            2 * x
            + 3 * y
            + 0.27 * t.low
            + 0.062 * t.mid
            + 0.015 * t.fine
            + 0.0036 * t.grit
        )
        t.mix(0.16 * sat(0.49 + t.dirt), "bc9c80")
        for k, (off, w, amount) in enumerate(
            [
                (0, 0.072, 0.89),
                (0.042, 0.024, 0.72),
                (-0.034, 0.010, 0.78),
                (0.31, 0.043, 0.72),
                (0.67, 0.020, 0.65),
            ]
        ):
            bias = off + (0.008 + 0.006 * k) * t.noise(11) + 0.002 * t.fine
            line = abs(sin(np.pi * (axis + bias))) / np.pi
            gate = sat(0.82 + 0.37 * t.noise(9) + 0.14 * t.mid)
            vein = gate * (0.43 * exp(-1.05 * line / w) + 0.57 * exp(-3.1 * line / w))
            t.mix(amount * vein)
            t.h -= 0.037 * vein
            t.r += 0.052 * vein


def metal(t):
    oxidised = t.k in ("verdigris", "rust")
    scale = 1000 * t.spec.period
    # Rounded contact patches overlap at their shoulders. diameter 10–20 mm.
    d, _, c = t.cell(round(scale / 14.0), warp=0.05)
    hollow = sat(1 - (d * 14 / (5 + 5 * c)) ** 2) ** 1.7
    scars = strokes(t, 3650, (2.0, 18.0), 0.39)
    grit = t.noise(826)
    valley = sat(hollow * (0.74 + 0.27 * t.mid + 0.18 * t.fine))
    tarnish = smooth(0.12, 1.13, t.dirt + 0.28 * t.fine + 0.24 * t.grit + 0.65 * valley)
    t.tone(0.029 * t.low + 0.024 * t.mid + 0.009 * t.grit)
    t.mix((0.11 + 0.22 * t.a) * valley, "302119")
    t.h += (0.031 * t.mid + 0.021 * t.low - 0.295 * hollow + 0.011 * grit) * (
        0.42 if oxidised else 1
    )
    t.r += 0.065 * hollow + 0.032 * t.mid + 0.019 * t.fine
    if not oxidised:
        change = 0.47 if t.k == "gold" else 0.86
        t.mix(t.a * change * tarnish)
        t.m *= 1 - 0.32 * tarnish * t.a * change
        t.r += 0.14 * tarnish * t.a
        if t.k == "iron":
            pits = smooth(0.82, 1.52, t.grit + 0.31 * t.mid)
            t.h -= 0.072 * pits
            t.tone(-0.062 * pits)
    else:
        green = t.k == "verdigris"
        # Initial attack descends into dents before spreading over high metal.
        front = (
            0.52 * t.mid
            + 0.29 * t.low
            + 0.22 * t.fine
            + 0.136 * t.grit
            + 0.072 * grit
            + 0.56 * valley
            + 1.07 * t.a
            - 0.86
        )
        dark = smooth(-0.12, 0.045, front)
        powder = smooth(0.06, 0.326, front + 0.12 * t.grit)
        earth = dark * smooth(
            0.21, 0.99, -0.61 * t.low + 0.61 * t.fine + 0.39 * t.mid + 0.19 * grit
        )
        t.mix(0.96 * dark, "372b20" if green else "391e18")
        t.mix(0.95 * powder, "478c7f" if green else "ab4b20")
        t.mix(
            powder * sat(0.38 * t.fine + 0.47 * t.grit + 0.22 * grit + 0.14),
            "a4d4b2" if green else "ec9951",
        )
        t.mix(0.85 * earth, "73573c")
        t.h += (
            0.035 * dark
            + powder * (0.153 + 0.071 * t.grit + 0.052 * grit)
            + 0.059 * earth
        )
        t.m *= 1 - 0.99 * dark
        t.r += (0.82 - t.r) * dark
        t.tone(0.031 * grit * dark)
    scratch = scars * sat(0.39 + t.s.scratches)
    t.h -= 0.127 * scratch
    t.r += 0.19 * scratch
    t.tone(0.21 * scratch)
