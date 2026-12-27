"""Layered soles, fastenings, a continuous crook and a seven-branch light."""

from shapes import *


def sandal(s, side):
    name = s.name = "Left" if side > 0 else "Right"

    def surface(a, r=1.0, layer=0):
        u = cos(a)
        v = sin(a)
        x = 143 * np.sign(u) * abs(u) ** 0.874
        y = (
            45
            * np.sign(v)
            * abs(v) ** 0.716
            * (1 + 0.142 * u - 0.226 * np.exp(-(((u + 0.217) / 0.334) ** 2)))
        )
        y += side * (0.032 * x + 4.01 * sin(2.71 * u) - 4.3 * clip(1.71 * u))
        x = x * r
        y = y * r
        return xyz(
            x,
            y,
            2.32 * (x / 143) ** 4
            + 8.02 * clip(x / 143) ** 4
            + 0.873 * (y / 46) ** 2
            + layer,
        )

    a = lin(0, 2 * pi, 170)
    colors = [
        V([0.123, 0.037, 0.014]),
        V([0.308, 0.117, 0.041]),
        V([0.213, 0.078, 0.027]),
    ]
    for j, c in enumerate(colors):
        offset = j * 3.91
        for top in (0, 1):
            a, r = np.meshgrid(
                lin(0, pi * 2, 170), lin(0.0004, 0.985, 20)[:: -1 if top else 1]
            )
            p = surface(a, r, offset + 3.91 * top)
            if j == 2 and top:
                x, y = p[..., 0], p[..., 1]
                wear = clip(
                    np.exp(-(((x + 88) / 29) ** 2) - (y / 23) ** 2)
                    + np.exp(-(((x - 69) / 32) ** 2) - (y / 34) ** 2)
                )
                c = col(c, c * 0.359, wear)
            s.grid(SOFT, p, p[..., 0], p[..., 1], c)
        a, d = np.meshgrid(lin(0, pi * 2, 170), [0.0, 0.14, 0.47, 0.776, 0.94, 1])
        q = surface(a, 0.985 + 0.015 * sin(pi * d) ** 0.6, offset + 3.91 * d)
        s.grid(
            SOFT,
            q,
            95 * a,
            3.91 * d,
            colors[j] * (0.48 + 0.743 * sin(pi * d))[..., None],
        )
    a = lin(0, 2 * pi, 420)
    stitch = surface(a, 0.914 + cos(84 * a) * 0.003, 11.8)
    for i in range(84):
        j = i * 5
        s.cord(stitch[j : j + 4], 0.49, oak * 1.4, LINEN, 6, cap=False)
    toe = V([79, -side * 10.5, 36.7])
    s.cord(
        [toe * [1, 1, 0] + Z * 10.6, toe - Z * 8, toe],
        V([4.4, 3.38, 4.19]),
        walnut,
        SOFT,
        16,
    )
    s.ball(toe, [7, 6, 4.31], leather, SOFT, 22)
    # Flattened leather straps run into the toe peg and both side anchors.
    for flank in (-1, 1):
        t = lin(0, 1, 62)
        start = V([-69, 30.5 * flank - 6.2 * side, 10.3])
        path = (
            start
            + (toe - start) * t[:, None]
            + xyz(-11 * sin(pi * t), flank * 11 * sin(pi * t), 35 * sin(pi * t) ** 0.85)
        )
        s.cord(path, 8.91 - 3.62 * t, leather * 1.51, SOFT, 18, ratio=0.259, up=Z)
        s.cord(path + [0, 0, 1.71], 0.611, walnut * 1.7, SOFT, 7)
        s.ball(start + Z * 2.83, [7.5, 4.3, 2.55], walnut, SOFT, 19)
    t = lin(0, pi, 79)
    h = xyz(
        -69 - 69 * sin(t),
        (30.5 + 9.8 * sin(t)) * cos(t) - 6.2 * side,
        10.3 + 35.6 * sin(t) ** 0.824,
    )
    # Horizontal hoop viewed on edge. Its upper and lower beads follow the wrap.
    s.cord(h, 2.25, leather * 1.08, SOFT, 18, ratio=2.99, up=Z)
    for k in (-5.76, 5.76):
        s.cord(h + k * Z, 0.76, wood, SOFT, 6)
    s.place(name, [-12 * side, side * 69.0, 0], -0.11 * side)
    s.details[name] = dict(
        layers=3, layer_mm=3.91, toe=toe.tolist(), heel_min_x_mm=float(h[:, 0].min())
    )


def crook(s):
    s.name = "Branch"
    # Smooth tangency at the bend. The shaft and hook share a single ring sequence.
    t = lin(0, 1, 206)
    p = xyz(
        1420 * t,
        13 * sin(2 * pi * t) * (1 - t) ** 1.55 + 21 * sin(t * pi) ** 2,
        1.86 * sin(t * pi * 2) ** 2,
    )
    a = lin(0, 4.19, 163)[1:]
    hook = xyz(1420 + 103 * sin(a), 106 * (1 - cos(a)), 1.69 * sin(a) ** 2)
    p = np.vstack([p, hook])
    run = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    r = 18.31 - 0.0028 * run + 1.21 * sin(run * 0.035) + 0.492 * cos(0.064 * run)
    for d, w in [(198, 21), (506, 17), (1197, 24), (1643, 16)]:
        r += 2.83 * np.exp(-(((run - d) / w) ** 2))
    r[-9:] *= np.linspace(1, 0.72, 9)
    c = col(
        oak * 0.487, oak * 1.151, 0.57 + 0.24 * sin(run / 113) + 0.182 * cos(run / 41)
    )
    s.cord(p, r, c, WOOD, 29, up=Z)
    s.place(s.name, [-762, -96, 0])
    s.details.update(sections=len(p), max_step_mm=float(np.diff(run).max()))


def lash(s):
    s.name = "Grip"
    t = lin(0, 1, 82)
    p = xyz(t * 251, 0, 0)
    r = 7.19 + 0.889 * sin(2 * pi * t) + 1.78 * np.exp(-(((t - 0.026) / 0.025) ** 2))
    r -= 1.946 * clip((t - 0.817) * 24)
    s.cord(p, r, wood * 1.47, WOOD, 32)
    for j in (0, 1):
        a = lin(0, pi * 2 * (5 if j else 3), 110)
        path = xyz(
            (219 if j else 11.5) + a * 0.517,
            (7.44 if j else 8.034) * cos(a),
            (7.44 if j else 8.034) * sin(a),
        )
        s.cord(path, 1.525, walnut * 1.219, SOFT, 10)
    # A constrictor turn crosses the three leather tails at their anchor.
    a = lin(-1.27, 3.78 * pi, 90)
    wrap = xyz(237 + 4 * sin(a * 0.5), 8.21 * cos(a), 8.21 * sin(a))
    s.cord(wrap, 1.61, leather * 1.314, SOFT, 10)
    s.place(s.name, [-300, 0, 0])
    s.name = "Thongs"
    for i in (-1, 0, 1):
        root = lin(0, 1, 30)
        p = xyz(
            -78 + 29 * root,
            i * (4.037 + 0.84 * root),
            9.78 + 6.421 - 1.72 * abs(i) + 0.14 * sin(15 * root),
        )
        t = lin(0, 1, 121)[1:]
        q = xyz(
            -49 + 332 * t + 9.74 * sin(pi * t * 3) * i,
            (4.877 + 54 * t) * i + 41.62 * sin(t * 6.73) * sin(pi * 0.812 * t),
            1.484
            + (14.717 - 1.72 * abs(i)) * np.exp(-((t / 0.131) ** 2))
            + 0.74 * sin(11 * t + i) ** 2 * clip(t * 11),
        )
        points = np.vstack([p, q])
        s.cord(
            points,
            np.r_[2.054 + 0.221 * root, 2.275 - 1.168 * t],
            leather * (1.16 + 0.27 * i),
            SOFT,
            16,
            ratio=0.531,
            up=Z,
        )
    s.details.update(grip_mm=251, wraps=10, tails=3)


def tool(kind, seed=17):
    s = Shape(dict(stand=60, sandals=34, whip=65, staff=49)[kind], seed=seed)
    if kind == "sandals":
        for side in (1, -1):
            sandal(s, side)
    elif kind == "staff":
        crook(s)
    elif kind == "whip":
        lash(s)
    else:
        lampstand(s)
    return s


def lampstand(s):
    gold = V([0.962, 0.559, 0.124])
    dark = gold * V([0.459, 0.366, 0.296])
    burnish = V([0.99, 0.715, 0.293])

    def hexstep(z, r, h):
        for j in range(6):
            a = (j + np.array([0, 1])) * pi / 3.0
            P = V(
                [
                    (r - 6, 0),
                    (r, 4),
                    (r, 13),
                    (r - 5, 17),
                    (r - 12, 20),
                    (r - 12, h - 16),
                    (r - 4, h - 11),
                    (r - 4, h - 3),
                    (r - 9, h),
                    (2, h),
                ]
            )
            u, t = np.meshgrid(lin(0, 1, 6), P[:, 1])
            x, y = [
                P[:, 0, None] * ((1 - u) * f(a[0]) + u * f(a[1])) for f in (cos, sin)
            ]
            c = V([dark, gold, burnish, dark, gold, gold, dark, burnish, gold, gold])
            s.grid(GOLD, xyz(x, y, z + t), r * u, t, c[:, None])
            p = V([0, 0.866 * (r - 11), z + h * 0.5]) @ rot((j - 1) * pi / 3)
            a = lin(0, 2 * pi, 81)
            axis = rot((j - 1) * pi / 3)
            s.cord(
                p + xyz(0.265 * r * cos(a), 0.0, h * 0.223 * sin(a)) @ axis,
                3,
                burnish,
                GOLD,
                10,
                up=Y @ axis,
                cap=False,
            )
            for e in range(6):
                b = pi * e / 3
                s.ball(
                    p + xyz(17 * cos(b), 0, 11 * sin(b)) @ axis,
                    [12, 5, 5.67],
                    burnish,
                    GOLD,
                    12,
                    axes=axis,
                )

    def petals(p, axis, r):
        # Eight individually flared lobes around a seed-shaped bud.
        axes = V([unit(np.cross(Y, axis)), Y, axis])
        s.pot(
            [
                (r * 0.53, -27),
                (r * 0.82, -22),
                (r, -9),
                (r * 0.94, 8),
                (r * 0.667, 24),
                (r * 0.378, 27),
            ],
            gold,
            GOLD,
            n=37,
            o=p,
            axes=axes,
            wear=0.0,
        )
        for j in range(8):
            a, t = np.meshgrid(lin(-1, 1, 8), lin(0, 1, 11))
            b = (j + 0.5) * pi / 4 + a * (0.012 + 0.448 * sin(pi * t) ** 0.68)
            w = r * (0.611 + 0.219 * sin(t * pi) + 0.844 * t * t + 0.118 * (1 - a * a))
            z = r * (-0.667 + 1.68 * t - 0.154 * a * a * t)
            q = xyz(w * cos(b), w * sin(b), z)
            c = col(gold * 0.673, burnish, 0.21 + 0.59 * t + 0.176 * cos(6 * a))
            s.grid(GOLD, q @ axes + p, a * r, z, c)
            s.cord((q[:, 4] * [1.015, 1.015, 1]) @ axes + p, 1.59, burnish, GOLD, 6)
        s.ring(p - axis * 24, r * 0.886, 4.16, burnish, GOLD, n=34, axes=axes)

    s.name = "Hexagonal"
    hexstep(0, 287, 105)
    hexstep(105, 231, 99)
    s.pot(
        [
            (0, 204),
            (148, 204),
            (148, 214),
            (127, 218),
            (116, 231),
            (103, 232),
            (94, 249),
            (71, 266),
            (67, 288),
            (54, 297),
            (64, 311),
            (61, 324),
            (32, 349),
            (30, 478),
            (25, 1410),
            (2, 1411),
        ],
        gold,
        GOLD,
        n=96,
        wear=0,
    )
    for z in (354, 447, 532, 639, 830, 1030, 1230):
        petals(Z * z, Z, 39)
    for n in (1, 2, 3):
        radius = n * 184.0
        H = radius * 1.301
        for sign in (-1, 1):
            s.name = "Arc_%d_%d" % (n, sign)

            def curve(a):
                return xyz(sign * radius * sin(a), 0, 1401 - H * cos(a))

            t = lin(0, 0.5 * pi, 87)
            s.cord(curve(t), 20.07 + 0.69 * cos(t * 6), gold, GOLD, 24, up=Y)
            for a in (
                (0.489, 1.13)
                if n == 1
                else (0.354, 0.824, 1.26)
                if n == 2
                else (0.289, 0.611, 0.938, 1.281)
            ):
                axis = unit(V([sign * radius * cos(a), 0, H * sin(a)]))
                petals(curve(a), axis, 29.66)
                s.ring(
                    curve(a) + axis * 32,
                    21.38,
                    3.91,
                    burnish,
                    GOLD,
                    n=28,
                    axes=V([unit(np.cross(Y, axis)), Y, axis]),
                )
    for k in range(-3, 4):
        s.name = "Cup_%02d" % (k + 4)
        x = k * 184
        o = V([x, 0, 0])
        petals(o + Z * 1392, Z, 33)
        s.pot(
            [
                (21, 1387),
                (25, 1393),
                (24, 1423),
                (34, 1431),
                (32, 1443),
                (25, 1451),
                (24, 1474),
                (42, 1484),
                (54, 1498),
                (68, 1527),
                (71, 1550),
                (74, 1558),
                (72, 1566),
                (64, 1566),
                (61, 1556),
                (55, 1537),
                (36, 1520),
                (0, 1513),
            ],
            gold,
            GOLD,
            n=63,
            o=o,
            wear=0.0,
        )
        s.ring(o + 1538 * Z, 69, 3.85, burnish, GOLD)
        s.ring(o + 1482 * Z, 38, 4.05, burnish, GOLD)
        s.pot(
            [(0, 1517), (57, 1547), (57, 1549), (0, 1550)],
            dark,
            GOLD,
            n=48,
            o=o,
            wear=0.0,
        )
        s.cord(
            [
                o + 1546 * Z,
                o + 1561 * Z + 4 * X,
                o + 1582 * Z + 7 * X,
                o + 1600 * Z + 7 * X,
            ],
            4.74,
            coal,
            LINEN,
            14,
        )
    s.details.update(cups=7, base_sides=6, tiers=2, petals=8)
