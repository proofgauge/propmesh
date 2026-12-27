"""Flexible media. Lengths and thicknesses in mm."""

from functools import lru_cache

import numpy as np

from geometry import Scene, V, Y, Z, grid, tau, unit, xyz
from surface import paper

DEFAULTS = {
    "papyrus": ("grc", "papyrus"),
    "skin": ("he", "square"),
    "codex": ("grc", "uncial"),
    "letter": ("la", "capital"),
    "wax": ("la", "capital"),
    "sherd": ("arc", "aramaic"),
}
DIM = {
    "papyrus": (495, 241, 0.48),
    "skin": (446, 247, 0.86),
    "letter": (222, 165, 0.53),
}


def torn(u, v, seed, age):
    rng = np.random.default_rng(seed)

    def edge(t, scale):
        nick = 0
        for k, depth in zip(rng.random(17), rng.uniform(0, scale, 17)):
            nick += (
                depth * np.maximum(1 - abs(t - k) / rng.uniform(0.006, 0.027), 0) ** 1.3
            )
        return (
            nick
            + scale * 0.156 * np.sin(267 * t + seed)
            + scale * 0.153 * rng.normal(size=t.shape)
        )

    return (
        (edge(v, 6) * (1 - u) ** 7 - edge(v, 8) * u**7) * age,
        (edge(u, 10) * v**10 - edge(u, 9) * (1 - v) ** 10) * age,
    )


def scroll_points(kind, u, v, opening, offset, seed, age):
    # An Archimedean spiral on each side. Solve for angle using the
    # integral of the radius. Radius decreases toward the free end.
    w, h, d = DIM[kind]
    radius = 13.85 if kind == "papyrus" else 12.8
    span = 48 + (w * 0.762 - 48) * opening
    spare = w - span
    left = spare * (0.15 + 0.7 * offset)
    s = u * w - left - span / 2
    length = np.maximum(0, abs(s) - span / 2)
    pitch = (d + 0.385) / tau
    r = np.sqrt(radius**2 - 2 * pitch * length)
    a = (radius - r) / pitch
    x = np.clip(s, -span / 2, span / 2) + np.sign(s) * r * np.sin(a)
    y = (0.5 - v) * h
    z = 2 + radius - r * np.cos(a)
    dx, dy = torn(u, v, seed, age)
    z += (
        0.28 * np.cos(v * 27 + 3 * u)
        + 0.24 * np.sin(55 * u + v * 7)
        + 0.38 * np.sin(17 * u + 7 * v)
    )
    return xyz(
        x + dx * 0.28 * np.cos(a), y + dy, z + np.sign(s) * dx * 0.28 * np.sin(a)
    )


def scroll(sc, kind, front, op, offset, seed, age):
    rim = "flesh" if kind == "skin" else "cut"
    p = scroll_points(kind, *grid(266, 54), op, offset, seed, age)
    sc.sheet(kind, p, front, rim, rim, DIM[kind][2])
    if kind == "skin":
        # The loop centres stay in material coordinates even inside the roll.
        for k in range(25):
            v = (k + 0.5) / 25
            a = np.linspace(0, 1, 12)
            uv = 0.129 + 0.0016 * np.sin(v * 9) + (a - 0.5) * 0.025
            p = scroll_points(kind, uv, v + 0.014 * (a - 0.5), op, offset, seed, age)
            dx = unit(np.gradient(p, axis=0))
            up = unit(np.cross(dx, Y))
            p += up * (0.92 * np.sin(np.pi * a) - 0.16)[:, None]
            sc.string("Seam", "linen", p, 0.53)
            for end in (p[0], p[-1]):
                sc.oval("Holes", "char", end, (0.92, 0.95, 0.33), 8)


def letter_points(u, v, seed, age, sealed=False):
    w, h, d = DIM["letter"]
    dx, dy = torn(u, v, seed, 0.41 * age)
    x = (u - 0.5) * w + dx
    y = (0.5 - v) * h + dy
    if sealed:
        r = np.sqrt(9.0**2 + 2 * 1.01 * (x + w / 2) / tau)
        a = (r - 9) * tau / 1.01
        return xyz(-r * np.sin(a), y, 15 + r * np.cos(a))
    wrinkle = 0.431 * np.cos(0.17 * y + 0.05 * x) + 0.35 * np.sin(0.097 * x + 0.16 * y)
    fold = (
        2.02 * np.exp(-abs(y - h / 6) / 7)
        + 1.6 * np.exp(-abs(y + h / 6) / 4)
        - 1.43 * np.exp(-abs(x) / 5)
    )
    return xyz(x, y, 2.79 + fold + wrinkle + 2 * ((2 * u - 1) ** 6 + (2 * v - 1) ** 8))


def letter(sc, front, seed, age, sealed):
    p = letter_points(*grid(144, 60), seed, age, sealed)
    # Writing on the inside of the roll.
    sc.sheet("Letter", p, front, "leaf", "cut", 0.53)
    if not sealed:
        return
    # Two turns, two plies, crossed ends and an impressed clay bulla.
    for ply in (-1, 1):
        a = np.linspace(0, 2 * tau, 144)
        r = 13.13 + 0.42 * ply * np.cos(19 * a)
        sc.string(
            "Tie",
            "cord" if ply == 1 else "linen",
            xyz(
                r * np.sin(a),
                0.4 * a - 2.5 + 0.41 * ply * np.sin(19 * a),
                15 + r * np.cos(a),
            ),
            0.62,
        )
    for k in (-1, 1):
        sc.string(
            "Tie",
            "cord",
            [[0, 0, 28], [k * 3, -9, 28], [k * 6, -16, 27], [k * 3, -21, 29]],
            0.95,
        )
    sc.oval("Seal", "seal", [0, 0, 30], [11, 11.5, 4.1], 32, 0.035)
    for i in range(8):
        a = i * tau / 8
        sc.oval(
            "Stamp",
            "blood",
            [4.35 * np.sin(a), 4.35 * np.cos(a), 33.48],
            [1.53, 1.53, 0.37],
            14,
        )
    sc.oval("Stamp", "blood", [0, 0, 34.02], [2.2, 2.2, 0.47], 18)


def sherd(sc, front, seed):
    u, v = grid(56, 44)
    rng = np.random.default_rng(seed)

    def profile(t, values):
        return np.interp(t, np.linspace(0, 1, len(values)), values)

    # Jitter only at the broken perimeter. The rear surface is a
    # parallel section of the same vessel, with no jagged offsets.
    x0 = (u - 0.5) * 132
    x = (
        x0
        + profile(v, [14, 6, 0, 3, 12, 17, 27]) * (1 - u)
        - profile(v, [16, 6, 0, 12, 8, 16, 28]) * u
    )
    x += rng.normal(size=(len(u), 1)) * 0.99 * (2 * u - 1) ** 8
    y = (
        (0.5 - v) * 94
        + profile(u, [15, 7, 4, 0, 1, 4, 6, 11]) * v
        - profile(u, [10, 12, 8, 1, 1, 0, 6, 12]) * (1 - v)
    )
    y += rng.normal(size=(1, u.shape[1])) * 0.84 * (2 * v - 1) ** 8
    z = 24.2 - x * x * 0.0039 + 0.32 * np.sin(0.33 * y) + 0.145 * np.sin(y * 0.81)
    sc.sheet(
        "Shard",
        xyz(x, y, z),
        front,
        "fired",
        "fired",
        7.5,
        unit(xyz(0.0078 * x, 0.0, 1.0)),
    )


def wax(sc, front):
    sc.box("Frame", "board", [0, 0, 4], [194, 142, 8])
    sc.box("Bed", "char", [0, 0, 8], [179, 127, 2])
    for k in (-1, 1):
        sc.box("Rails", "board", [k * 93, 0, 9], [8, 142, 5])
        sc.box("Rails", "board", [0, k * 67, 9], [178, 8, 5])
        sc.box("Beading", "cut", [k * 96, 0, 11.5], [1, 142, 0.6])
        sc.box("Beading", "cut", [0, k * 70, 11.5], [191, 1, 0.6])
        for y in (-43, 43):
            sc.rod("Pins", "bronze", [k * 93, y, 11], [k * 93, y, 12], 1.98)
    u, v = grid(62, 42)
    p = xyz((u - 0.5) * 178, (0.5 - v) * 126, 9.42 + 0.164 * np.sin(47 * v + 12 * u))
    sc.sheet("Wax", p, front, "char", "char", 0.69)


def book(sc, leaves, opening, turn, seed):
    tilt = (1 - opening) * 1.345 + 0.029
    # Two boards pivot around their inner edges. Underlying sheets fan
    # slightly. Each sheet is separate, including the four readable sides.
    for sign in (-1, 1):
        c = np.cos(tilt)
        s = np.sin(tilt)
        first = len(sc.parts)
        sc.box("Cover", "binding", [sign * 76, 0, 3.7], [151, 204, 7.4])
        sc.box("Lining", "hide", [sign * 76, 0, 7.49], [149, 201, 0.97])
        for y in (-54, 54):
            sc.box("Clasp", "strap", [sign * 151, y, 5], [21, 16, 3.1])
            sc.box("Clasp", "bronze", [sign * 162, y, 6], [12, 17, 4.8])
            for b in (-1, 1):
                sc.oval(
                    "Stud",
                    "bronze",
                    [sign * 162, y + b * 5.2, 8.4],
                    [1.53, 1.53, 0.9],
                    10,
                )
            sc.rod(
                "Hook", "bronze", [sign * 168, y - 7, 8], [sign * 168, y + 7, 8], 1.46
            )
        u, v = grid(22, 14)
        rng = np.random.default_rng(seed)
        for i in range(18):
            x = sign * (1.7 + u * (142 + rng.uniform(-1.8, 1.8)))
            y = (0.5 - v) * rng.uniform(189, 193)
            z = (
                8.5
                + i * 0.55
                + 0.19 * np.sin(u * 11 + v * 9 + i * 0.86)
                + 2.73 * np.sin(u * 2.91)
            )
            p = xyz(x, y, z)
            sc.sheet(
                "Gatherings",
                p[:, ::sign],
                "leaf",
                "leaf",
                "flesh" if i % 4 == 0 else "leaf",
                0.465,
            )
        sc.move(
            first,
            V([[c, 0, -s * sign], [0, 1, 0], [s * sign, 0, c]]),
            [sign * (1.4 + 20 * s), 0, 0.2],
        )
    width = 20 * np.sin(tilt) + 3
    sc.box("Spine", "binding", [0, 0, 4], [2 * width, 203, 7.9])
    for y in (-83, -46, 46, 83):
        sc.rod("Raised_bands", "hide", [-width, y, 5], [width, y, 5], 3.6)
    u, v = grid(60, 40)

    # Integrate the local tangent instead of shrinking a page in projection.
    def leaf(t, lift):
        f = t * np.pi
        bend = np.sin(f)
        theta = (
            tilt
            + (np.pi - 2 * tilt) * t
            + bend * (0.46 * np.sin(4.65 * u - 1.33) + 0.17 * (v - 0.5))
        )
        sag = 0.113 * np.cos(3.05 * u) * np.cos(f) + 0.019 * np.sin(13 * u + 6 * v)
        theta += sag * (1 - 0.67 * bend)

        def integral(a):
            return np.column_stack(
                [
                    np.zeros(len(a)),
                    np.cumsum((a[:, 1:] + a[:, :-1]) * 0.5 * 141 / 60, axis=1),
                ]
            )

        x = integral(np.cos(theta)) + np.cos(f) * 2.3
        y = (0.5 - v) * 191 + 0.4 * np.sin(u * 8 + v) + bend * (v - 0.4) * 4 * u
        z = (
            integral(np.sin(theta))
            + 19.45 * np.cos(tilt)
            + 2.21
            + lift
            + 0.43 * np.sin(v * 12 + u * 7 + t)
        )
        return xyz(x, y, z)

    sc.sheet("Left", leaf(1.0, 0)[:, ::-1], leaves[0], "leaf", "leaf", 0.41)
    sc.sheet("Right", leaf(0.0, 0), leaves[3], "leaf", "leaf", 0.42)
    sc.sheet("Turning_leaf", leaf(turn, 1.35), leaves[1], leaves[2], "leaf", 0.446)


def pen(sc, tip, axis=(0.57, -0.21, 0.81)):
    axis = unit(V(axis))

    def at(h):
        return V(tip) + axis * h

    sc.turn(
        "Calamus",
        "reed",
        at(0),
        at(166),
        [
            (0, 0.48),
            (0.018, 1.36),
            (0.068, 3.21),
            (0.92, 3.46),
            (0.964, 3.67),
            (1, 3.5),
            (1, 2.55),
            (0.975, 2.4),
        ],
        20,
        0.82,
    )
    sc.turn(
        "Wet_nib",
        "ink",
        at(-0.13),
        at(11),
        [(0, 0.29), (0.01, 0.53), (0.31, 1.48), (1, 2.78)],
        16,
        0.83,
    )
    for h in (35, 39, 131, 134, 136):
        sc.rod("Bands", "cord", at(h), at(h + 1.51), 3.6)


def tools(sc):
    start = len(sc.parts)
    pen(sc, (-113, 49, 4), (0.991, 0.126, 0.003))
    sc.rod("Point", "bronze", [-112, 35, 3.5], [52, 35, 3.5], 0.3, 16, 3.45)
    for h in range(19, 34, 3):
        sc.rod("Grip", "char", [h, 35, 3.5], [h + 1.7, 35, 3.5], 3.54)
    sc.box("Straightedge", "rule", [-34, -54, 3.1], [168, 22, 6])
    for i in range(31):
        t = 7.6 if i % 5 == 0 else 4.1
        sc.box("Cuts", "cord", [i * 5 - 108, -65 + t / 2, 6.15], [0.53, t, 0.22])
    sc.rod("Handle", "hide", [-35, -6, 7], [46, -6, 7], 7, 18, 6.2)
    for i in (-36, -33, 42, 45):
        sc.rod("Ferrule", "bronze", [i, -6, 7], [i + 2, -6, 7], 7.3, 18)
    u, v = grid(20, 3)
    sc.sheet(
        "Blade",
        xyz(-115 + 80 * u, 2 - v * (1 + 16 * np.sin(u * 1.79)), 7.9 - 1.44 * v * v),
        "steel",
        "steel",
        "steel",
        1.26,
    )
    c = V([98.0, 32.0, 0.01])
    sc.turn(
        "Inkwell",
        "pot",
        c,
        c + Z * 52,
        [
            (0, 0.01),
            (0, 22),
            (0.06, 25),
            (0.44, 29),
            (0.7, 28),
            (0.79, 19),
            (0.84, 16),
            (0.93, 16),
            (0.96, 18),
            (1, 17),
            (1, 12),
            (0.8, 12),
            (0.58, 21),
            (0.23, 21),
            (0.12, 0.01),
        ],
        48,
    )
    for h, r in [(6, 25.62), (8, 26.21), (42, 18.05), (48, 17.46)]:
        sc.turn(
            "Inlay",
            "bronze",
            c + Z * h,
            c + Z * (h + 1.35),
            [(0, r - 0.2), (0.12, r), (0.88, r), (1, r - 0.2)],
            40,
        )
    sc.rod("Liquid", "ink", c + Z * 45, c + Z * 45.66, 12.47, 48)
    sc.oval("Pumice", "pumice", [95, -46, 16], [32, 22, 16], 48, 0.075)

    # Rest each rigid assembly on the same work plane.
    for assembly in [
        ("Calamus", "Bands", "Wet_nib"),
        ("Grip", "Point"),
        ("Straightedge", "Cuts"),
        ("Handle", "Ferrule", "Blade"),
        ("Inkwell", "Inlay", "Liquid"),
        ("Pumice",),
    ]:
        pieces = [p for p in sc.parts[start:] if p.name in assembly]
        floor = min(np.min(p.p[:, 2]) for p in pieces)
        for piece in pieces:
            piece.p[:, 2] -= floor


@lru_cache(12)
def surfaces(kind, pages, style, age, seed, page):
    if kind == "tools":
        return []
    if kind != "codex":
        if len(pages) != 1:
            raise ValueError("Only a book can contain page breaks")
        return [paper(kind, pages[0], style, age, seed)]
    if not 0 <= page < len(pages):
        raise ValueError("Page outside input")

    def face(i):
        return pages[i] if 0 <= i < len(pages) else ""

    return [
        paper(
            kind,
            face(i),
            style,
            age,
            seed,
            i,
            face(i - 1 if (i - page) % 2 == 0 else i + 1),
        )
        for i in range(page, page + 4)
    ]


def make(
    kind,
    pages=(),
    style="",
    age=0.47,
    seed=2,
    opening=1,
    offset=0.5,
    page=0,
    turn=0,
    sealed=False,
):
    sc = Scene()
    maps = surfaces(kind, tuple(pages), style, age, seed, page)
    if kind == "tools":
        tools(sc)
    elif kind in ("papyrus", "skin"):
        scroll(sc, kind, maps[0], opening, offset, seed, age)
    elif kind == "codex":
        book(sc, maps, opening, turn, seed)
    elif kind == "letter":
        letter(sc, maps[0], seed, age, sealed)
    elif kind == "wax":
        wax(sc, maps[0])
    elif kind == "sherd":
        sherd(sc, maps[0], seed)
    else:
        raise ValueError(kind)
    return sc
