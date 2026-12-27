"""All colour, relief, roughness and metallic signals are synthesized here."""

import numpy as np
from numpy import abs, cos, exp, sin, sqrt

from . import inlays
from .fields import TAU, pulse, sat, smooth


def stone(t):
    k, a, x, y = t.k, t.a, t.x, t.y
    if k == "basalt":
        return inlays.basalt(t)
    grain = t.noise(907)
    bedding = t.noise(6, 83)
    p = t.low * 0.63 + t.mid * 0.43 + t.fine * 0.24 + t.grit * 0.15
    rough = k == "limestone_rock"
    polished = k == "limestone_floor"
    pores = smooth(
        1.35 - 0.42 * a, 2.25 - 0.3 * a, t.grit + 0.27 * t.mid + 0.19 * grain
    )
    crust = smooth(0.39, 1.2, p + 0.25 * bedding)
    drag = t.noise(128, 13)
    chisel = pulse(
        sin(TAU * (x * 61 + y * 9 + 0.12 * drag + 0.031 * t.grit)), 27
    ) * smooth(0.2, 0.94, t.mid)
    vein = abs(
        sin(
            TAU
            * (
                x
                + 2 * y
                + 0.14 * t.low
                + 0.057 * t.mid
                + 0.011 * t.fine
                + 0.007 * t.grit
            )
        )
    )
    fault = exp(-vein * 46) * sat(0.4 + 0.71 * t.low)
    if k == "sandstone":
        z = 12 * y + 2 * x + 0.66 * t.low + 0.089 * t.mid + 0.03 * t.fine
        layers = (
            0.58 * sin(TAU * z)
            + 0.22 * sin(TAU * (2 * z + 0.3))
            + 0.065 * sin(TAU * (7 * z + 0.26))
        )
        t.tone(0.079 * layers + 0.035 * bedding)
        t.mix(0.53 * pulse(0.77 + layers, 33))
        t.h += 0.096 * layers + 0.045 * bedding
    if rough:
        block = abs(t.mid + 0.34 * t.fine + 0.12 * t.grit)
        t.h += 0.16 * p - 0.117 * block
        t.tone(0.052 * p - 0.054 * block)
    t.tone((0.038 if polished else 0.058) * p + 0.024 * t.grit + 0.019 * grain)
    t.mix((0.21 + 0.29 * a) * crust + 0.07 * sat(bedding))
    t.tone(-(0.19 + 0.065 * a) * pores - 0.083 * fault)
    t.h += (
        0.053 * t.mid
        + 0.043 * t.fine
        + 0.026 * t.grit
        + 0.014 * grain
        - 0.21 * pores
        - 0.072 * fault
    ) * (0.44 if polished else 1.0)
    if k == "limestone":
        t.h += (0.049 * drag - 0.1 * chisel) * (1 - 0.45 * a)
        t.tone(-0.057 * chisel + 0.014 * drag)
    t.r += 0.073 * t.grit + 0.045 * crust + 0.094 * pores


def earth(t):
    x, y, k, a = t.x, t.y, t.k, t.a
    if k == "road_earth":
        return inlays.track(t)
    grit = t.noise(931)
    fleck = smooth(1.0, 1.77, t.grit + 0.28 * t.mid + 0.16 * grit)
    pits = smooth(1.11, 1.78, -t.grit - 0.38 * t.fine + 0.11 * grit)
    if k in ("plaster", "painted_wall"):
        # Sweeping trowel passes stop in interrupted arcs. A chipped rim
        # exposes aggregate below the lime, with a ridge along the break.
        lime = k == "plaster"
        z = sin(TAU * x) * 0.46 + cos(TAU * y) * 0.21 + 0.08 * t.low
        drag = sin(TAU * (18 * y + 4 * x + z * 7 + 0.13 * t.mid + 0.034 * t.fine))
        sweep = smooth(-0.24, 0.82, t.mid - 0.26 * t.fine) * pulse(drag + 0.82, 42)
        damage = (
            t.low * 0.49 + t.mid * 0.46 + t.fine * 0.259 + t.grit * 0.14 + 0.058 * grit
        )
        depth = damage - (1.54 - a * 1.22 + (0.0 if lime else 0.25))
        loss = smooth(-0.026, 0.047, depth)
        lip = pulse(depth + 0.035, 260)
        t.tone(
            0.028 * t.low
            + 0.018 * t.mid
            + 0.025 * t.fine
            + 0.023 * t.grit
            + 0.013 * grit
        )
        t.mix(
            smooth(0.51, 1.14, damage) * (0.17 + 0.28 * a),
            "b1966d" if lime else "53675c",
        )
        if lime:
            husks = inlays.strokes(t, 12300, (9, 36), 1.4)
            t.mix(0.95 * loss, "98866a")
            t.mix(loss * sat(0.23 + 0.48 * t.mid), "bba888")
            t.mix(loss * husks, "e1ca93")
            t.h += loss * husks * 0.119
        else:
            t.mix(loss * 0.94)
        t.tone(
            loss * (0.071 * t.fine + 0.066 * t.grit + 0.052 * grit - 0.14 * pits)
            - 0.049 * lip
        )
        t.tone(0.017 * sweep * (1.0 - loss))
        t.h += (
            0.063 * t.low
            + 0.042 * t.mid
            + 0.021 * t.fine
            + 0.013 * t.grit
            + 0.013 * grit
        )
        t.h += (0.012 * drag + 0.024 * sweep if lime else 0.025 * t.noise(628, 258)) * (
            1 - loss
        )
        t.h += (
            loss * (-0.296 + 0.068 * t.grit + 0.046 * grit - 0.102 * pits) + lip * 0.065
        )
        t.r += 0.041 * t.grit + 0.178 * loss
        return
    if k == "sand":
        wave = 7 * y - 2 * x + 0.25 * t.low + 0.041 * t.mid
        ripples = sin(TAU * wave) + 0.26 * cos(2 * TAU * wave + 0.7)
        t.tone(0.043 * ripples + 0.058 * grit + 0.04 * t.grit + 0.023 * t.mid)
        t.mix(fleck * 0.46)
        t.h += 0.131 * ripples + 0.056 * grit + 0.024 * t.fine
        return
    if k in ("clay", "terracotta"):
        throw = k == "terracotta"
        rhythm = 72 * y + 0.16 * sin(TAU * (x + 4 * y)) + 0.19 * t.noise(3, 27)
        line = sin(TAU * rhythm)
        drag = t.noise(6, 213)
        t.tone(
            0.051 * t.low
            + 0.028 * t.mid
            + 0.023 * t.fine
            + 0.022 * t.grit
            + 0.014 * grit
        )
        t.mix(0.48 * smooth(0.46, 1.48, t.dirt - 0.41 * t.low) + 0.47 * pits)
        t.tone(0.085 * fleck + 0.017 * drag + 0.008 * line)
        t.h += 0.041 * line + 0.054 * drag if throw else 0.089 * t.mid + 0.059 * t.low
        t.h += 0.018 * t.grit + 0.028 * t.fine - 0.156 * pits + 0.013 * grit
        t.r += 0.075 * t.low + 0.046 * t.grit + 0.04 * drag
        return
    breaks = abs(
        sin(
            TAU
            * (
                x
                - 2 * y
                + 0.39 * t.low
                + 0.13 * t.mid
                + 0.039 * t.fine
                + 0.008 * t.grit
            )
        )
    )
    split = exp(-breaks * 24) * sat(t.mid + 0.18)
    t.tone(
        0.073 * t.low + 0.044 * t.mid + 0.027 * t.fine + 0.042 * t.grit + 0.037 * grit
    )
    t.mix(0.39 * smooth(-0.05, 1.1, t.dirt) + 0.39 * pits)
    if k == "brick":
        t.mix(0.31 * smooth(0.23, 1.13, t.low - 0.44 * t.fine), "dc8a47")
        drag = t.noise(12, 343)
        t.h += 0.037 * drag
        t.tone(0.024 * drag + 0.068 * fleck)
    if k == "adobe":
        straw = smooth(1.15, 1.54, t.noise(16, 532))
        t.mix(0.79 * straw, "dec289")
        t.h += straw * 0.074
    t.h += 0.109 * t.mid + 0.047 * t.fine + 0.051 * t.grit + 0.026 * grit - 0.146 * pits
    t.tone(-0.23 * split * (0.36 + a))
    t.h -= 0.17 * split
    t.r += 0.064 * t.grit


def wood(t):
    k, x, y, a = t.k, t.x, t.y, t.a
    plank = k == "old_planks"
    olive = k == "olive"
    char = k == "charred_wood"
    cedar = k == "cedar"
    # Grain runs along U. Slow drift bends the growth rings around knots.
    w = t.noise(5, 25)
    rays = t.noise(12, 134)
    long = t.noise(14, 536)
    detail = t.noise(53, 859)
    course = 12 * y + 0.009 * t.mid + 0.003 * t.grit
    index = np.floor(course).astype("i") % 12
    board = t.rng.uniform(-1, 1, 12).astype("f")[index] if plank else 0.0
    boundary = abs((course + 0.5) % 1 - 0.5)
    offset = 0.28 * w + 0.22 * t.low + 0.048 * rays + 0.014 * long + 0.019 * t.fine
    if olive:
        offset += 0.99 * t.low + 0.13 * t.mid
    elif cedar:
        offset *= 0.61
    offset += 0.52 * sin(TAU * (x + 3 * y + 0.11 * w)) + board * 2
    knots = np.zeros_like(t.h)
    for _ in range(5 if plank else 3):
        u, v = t.rng.random(2).tolist()
        dx = sin(np.pi * (x - u))
        dy = sin(np.pi * (y - v + 0.006 * w))
        radius = sqrt(14 * dx * dx + 61 * dy * dy)
        offset += 0.81 * sin(TAU * (y - v)) * exp(-radius * radius * 0.57) * 13
        knots += exp(-radius * radius * 5.6) * (
            0.72 + 0.24 * sin(38 * radius + 0.15 * t.fine)
        )
    width = 5.4 if cedar else 6.7 if plank else 8.8 if olive else 4.7
    count = round(1000 * t.spec.period / width)
    # Asymmetric latewood boundaries leave broad pale spring growth.
    phase = count * y + offset * 0.82 + 0.24 * t.noise(2, 37) + 0.019 * long
    p = phase % 1
    late = smooth(0.45, 0.98, p) * smooth(1, 0.939, p)
    ring = smooth(0.65, 0.91, p) * smooth(1, 0.925, p)
    pores = smooth(0.74, 1.5, -long + 0.19 * detail + 0.29 * rays)
    strength = 0.37 if k == "sycamore_fig" else 0.83 if olive else 0.55
    t.tone(
        0.044 * t.low
        + 0.03 * w
        + 0.027 * rays
        + 0.023 * long
        + 0.014 * detail
        + 0.008 * t.grit
    )
    t.tone(0.061 - 0.097 * late + 0.096 * board)
    t.mix(sat(strength * ring + 0.22 * pores + knots))
    t.h += (
        0.024 * w
        + 0.027 * rays
        + 0.023 * long
        - 0.064 * ring
        - 0.062 * pores
        - 0.08 * knots
    )
    if k == "oak":
        vessel = inlays.strokes(t, 39000, (2, 8), 0.58, 0, 0.056) * (
            0.36 + 0.64 * smooth(0.71, 0.19, p)
        )
        ray = inlays.strokes(t, 1640, (3, 22), 1.63, 1.36, 0.29) * smooth(
            -0.24, 0.6, t.fine + 0.51 * t.mid
        )
        t.mix(sat(0.58 * vessel), "46240d")
        t.mix(ray, "d7b682")
        t.h -= 0.068 * vessel
        t.r += 0.116 * vessel - 0.065 * ray
    cracks = smooth(1.09, 1.75, t.noise(9, 172) + 0.23 * t.mid) * smooth(-0.14, 0.64, w)
    t.tone(-0.16 * cracks * (0.28 + a))
    t.h -= cracks * (0.052 + 0.131 * a)
    if plank:
        join = smooth(0.039, 0.003, boundary)
        t.tone(-0.24 * join + 0.055 * pulse(boundary - 0.044, 4100))
        t.h -= 0.39 * join + 0.065 * exp(-13 * boundary)
    if char:
        c = abs(sin(TAU * (y * 13 + 0.39 * w + 0.12 * t.mid + 0.048 * t.fine)))
        crack = smooth(0.27, 0.026, c) + 0.8 * cracks
        t.mix(0.72 * sat(crack), "0d0e10")
        t.h -= 0.21 * crack
        t.tone(0.074 * smooth(0.35, 1.17, t.dirt))
    t.mix(0.59 * a * sat(0.92 + 0.36 * t.dirt), "766d5b" if not char else "443e37")
    t.r += 0.065 * w + 0.058 * long + 0.097 * ring + 0.093 * pores


FAMILIES = dict(wood=wood, stone=stone, earth=earth, marble=inlays.marble)


def cloth(t):
    k, x, y = t.k, t.x, t.y
    nx, ny = {
        "wool_coarse": (120, 104),
        "wool_fine": (164, 148),
        "wool_worn": (166, 128),
        "linen": (156, 188),
        "linen_white": (178, 196),
        "silk": (244, 228),
        "goat_tent": (122, 88),
        "cotton": (194, 208),
    }[k]
    wool = k.startswith("wool") or k == "goat_tent"
    warp = 0.096 * t.low + 0.054 * t.mid + 0.026 * t.fine
    # Identical ends for each even pair of warp and weft threads.
    u = x * nx + warp + 0.021 * t.noise(5, 39)
    v = y * ny + 0.092 * t.noise(7) + 0.041 * t.fine
    ix = np.floor(u).astype("i")
    iy = np.floor(v).astype("i")
    across = sat(cos(np.pi * (u - ix.astype("f") - 0.5)))
    along = sat(cos(np.pi * (v - iy.astype("f") - 0.5)))
    # Keep each thread continuous through the next crossing. The highest of
    # two round, undulating yarns is the exposed fibre. Slubs belong to the
    # thread instead of changing randomly at each intersection.
    lift = sin(np.pi * u) * sin(np.pi * v)
    if k == "silk":
        lift = sin(TAU * (u + v) * 0.25 + 0.7)
    a = t.rng.uniform(-1, 1, nx).astype("f")[ix % nx]
    b = t.rng.uniform(-1, 1, ny).astype("f")[iy % ny]
    radius = 0.052 if wool else 0.022
    upper = 0.14 + (0.58 + radius * a) * across**0.62 + 0.22 * lift
    lower = 0.14 + (0.58 + radius * b) * along**0.62 - 0.22 * lift
    weight = smooth(-0.075, 0.075, upper - lower)
    tube = np.maximum(upper, lower)
    twist = weight * sin(TAU * (2 * u + 0.5 * v + a * 0.31)) + (1 - weight) * sin(
        TAU * (2 * v - 0.5 * u + b * 0.22)
    )
    irregular = a * weight + b * (1 - weight)
    yarn = (0.34 if wool else 0.13) * irregular
    t.mix(sat(0.26 + yarn + 0.061 * t.mid + 0.103 * weight))
    t.tone(
        0.029 * t.low
        + 0.021 * t.fine
        + 0.022 * t.grit
        + 0.022 * twist
        + 0.04 * irregular
    )
    t.tone(
        (tube - 0.81) * (0.43 if wool else 0.35)
        - 0.142 * (1.0 - across) * (1.0 - along)
    )
    t.h += 0.58 * (tube - 0.75) + 0.016 * twist + 0.031 * t.fine + 0.019 * irregular
    t.r += 0.08 * irregular - 0.074 * (tube - 0.73)
    if k == "goat_tent":
        band = smooth(0.6, 0.64, sin(TAU * (y * 4 + 0.005 * t.mid)))
        t.mix(0.28 * band, "9d7345")
    if k == "wool_worn":
        thin = smooth(0.12, 1.0, t.dirt + 0.16 * t.low)
        t.mix(0.58 * thin, "ac966e")
        t.h -= thin * 0.24
    if wool:
        nap = smooth(0.77, 1.51, t.grit + 0.45 * t.fine)
        t.tone(nap * 0.084)
        t.h += 0.07 * nap


def hide(t):
    x, y, k = t.x, t.y, t.k
    if k == "papyrus":
        # Two compressed beds of strips. The upper layer masks lower
        # fibres unevenly, particularly away from the overlaps.
        upper = sat(0.58 + 0.29 * t.low + 0.16 * t.mid + 0.11 * t.fine)
        for i, (axis, n, nu, nv) in enumerate([(x, 24, 775, 11), (y, 27, 12, 697)]):
            join = axis * n + 0.037 * t.mid + 0.013 * t.fine + 0.13 * t.low
            gap = (join + 0.5) % 1 - 0.5
            side = t.rng.uniform(-0.09, 0.095, n).astype("f")[
                np.floor(join).astype("i") % n
            ]
            line = t.noise(nu, nv)
            lip = pulse(gap, 330) - 0.61 * pulse(gap + 0.074, 700)
            mask = upper if i else 0.99 - upper * 0.71
            t.tone(mask * (side + 0.058 * line - 0.137 * lip))
            t.h += mask * (0.069 * line - 0.118 * lip)
            t.r += 0.049 * line * mask
        t.mix(0.37 * smooth(0.19, 1.03, t.dirt))
    elif k == "parchment":
        follicles = inlays.strokes(t, 58000, (0.19, 0.70), 0.55, 0.36, 0.32) * smooth(
            -0.39, 0.22, t.mid + 0.39 * t.low
        )
        scrape = t.noise(71, 6)
        s = x + 2 * y + 0.117 * t.low + 0.031 * t.mid + 0.007 * t.fine
        tree = abs(sin(TAU * s))
        fork = abs(sin(TAU * (s + 0.25 * t.low + 0.02 * t.mid)))
        cap = (exp(-41 * tree) + 0.41 * exp(-94 * fork) * exp(-6 * tree)) * smooth(
            0.75, -0.37, t.low + t.mid * 0.31
        )
        t.tone(0.026 * t.low + 0.019 * t.mid + 0.014 * t.fine + 0.023 * scrape)
        t.mix(0.41 * smooth(-0.14, 1.18, t.dirt))
        t.mix(sat(0.39 * cap), "936856")
        t.mix(0.83 * follicles, "674127")
        t.h += (
            0.025 * scrape
            + 0.03 * t.fine
            + 0.061 * t.low
            - 0.16 * follicles
            + 0.02 * cap
        )
    else:
        # Two scales of broken grain. Keep a few continuous creases
        # but avoid a tessellated, reptile-like coat of equal scales.
        d, line, _ = t.cell(248, 183, warp=0.18)
        _, tiny, _ = t.cell(417, 305, warp=0.23)
        partial = smooth(-0.37, 0.73, t.fine + 0.32 * t.mid + 0.31 * t.grit)
        ridge = 1.0 - (1.0 - smooth(0.004, 0.21, line + 0.071 * t.grit)) * (
            0.18 + 0.79 * partial
        )
        pore = 1.0 - smooth(0.008, 0.236, tiny + 0.06 * t.grit)
        crease = pulse(
            sin(TAU * (4 * x + y + 0.28 * t.low + 0.041 * t.mid + 0.008 * t.fine)), 61
        )
        crease *= smooth(-0.4, 0.62, t.mid + 0.3 * t.low)
        t.tone(
            0.041 * t.low
            + 0.027 * t.mid
            + 0.025 * t.fine
            + 0.022 * t.grit
            - 0.057 * crease
        )
        t.mix(0.3 * smooth(0.026, 0.89, t.dirt))
        t.tone((0.093 if k == "sandal_leather" else 0.055) * (ridge - 0.66))
        t.h += (
            0.036 * t.low
            + 0.034 * t.mid
            + 0.152 * (ridge - 0.71)
            - 0.149 * crease
            + 0.047 * t.grit
            - 0.04 * d
            - 0.063 * pore
        )
        pores = inlays.strokes(t, 73000, (0.29, 0.97), 0.61, 0.68, 0.46) * sat(
            0.72 + 0.25 * t.fine
        )
        strain = abs(
            sin(TAU * (7 * x + 2 * y + 0.14 * t.low + 0.026 * t.mid + 0.008 * t.fine))
        )
        crease = smooth(0.17, 0.02, strain) * sat(0.58 + 0.46 * t.mid - 0.19 * t.low)
        t.tone(-0.086 * crease - 0.17 * pores)
        t.h -= 0.129 * crease + 0.16 * pores
        t.r += 0.12 * (1.0 - ridge) + 0.084 * t.mid + 0.055 * pore


def metal(t):
    k, a = t.k, t.a
    if k not in ("car_paint", "lead"):
        return inlays.metal(t)
    draw = t.noise(12, 806)
    grain = t.noise(968)
    ageing = t.dirt + 0.16 * t.fine + 0.128 * t.grit + 0.1 * grain
    t.tone(0.022 * t.fine + 0.013 * t.grit + 0.032 * t.low + 0.018 * draw)
    t.r += 0.058 * draw + 0.046 * t.mid + 0.021 * t.grit
    t.h += 0.036 * t.low + 0.032 * t.mid + 0.016 * t.grit + 0.025 * draw
    if k == "car_paint":
        flake = smooth(1.19, 1.92, grain + 0.1 * t.fine)
        t.mix(0.46 * flake)
        t.h += 0.038 * t.fine
        t.r += 0.13 * flake
        t.mix(0.42 * a * sat(0.48 + 0.4 * t.low), "ca6446")
        return
    mark = smooth(0.22, 1.12, ageing) * a
    t.mix(mark * 0.94)
    t.m *= 1 - 0.329 * mark
    t.r += 0.19 * mark
    t.h += 0.064 * mark + 0.015 * grain
    pits = smooth(0.7, 1.47, -t.grit + 0.32 * t.mid)
    t.h -= 0.15 * pits
    t.tone(-0.071 * pits)
    t.r += 0.074 * pits


def glass(t):
    k = t.k
    if k == "ancient_glass":
        d, _, tone = t.cell(33, 47)
        dot = d - 0.14 * tone
        rim = pulse(dot, 670) * smooth(0.18, 0.92, tone)
        bubble = smooth(0.017, -0.024, dot)
        t.mix(0.74 * rim + 0.29 * bubble)
        t.tone(0.045 * t.low + 0.027 * t.mid + 0.18 * bubble)
        t.h += 0.143 * t.low + 0.051 * t.mid + 0.094 * rim - 0.167 * bubble
        t.r += 0.23 * rim + 0.09 * bubble + 0.037 * t.mid
    else:
        t.h += 0.016 * t.low + 0.008 * t.fine
        t.tone(0.008 * t.mid)
    t.r += 0.22 * t.a * sat(t.dirt)


def fibre(t):
    x, y = t.x, t.y
    if t.k == "straw":
        t.tone(0.1 * t.mid + 0.053 * t.fine)
        for i, s in enumerate((1, -1, 2, -3, 5)):
            u = (22 + 6 * i) * y + s * x + 0.095 * t.low + 0.014 * t.mid
            arc = abs((u + 0.5) % 1 - 0.5)
            line = smooth(0.202, 0.177, arc) * smooth(-0.27, 0.34, t.noise(7, 26))
            t.mix(0.92 * line, "ebc679" if i % 2 else "b38240")
            t.tone(
                line
                * (
                    0.064 * t.mid
                    + 0.039 * t.grit
                    + 0.082 * sin(TAU * 5 * u)
                    - 0.129 * arc
                )
            )
            t.h += (0.185 - arc * 0.68) * line
    else:
        # Three strands revolve within each cord; inner fibres countertwist.
        u = 8 * y + 0.044 * t.low
        lane = abs((u + 0.5) % 1 - 0.5)
        v = 17 * x + 8 * y + 0.17 * sin(TAU * u) + 0.038 * t.mid
        strand = abs((v + 0.5) % 1 - 0.5)
        outer = sqrt(sat(1 - 4 * lane**2))
        roll = sqrt(sat(1 - 4 * strand**2))
        thread = sin(TAU * (117 * x - 182 * y + 0.55 * roll + 0.19 * t.mid))
        t.tone(
            0.201 * (roll - 0.69)
            + 0.19 * (outer - 0.84)
            + 0.058 * thread
            + 0.043 * t.fine
        )
        t.mix(0.51 * (1.0 - roll) + 0.46 * (1.0 - outer))
        t.h += (
            0.48 * (outer - 0.77)
            + 0.29 * (roll - 0.63)
            + 0.041 * thread
            + 0.033 * t.grit
        )
    t.r += 0.064 * t.grit


def organic(t):
    k = t.k
    if k in ("bone", "ivory"):
        ray = t.noise(13, 229)
        stria = cos(TAU * (118 * t.y + 4 * t.x + 1.48 * t.low + 0.21 * t.mid))
        t.tone(0.021 * t.low + 0.024 * ray + 0.018 * stria)
        t.mix(0.39 * smooth(0.29, 1.3, t.dirt))
        t.h += 0.046 * ray + 0.019 * stria + 0.059 * t.low
        if k == "bone":
            pits = smooth(1.0, 1.93, t.grit + 0.59 * t.fine)
            t.mix(0.52 * pits)
            t.h -= 0.28 * pits
    elif k in ("oil", "ink", "wax"):
        flow = sin(TAU * (3 * t.y + 2 * t.x + 0.244 * t.low + 0.043 * t.mid))
        t.mix((0.22 if k == "wax" else 0.096) * sat(t.dirt + 0.41 * flow))
        t.h += 0.137 * flow + 0.053 * t.low
        if k == "wax":
            t.tone(0.026 * t.mid + 0.017 * t.grit)
            t.h += 0.072 * t.fine
        t.r += 0.035 * t.dirt
    elif k == "bread":
        d, edge, hue = t.cell(7, 8, 0.13)
        split = exp(-abs(edge + 0.021 * t.grit) * 34) * sat(0.62 + 0.56 * t.mid)
        hole = smooth(1.02, 1.55, t.fine + 0.39 * t.grit)
        t.h += (
            0.156 * (0.41 - d)
            + 0.094 * t.mid
            + 0.036 * t.grit
            - 0.218 * hole
            - 0.197 * split
        )
        t.mix(smooth(0.06, 0.84, t.dirt + 0.32 * hue) * 0.83)
        t.mix(0.77 * split, "edc785")
        t.tone(0.059 * t.mid + 0.04 * t.fine + 0.037 * t.grit - 0.119 * hole)
    elif k == "ash":
        cinder = smooth(0.42, 1.24, t.fine + 0.46 * t.mid + 0.47 * t.grit)
        t.mix(0.82 * cinder)
        t.tone(0.094 * t.low + 0.059 * t.mid + 0.076 * t.grit)
        t.h += 0.109 * t.mid + 0.064 * t.fine + 0.066 * t.grit + 0.16 * cinder
    else:
        d, edge, hue = t.cell(12, 24, 0.098)
        ash = smooth(0.38, 1.24, t.mid + 0.61 * t.fine)
        split = smooth(0.15, 0.02, edge + 0.035 * t.grit)
        t.mix(0.63 * ash, "908d83")
        t.tone(0.12 * (hue - 0.5) - 0.087 * split + 0.031 * t.grit)
        t.h += 0.17 * (hue - 0.5) + 0.056 * t.mid - 0.254 * split + 0.031 * t.grit
        t.r += 0.17 * hue


def road(t):
    d, _, tone = t.cell(224)
    bits = smooth(0.34, 0.228, d + 0.066 * t.grit) * tone
    fissure = smooth(0.28, 0.62, t.mid + 0.23 * t.fine) * exp(
        -45
        * abs(
            sin(TAU * (2 * t.x + t.y + 0.147 * t.low + 0.031 * t.mid + 0.008 * t.fine))
        )
    )
    dust = t.noise(864)
    t.tone(
        0.036 * t.low + 0.042 * t.mid + 0.037 * t.fine + 0.042 * t.grit + 0.061 * dust
    )
    t.mix(0.66 * bits)
    t.tone(-0.18 * fissure)
    t.h += 0.1 * t.mid + 0.053 * t.grit + 0.047 * dust + 0.166 * bits - 0.31 * fissure
    t.r += 0.067 * dust


FAMILIES.update(
    cloth=cloth,
    hide=hide,
    metal=metal,
    glass=glass,
    fibre=fibre,
    organic=organic,
    road=road,
)
