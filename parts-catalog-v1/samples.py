"""Small original GLB examples with cardboard-scale settings. Z up in the builder."""

import json, sys, argparse
from pathlib import Path
import numpy as np
from math import pi, sin, cos
import geometry as g
from geometry import V, R, frame, grid

wood = "w995734"
oak = "wba7b46"
dark = "w583423"
ink = "p223131"
leather = "f814426"
paper = "ff5dfaf"
gold = "gd3993f"
bronze = "gb47536"
olive = "oe5b831"
leaf = "o456d41"
pale = "se3d3af"
clay = "sbd6344"
tile = "s9f4b38"
rock = "sb8a986"
red = "f9d3e2c"
blue = "f285865"
cream = "fead9b9"
rope = "wd6ad70"
sea = "p257378"
black = "o352620"


def b(c, p, d, a=0, r=0.009, wear=0.16, t=1):
    g.block("model", c, p, d, t, a, r, wear)


def lat(c, p, points, k=32, t=1, axis=None, stretch=(1, 1), flute=0):
    g.lathe(
        "model",
        c,
        p,
        points,
        t,
        k,
        0 if axis is None else frame(axis),
        stretch=stretch,
        flute=flute,
    )


def rod(c, p, q, r, end=None, k=12):
    g.pole("model", c, p, q, r, 1, k, end)


def line(c, pts, r, k=8):
    g.tube("model", c, pts, r, k=k)


def orb(c, p, d, axis=(0, 0, 1), k=14, t=1):
    x, y, z = d
    lat(
        c,
        p,
        [(x * cos(a), z * sin(a)) for a in np.linspace(-1.55, 1.55, 9)],
        k,
        t,
        axis,
        (1, y / x),
    )


def ring(c, p, r, w, axis=(0, 0, 1), k=40):
    lat(c, p, [(r + w * cos(a), w * sin(a)) for a in np.linspace(0, 2 * pi, 9)], k, axis=axis)


def sheet(c, p, t=1):
    p = V(p)
    uv = np.stack(np.meshgrid(np.linspace(0, 1, p.shape[1]), np.linspace(0, 1, len(p))), 2)
    g.add("model", c, p, grid(*p.shape[:2]), uv, t)


def book(x, y, z, L=0.43, c=red, a=0.0):
    s = L / 0.43
    for dz, dy, w, d, h, m in [
        (0.032, 0, 0.411, 0.296, 0.049, paper),
        (0.064, 0, 0.43, 0.315, 0.014, c),
        (0.006, 0, 0.43, 0.315, 0.012, c),
        (0.035, 0.148, 0.43, 0.026, 0.071, c),
    ]:
        b(m, [x, y, z] + g.spin(a) @ V([0, dy * s, dz * s]), V([w, d, h]) * s, a, 0.003 * s)
    for i in (-1, 1):
        for j in (-1, 1):
            b(
                gold,
                [x, y, z] + g.spin(a) @ V([0.174 * i, 0.121 * j, 0.072]) * s,
                [0.067 * s, 0.048 * s, 0.003 * s],
                a,
                0.001,
            )
    ring(gold, (x, y, z + 0.072 * s), 0.063 * s, 0.003 * s)
    for i in (-1, 1):
        b(
            gold,
            [x, y, z] + g.spin(a) @ V([i * 0.119, -0.157, 0.033]) * s,
            [0.032 * s, 0.018 * s, 0.07 * s],
            a,
        )


def bundles():
    for i, c in enumerate((dark, blue, red)):
        book(0, 0, 0.074 * i, 0.49 - 0.032 * i, c, (-0.05, 0.11, -0.075)[i])
    for x in (-0.158, 0.158):
        rod(rope, (x, -0.16, 0.222), (x, 0.161, 0.222), 0.009)
        rod(rope, (x, -0.16, 0.222), (x, -0.181, 0.005), 0.009)
        rod(rope, (x, 0.16, 0.222), (x, 0.179, 0.005), 0.009)


def desk(meal=False):
    for x in (-0.57, 0.57):
        for y in (-0.231, 0.231):
            lat(
                wood,
                [x, y, 0],
                [
                    (0.052, 0),
                    (0.052, 0.033),
                    (0.063, 0.058),
                    (0.058, 0.1),
                    (0.041, 0.126),
                    (0.053, 0.17),
                    (0.049, 0.192),
                    (0.032, 0.22),
                    (0.042, 0.445),
                    (0.059, 0.478),
                    (0.058, 0.51),
                    (0.04, 0.545),
                    (0.061, 0.596),
                    (0.061, 0.721),
                ],
                k=16,
                flute=0.048,
            )
            for z in [0.105, 0.506]:
                ring(gold, [x, y, z], 0.049, 0.004)
        b(wood, [x, 0, 0.137], [0.068, 0.52, 0.065])
        b(dark, [x, 0, 0.667], [0.077, 0.51, 0.153])
    b(wood, [0, 0, 0.139], [1.17, 0.089, 0.061])
    for y in [-0.23, 0.23]:
        b(dark, [0, y, 0.661], [1.22, 0.078, 0.14])
    for x in [-0.337, 0, 0.337]:
        b(oak, [x, -0.272, 0.66], [0.318, 0.033, 0.118])
        b(wood, [x, -0.297, 0.66], [0.27, 0.02, 0.079])
        ring(gold, [x, -0.321, 0.641], 0.026, 0.004, (0, 1, 0))
        orb(gold, [x, -0.322, 0.664], [0.017] * 3)
    b(wood, [0, 0, 0.747], [1.43, 0.692, 0.062])
    for y in np.linspace(-0.307, 0.307, 5):
        b(oak, [0, y, 0.79], [1.455, 0.153, 0.042], t=R(0.87, 1.07))
    if meal:
        b(blue, [0, 0, 0.814], [0.482, 0.77, 0.01])
        for x in [-0.511, 0.53]:
            lat(
                clay,
                [x, 0.072, 0.82],
                [(0.078, 0), (0.154, 0.054), (0.149, 0.068), (0.125, 0.038), (0.001, 0.018)],
            )
        for i in range(5):
            orb("ocb8235", [R(-0.25, 0.25), R(-0.163, 0.188), 0.866], [0.101, 0.076, 0.052])
        return
    for i in range(3):
        book(0.44, 0.113, 0.815 + i * 0.049, 0.292, (dark, blue, red)[i], (0.03, 0.19, 0.09)[i])
    b(paper, [-0.06, -0.067, 0.821], [0.51, 0.416, 0.007], -0.075)
    for x in [-0.296, 0.195]:
        rod(paper, [x, -0.302, 0.853], [x, 0.154, 0.853], 0.043, k=24)
        rod(wood, [x, -0.346, 0.853], [x, 0.195, 0.853], 0.016)
        for y in [-0.32, 0.174]:
            orb(gold, [x, y, 0.853], [0.026] * 3)
    lat(
        ink,
        [-0.511, 0.058, 0.814],
        [
            (0.048, 0),
            (0.064, 0.033),
            (0.058, 0.095),
            (0.035, 0.147),
            (0.049, 0.16),
            (0.03, 0.171),
            (0.019, 0.1),
        ],
    )
    ring(gold, [-0.511, 0.058, 0.959], 0.041, 0.006)
    a = V([-0.511, 0.058, 0.931])
    d = V([-0.151, 0.027, 0.401])
    rod(cream, a, a + d, 0.006)
    orb(cream, a + d * 0.663, [0.043, 0.012, 0.166], d)
    rod(rope, a + d * 0.22, a + d, 0.003)


def jar(c=sea, L=1, pos=(0, 0, 0), handle=True):
    p = V(pos)
    profile = [
        (0.128, 0),
        (0.133, 0.021),
        (0.122, 0.044),
        (0.192, 0.108),
        (0.224, 0.199),
        (0.215, 0.29),
        (0.184, 0.347),
        (0.099, 0.432),
        (0.085, 0.517),
        (0.092, 0.57),
        (0.119, 0.598),
        (0.116, 0.618),
        (0.092, 0.62),
        (0.069, 0.54),
        (0.074, 0.433),
        (0.155, 0.331),
        (0.194, 0.205),
        (0.113, 0.064),
        (0.001, 0.052),
    ]
    lat(c, p, V(profile) * L, 48)
    for r, z, w in [
        (0.125, 0.019, 0.008),
        (0.221, 0.237, 0.006),
        (0.220, 0.250, 0.003),
        (0.187, 0.344, 0.004),
        (0.094, 0.566, 0.005),
        (0.117, 0.613, 0.005),
    ]:
        ring(gold, p + [0, 0, z * L], r * L, w * L)
    for a in np.linspace(0, 2 * pi, 26, endpoint=False):
        d = V([cos(a), sin(a), 0.0])
        orb(
            "p93b094",
            p + L * (d * 0.213 + [0, 0, 0.293]),
            V([0.012, 0.008, 0.038]) * L,
            -d * 0.398 + [0, 0, 1],
            8,
        )
    if handle:
        pts = [
            [0.085, 0, 0.554],
            [0.13, 0, 0.562],
            [0.228, 0, 0.545],
            [0.272, 0, 0.49],
            [0.263, 0, 0.414],
            [0.196, 0, 0.316],
        ]
        line(c, p + V(pts) * L, 0.023 * L, 12)


def lamp():
    lat(
        bronze,
        [0, 0, 0],
        [
            (0.103, 0),
            (0.108, 0.011),
            (0.1, 0.024),
            (0.055, 0.036),
            (0.041, 0.063),
            (0.045, 0.103),
            (0.138, 0.144),
            (0.143, 0.195),
            (0.094, 0.221),
            (0.096, 0.243),
            (0.003, 0.243),
        ],
        48,
        flute=0.032,
    )
    for z, r in ((0.013, 0.107), (0.15, 0.14), (0.192, 0.14), (0.236, 0.094), (0.422, 0.113)):
        ring(gold, (0, 0, z), r, 0.0065)
    for a in np.arange(12) * pi / 6:
        x, y = 0.106 * cos(a), 0.106 * sin(a)
        rod(gold, (x, y, 0.21), (x, y, 0.42), 0.0045)
        pts = [
            (0.109 * cos(a + t), 0.109 * sin(a + t), 0.298 - 0.066 * cos(t * 12))
            for t in np.linspace(0, pi / 6, 15)
        ]
        line(gold, pts, 0.004)
    lat(
        gold,
        [0, 0, 0.41],
        [
            (0.108, 0),
            (0.119, 0.009),
            (0.113, 0.024),
            (0.088, 0.031),
            (0.056, 0.063),
            (0.035, 0.07),
            (0.029, 0.099),
            (0.01, 0.104),
        ],
        40,
        flute=0.045,
    )
    ring(bronze, (0, 0, 0.551), 0.04, 0.009, (0, 1, 0))
    lat("lffaf31", [0, 0, 0.245], [(0.009, 0), (0.052, 0.036), (0.04, 0.078), (0.001, 0.157)])
    for i in range(18):
        a = i * pi / 9
        orb(gold, [0.14 * cos(a), 0.14 * sin(a), 0.173], [0.006, 0.006, 0.009])


def chair():
    for x in (-0.235, 0.235):
        for y in (-0.218, 0.218):
            top = 0.479 if y < 0 else 1.06
            rod(wood, (x, y, 0.016), (x, y, top), 0.036)
            for z in [0.035, 0.19, 0.384, top]:
                orb(oak, [x, y, z], [0.042] * 3)
        b(oak, [x, 0, 0.19], [0.043, 0.43, 0.057])
    b(dark, [0, 0, 0.425], [0.543, 0.512, 0.091])
    b(red, [0, -0.01, 0.49], [0.51, 0.498, 0.067], r=0.032)
    b(wood, [0, 0.215, 1.004], [0.502, 0.069, 0.13])
    for x in np.linspace(-0.16, 0.16, 5):
        rod(oak, [x, 0.216, 0.444], [x, 0.216, 0.98], 0.017)
    ring(gold, [0, 0.174, 1], 0.044, 0.005, (0, 1, 0))


def stairs(n=2):
    for i in range(n):
        b(rock, (0, 0.16 * i, 0.095 + 0.19 * i), (4.13 - 0.25 * i, 2.65 - 0.33 * i, 0.19), r=0.025)


def pot(x, y, z, tree=False):
    lat(
        clay,
        (x, y, z),
        [(0.145, 0), (0.22, 0.294), (0.241, 0.302), (0.241, 0.355), (0.2, 0.357), (0.18, 0.261)],
        k=15,
    )
    ring(pale, [x, y, z + 0.294], 0.219, 0.014, k=16)
    if tree:
        rod(dark, [x, y, z + 0.31], [x - 0.08, y, z + 1.82], 0.051, 0.029)
        for i in range(39):
            a = R(0, 2 * pi)
            r = R(0.025, 0.324)
            v = V([x - 0.058 + r * cos(a), y + r * sin(a), z + R(1.42, 2.087)])
            if i % 3 == 0:
                rod(wood, [x, y, z + 1.136], v, 0.014, 0.009, 6)
            orb(
                leaf if i % 4 else "o799348",
                v,
                [0.144, 0.108, 0.263],
                (0.65 * cos(a), 0.65 * sin(a), 1),
                7,
                R(0.7, 1.16),
            )
    else:
        for a in np.linspace(0, 2 * pi, 16, endpoint=False):
            orb(
                leaf,
                [x + 0.151 * cos(a), y + 0.151 * sin(a), z + 0.447],
                [0.064, 0.041, 0.213],
                [cos(a), sin(a), 0.73],
                8,
                t=R(0.65, 1.4),
            )


def portal():
    stairs()
    for side in (-1, 1):
        for i in range(8):
            b(pale, [side * 1.246, 0.45, 0.49 + i * 0.222], [0.834, 0.597, 0.222], t=R(0.75, 1.05))
            b(rock, [side * 0.858, 0.064, 0.49 + i * 0.222], [0.253, 0.261, 0.222])
        b(pale, [side * 0.864, 0.03, 0.493], [0.487, 0.498, 0.221])
        b(pale, [side * 0.864, 0.06, 2.111], [0.527, 0.417, 0.181])
        lat(
            pale,
            [side * 0.864, 0.022, 0.591],
            [(0.2, 0), (0.21, 0.078), (0.147, 0.146), (0.121, 1.317), (0.213, 1.4), (0.205, 1.478)],
            18,
            flute=0.061,
        )
    for a in np.linspace(0.105, pi - 0.105, 15):
        u = V([cos(a), 0, sin(a)])
        m = V([[sin(a), 0, cos(a)], [0, 1, 0], [-cos(a), 0, sin(a)]])
        b(
            rock if abs(a - pi / 2) > 0.1 else pale,
            [0, 0.332, 2.15] + u * 0.941,
            [0.193, 0.731, 0.471],
            m,
            0.016,
            t=R(0.765, 1.12),
        )
    for i in range(14):
        x = (i - 6.5) * 0.111
        h = 1.81 + max(0, 0.812**2 - x**2) ** 0.5
        b(wood if i % 2 else "w894126", [x, 0.4, 0.39 + h / 2], [0.11, 0.099, h])
    for s in [-1, 1]:
        for z in [0.73, 1.332, 1.935]:
            b(black, [s * 0.403, 0.314, z], [0.666, 0.044, 0.065])
            for x in [0.248, 0.631]:
                orb(gold, [s * x, 0.282, z], [0.019] * 3)
        ring(gold, [s * 0.148, 0.27, 1.39], 0.071, 0.013, (0, 1, 0))
    pot(-1.398, -0.184, 0.373, True)
    pot(1.394, -0.21, 0.373)


def well(fountain=False):
    lat(rock, [0, 0, 0], [(0.78, 0), (0.78, 0.14), (0.681, 0.16), (0.621, 0.17)], k=12)
    for z in [0.239, 0.401, 0.563, 0.725]:
        for a in np.arange(14) * pi / 7 + z:
            b(
                pale,
                [0.575 * cos(a), 0.575 * sin(a), z],
                [0.136, 0.25, 0.163],
                a,
                0.015,
                t=R(0.71, 1.06),
            )
    ring(pale, [0, 0, 0.795], 0.575, 0.081)
    lat("p32797c", [0, 0, 0.66], [(0.01, 0), (0.542, 0.01)], k=30)
    if fountain:
        lat(
            pale,
            [0, 0, 0.641],
            [
                (0.116, 0),
                (0.086, 0.402),
                (0.352, 0.528),
                (0.364, 0.609),
                (0.118, 0.554),
                (0.071, 0.85),
                (0.001, 0.91),
            ],
            k=20,
        )
        for a in np.arange(8) * pi / 4:
            line(
                "p77bbba",
                [
                    (
                        cos(a) * (0.351 + 0.116 * t),
                        sin(a) * (0.351 + 0.116 * t),
                        1.267 - 0.62 * t * t,
                    )
                    for t in np.linspace(0, 1, 9)
                ],
                0.008,
            )
        return
    for x in [-0.697, 0.697]:
        b(wood, [x, 0, 0.904], [0.112, 0.119, 1.834])
    rod(oak, [-0.919, 0, 1.65], [0.89, 0, 1.65], 0.069)
    b(wood, [0.895, 0, 1.535], [0.073, 0.068, 0.312])
    rod(dark, [0.895, 0, 1.39], [1.038, 0, 1.39], 0.028)
    for x in np.arange(-0.13, 0.129, 0.027):
        ring(rope, [x, 0, 1.65], 0.079, 0.013, [1, 0, 0], 16)
    rod(rope, [0, -0.076, 1.647], [0, -0.09, 1.129], 0.012)
    lat(oak, [0, -0.09, 0.802], [(0.102, 0), (0.153, 0.297), (0.133, 0.299), (0.09, 0.013)], k=11)
    ring(dark, [0, -0.09, 1.128], 0.139, 0.009, [0, 1, 0], 20)
    for z, r in [(0.855, 0.111), (1.029, 0.143)]:
        ring(bronze, [0, -0.09, z], r, 0.01, k=12)


def pavilion():
    stairs(1)
    for x in [-1.63, 0, 1.63]:
        for y in (-0.904, 0.904):
            lat(
                pale,
                [x, y, 0.19],
                [
                    (0.199, 0),
                    (0.22, 0.152),
                    (0.137, 0.232),
                    (0.11, 1.948),
                    (0.22, 2.054),
                    (0.195, 2.151),
                ],
                18,
                flute=0.071,
            )
            b(rock, [x, y, 2.298], [0.39, 0.4, 0.143])
    for k in [-1, 1]:
        for i in range(23):
            x = (i - 11) * 0.182
            b(
                tile,
                [x, 0.651 * k, 2.593],
                [0.183, 1.45, 0.11],
                V([[1, 0, 0], [0, 0.923, 0.385 * k], [0, -0.385 * k, 0.923]]),
                0.014,
                t=R(0.8, 1.16),
            )
            rod(clay, [x, 0, 2.924], [x, k * 1.319, 2.38], 0.045)
        b(wood, [0, 0.928 * k, 2.387], [4.08, 0.254, 0.211])
    rod(clay, [-2.1, 0, 2.922], [2.1, 0, 2.922], 0.107)
    pot(-1.226, -0.59, 0.193)


def tent():
    for y in [-0.986, 1.02]:
        rod(wood, [0, y, 0], [0, y, 2.108], 0.035)
    for x in [-1, 1]:
        for i in range(10):
            y = -1 + i * 0.2
            pts = [
                [
                    [x * (1.336 * t**1.196), d, 2.02 - 1.944 * t + 0.042 * cos(d * 31.4)]
                    for d in [y, y + 0.1, y + 0.2]
                ]
                for t in np.linspace(0, 1, 10)
            ]
            sheet(cream if i % 5 else red, pts)
        for y in [-1, 1]:
            line(rope, [[0, y, 2.067], [x * 1.334, y, 0.089], [x * 1.58, y * 1.177, 0.036]], 0.012)
            rod(dark, [x * 1.579, y * 1.158, 0.01], [x * 1.645, y * 1.18, 0.181], 0.024)
        sheet(
            cream,
            [
                [
                    [x * (0.009 + u * 0.49) * t, -1 + 0.091 * u, 1.96 * (1 - t) + 0.04]
                    for u in [1, 1.5, 2.49]
                ]
                for t in np.linspace(0.02, 1, 15)
            ],
        )
    b(red, [0, 0, 0.021], [1.439, 2.52, 0.032])
    for y in [-1.21, -1.08, 0.976]:
        b(cream, [0, y, 0.04], [1.425, 0.039, 0.013])


def stall():
    b(wood, (0, 0, 0.424), (2.181, 0.741, 0.831))
    for x in np.linspace(-1, 1, 14):
        b(oak, (x, -0.376, 0.423), (0.137, 0.052, 0.776), t=R(0.7, 1))
    for x in [-1.04, 1.04]:
        for y in [-0.372, 0.372]:
            rod(wood, (x, y, 0), (x, y, 2.08 + 0.378 * y), 0.045)
    for i in range(12):
        x = (i - 6) * 0.201
        c = red if i % 2 else cream
        sheet(
            c,
            [
                [
                    [
                        x + 0.201 * t,
                        y,
                        2.073 + 0.356 * y - 0.047 * cos(pi * y) + 0.034 * sin(t * pi),
                    ]
                    for t in (0, 0.5, 1)
                ]
                for y in np.linspace(-0.687, 0.682, 11)
            ],
        )
        sheet(
            c,
            [
                [
                    [x + 0.201 * t, -0.687 + 0.026 * v, 1.862 - v * (0.147 + 0.06 * sin(t * pi))]
                    for t in np.linspace(0, 1, 7)
                ]
                for v in (0, 1)
            ],
        )
    for x, c in [(-0.687, "od75c2a"), (0, "oa7ad45"), (0.687, "oe7ac31")]:
        b(oak, [x, 0, 0.873], [0.677, 0.733, 0.149])
        for i in range(40):
            p = R(-0.254, 0.253, 2)
            orb(
                c,
                [x + p[0], p[1], 1.097 - 0.385 * np.linalg.norm(p)],
                [0.076] * 3,
                k=7,
                t=R(0.681, 1.11),
            )


def figure(c=red, cover=cream, pose="walk", carry=None):
    skin = "ob97148"
    shade = "o713820"
    # Carved figures. Sleeves run along the upper arm and forearm.
    for side in (-1, 1):
        dy = 0.123 * side if pose == "walk" else 0.036 * side
        orb(dark, [side * 0.112, dy - 0.043, 0.058], [0.069, 0.136, 0.056])
        rod(skin, [side * 0.112, dy, 0.042], [side * 0.102, 0, 0.622], 0.044, 0.09)
        ring(leather, [side * 0.11, dy * 0.818, 0.134], 0.051, 0.008)
        arm = V([side * 0.205, 0, 1.364])
        elbow = V([side * 0.306, -0.047, 1.08])
        hand = V([side * 0.292, -0.133, 0.866])
        if pose == "walk":
            hand[1] += side * 0.18
        if pose in ["guide", "staff"] and side == 1:
            elbow = V([0.365, -0.089, 1.21])
            hand = V([0.455, -0.207, 1.418])
        if pose == "wave" and side == -1:
            elbow = V([-0.467, -0.083, 1.393])
            hand = V([-0.565, -0.133, 1.704])
        if pose == "show" and side == 1:
            elbow = V([0.48, -0.139, 1.261])
            hand = V([0.757, -0.222, 1.213])
        if pose in ["read", "carry", "fruit"]:
            hand = V([0.172 * side, -0.334, 1.167 if pose == "read" else 1.033])
        for j, (a, u) in enumerate([(arm, elbow), (elbow, hand)]):
            dif = u - a
            l = np.linalg.norm(dif)
            if j == 1:
                rod(skin, elbow, hand, 0.055, 0.035)
                lat(
                    c,
                    a,
                    [(0.083, -0.018), (0.09, 0.094), (0.091, l - 0.095), (0.069, l - 0.066)],
                    16,
                    axis=dif,
                    flute=0.05,
                )
                ring(gold, a + dif * (1 - 0.092 / l), 0.091, 0.009, dif, 20)
            else:
                rod(c, a, u, 0.105, 0.087, 18)
                orb(c, arm, [0.108, 0.102, 0.099])
                orb(c, elbow, [0.086] * 3)
        orb(skin, hand, [0.041, 0.048, 0.079], hand - elbow)
        orb(skin, hand - [side * 0.034, 0.018, 0], [0.024, 0.023, 0.036])
    lat(
        c,
        (0, 0, 0),
        [
            (0.307, 0.172),
            (0.297, 0.216),
            (0.279, 0.403),
            (0.231, 0.647),
            (0.202, 0.873),
            (0.176, 0.975),
            (0.193, 1.037),
            (0.22, 1.072),
            (0.226, 1.252),
            (0.245, 1.39),
            (0.152, 1.443),
            (0.081, 1.467),
        ],
        48,
        stretch=(1, 0.728),
        flute=0.057,
    )
    for z, r, h, m in [
        (0.201, 0.303, 0.028, gold),
        (0.252, 0.3, 0.012, cream),
        (1.056, 0.215, 0.073, dark),
    ]:
        lat(m, [0, 0, z], [(r, -h / 2), (r, h / 2)], 48, stretch=(1, 0.744), flute=0.051)
    b(gold, [0, -0.171, 1.054], [0.088, 0.015, 0.064])
    rod(skin, (0, 0, 1.358), (0, 0, 1.542), 0.089)
    orb(skin, [0, -0.019, 1.583], [0.109, 0.116, 0.144], k=22)
    orb(black, [0, 0.026, 1.644], [0.116, 0.114, 0.119], k=22)
    for j in [-1, 1]:
        orb(black, [0.041 * j, -0.13, 1.595], [0.014, 0.006, 0.006])
        orb(skin, [0.105 * j, -0.01, 1.57], [0.021, 0.018, 0.04])
        orb(shade, [0.04 * j, -0.133, 1.618], [0.022, 0.005, 0.005])
    orb(skin, [0, -0.136, 1.564], [0.015, 0.023, 0.028])
    orb(shade, [0, -0.127, 1.526], [0.022, 0.004, 0.004])
    if pose in ("walk", "staff", "guide"):
        orb(black, [0, -0.055, 1.468], [0.091, 0.074, 0.082])
    lat(
        cover,
        [0, 0, 1.646],
        [(0.133, -0.002), (0.151, 0.061), (0.121, 0.109), (0.091, 0.133), (0.001, 0.144)],
        32,
        stretch=(1, 1.12),
        flute=0.031,
    )
    ring(gold, [0, 0, 1.701], 0.153, 0.008)
    for side in [-1, 1]:
        pts = []
        for t in np.linspace(0, 1, 17):
            row = []
            for a in np.linspace(-1.016, 1.526, 14):
                w = 0.135 + 0.159 * t**0.687 + 0.016 * sin(9 * a)
                row.append(
                    [
                        side * w * cos(a),
                        0.03 + w * 0.767 * sin(a) - 0.069 * t,
                        1.696 - 0.914 * t + 0.149 * sin(a) * t + 0.047 * sin(7 * a) * t,
                    ]
                )
            pts.append(row)
        sheet(cover, pts)
        line(gold, [row[0] for row in pts], 0.007)
    if pose in ["guide", "staff"]:
        rod(oak, [0.437, -0.231, 0], [0.462, -0.207, 1.784], 0.018, 0.022)
        if pose == "staff":
            line(
                oak,
                [
                    [0.534 + 0.072 * cos(a), -0.207, 1.781 + 0.094 * sin(a)]
                    for a in np.linspace(pi, -0.21, 16)
                ],
                0.021,
            )
    if pose == "read":
        book(0, -0.33, 1.173, 0.383, dark)
    if pose == "carry":
        jar("p915536", 0.631, [0, -0.329, 0.951])
    if pose == "fruit":
        fruit([0, -0.363, 1.059], 0.88)


def fruit(p=(0, 0, 0), scale=1):
    lat(
        bronze,
        p,
        V(
            [
                (0.092, 0),
                (0.084, 0.028),
                (0.191, 0.071),
                (0.252, 0.143),
                (0.243, 0.142),
                (0.157, 0.083),
                (0.003, 0.069),
            ]
        )
        * scale,
        40,
        flute=0.025,
    )
    ring(gold, V(p) + [0, 0, 0.144 * scale], 0.25 * scale, 0.006 * scale)
    for j, k in enumerate([10, 6, 2]):
        for a in np.arange(k) * 2 * pi / k + j:
            v = (
                V(p)
                + V([(0.169 - 0.058 * j) * cos(a), (0.169 - 0.058 * j) * sin(a), 0.143 + 0.073 * j])
                * scale
            )
            orb("oe58229" if j != 1 else "oebb22f", v, V([0.056, 0.056, 0.053]) * scale)
            orb(
                leaf,
                v + V([0.031 * cos(a), 0.031 * sin(a), 0.044]) * scale,
                V([0.022, 0.005, 0.041]) * scale,
                [cos(a), sin(a), 0.246],
                8,
            )


def boat():
    for j in range(10):
        t = j / 9
        x = (0.704 + 0.336 * t) * 1.62
        y = 0.154 + 0.422 * t
        row = [
            [x * cos(a), y * sin(a), 0.326 * t + 0.212 * cos(a) ** 4]
            for a in np.linspace(0, 2 * pi, 51)
        ]
        if j:
            sheet(oak if j % 2 else wood, [last, row])
        last = row
    line(dark, last, 0.038)
    for x in np.linspace(-0.94, 0.94, 5):
        b(wood, (x, 0, 0.335), (0.188, 0.875, 0.063))
    rod(wood, (-0.38, 0, 0.002), (-0.32, 0, 2.461), 0.043)
    rod(dark, (-1.186, 0, 2.113), (0.906, 0, 2.389), 0.028)
    for i in range(12):
        pts = []
        for v in np.linspace(0, 1, 12):
            row = []
            for u in np.linspace(i / 12, (i + 1) / 12, 5):
                row.append(
                    [
                        -1.133 + u * (1.987 - 0.267 * v) + 0.315 * v,
                        -0.026 - 0.35 * sin(v * pi) * (1 - 0.63 * (2 * u - 1) ** 2),
                        2.115 + 0.268 * u - v * 1.57 + 0.13 * v * (1 - u) ** 3,
                    ]
                )
            pts.append(row)
        sheet(red if i in [1, 10] else paper, pts, t=R(0.92, 1.034))
        line(rope, [row[0] for row in pts], 0.005)
    for x in (-1.628, 1.628):
        rod(rope, [-0.331, 0.042, 2.309], [x, 0, 0.513], 0.011)
    for s in (-1, 1):
        rod(rope, [-0.34, 0, 2.211], [0.07, 0.577 * s, 0.344], 0.011)


def chest():
    for i in range(6):
        b(wood, [0, 0, 0.042 + i * 0.083], [1, 0.59, 0.081])
    for i in range(17):
        a = i * pi / 16
        m = V([[1, 0, 0], [0, sin(a), cos(a)], [0, -cos(a), sin(a)]])
        b(oak, [0, 0.271 * cos(a), 0.503 + 0.213 * sin(a)], [1.012, 0.065, 0.064], m)
    for x in [-0.47, 0.47]:
        rod(dark, (x - 0.028, 0, 0.467), (x + 0.028, 0, 0.467), 0.246, k=24)
    for x in [-0.395, 0.395]:
        line(
            bronze,
            [[x, 0.296, 0.039], [x, 0.302, 0.479]]
            + [[x, 0.3 * cos(a), 0.502 + 0.245 * sin(a)] for a in np.linspace(0, pi, 17)]
            + [[x, -0.304, 0.473], [x, -0.302, 0.036]],
            0.027,
        )
        for z in [0.087, 0.23, 0.386, 0.52]:
            orb(gold, [x, -0.322, z], [0.016] * 3)
    b(gold, [0, -0.317, 0.428], [0.141, 0.032, 0.18])
    orb(black, [0, -0.335, 0.413], [0.021, 0.009, 0.026])


def scales():
    lat(
        bronze,
        [0, 0, 0],
        [
            (0.154, 0),
            (0.166, 0.018),
            (0.089, 0.052),
            (0.041, 0.065),
            (0.021, 0.111),
            (0.022, 0.532),
            (0.052, 0.574),
            (0.022, 0.602),
            (0.025, 0.686),
            (0.003, 0.704),
        ],
    )
    rod(gold, [-0.412, 0, 0.583], [0.412, 0, 0.583], 0.019)
    for x in [-0.365, 0.365]:
        ring(gold, [x, 0, 0.572], 0.04, 0.007, (0, 1, 0))
        for a in np.arange(3) * 2 * pi / 3:
            rod(bronze, [x, 0, 0.55], [x + 0.151 * cos(a), 0.15 * sin(a), 0.184], 0.005)
        lat(
            gold,
            (x, 0, 0.121),
            [(0.001, 0), (0.091, 0.01), (0.152, 0.052), (0.151, 0.065), (0.001, 0.012)],
            flute=0.024,
        )


def lyre():
    lat(
        wood,
        [0, 0, 0.03],
        [(0.069, 0), (0.17, 0.061), (0.184, 0.151), (0.149, 0.239), (0.019, 0.24)],
        stretch=(1, 0.44),
    )
    for s in [-1, 1]:
        line(
            oak,
            [
                [s * x, 0, z]
                for x, z in [
                    (0.05, 0.04),
                    (0.17, 0.173),
                    (0.19, 0.276),
                    (0.186, 0.429),
                    (0.214, 0.621),
                    (0.24, 0.748),
                ]
            ],
            0.028,
        )
        orb(gold, [s * 0.24, 0, 0.75], [0.043] * 3)
    rod(dark, [-0.242, 0, 0.673], [0.242, 0, 0.673], 0.024)
    for x in np.linspace(-0.149, 0.149, 9):
        rod(gold, (x, -0.02, 0.673), (x * 0.61, -0.086, 0.131), 0.0028)
        orb(rope, (x, -0.023, 0.689), [0.012, 0.022, 0.022])


def horizon(dusk=False):
    # Stylized cut layers of distant ridgelines, each at a distinct depth.
    for j in range(5):
        y = 0.661 - j * 0.268
        c = (
            ["o936845", "oa45135", "o853935", "o5a3441", "o252f39"]
            if dusk
            else ["o81aeb2", "o6596a0", "o416e7a", "o295363", "o203c47"]
        )[j]
        row = []
        for x in np.linspace(-1.66, 1.66, 37):
            row.append(
                [x, y, 0.915 - 0.146 * j + 0.213 * cos(3.56 * x + j * 0.99) + R(-0.087, 0.091)]
            )
        sheet(c, [row, [[x, y, 0] for x, y, z in row]])
    orb("offb142" if dusk else "ofee8ba", [-0.282, 0.707, 1.251], [0.324, 0.324, 0.324])
    for x, z in [(-0.78, 1.577), (0.67, 1.286), (1.093, 1.713)]:
        for j in range(3):
            orb(
                "offdbb3" if dusk else "ofaefdd",
                [x + 0.16 * j, 0.63, z + 0.041 * j],
                [0.227, 0.089, 0.066 + 0.061 * j],
            )
    b("o2f5363", [0, 0, 0], [3.401, 1.347, 0.052])


def longtable():
    desk(True)


def fountain():
    well(True)


def garden():
    for x in [-1.55, -0.88, 1.552]:
        pot(x, 0.71, 0.002, True)
    for x in [-1.627, -1.234, 1.514]:
        pot(x, -0.749, 0.001)
    for x in [-0.684, 0.674]:
        b(rock, [x, 0.06, 0.219], [0.267, 0.485, 0.438])
    b(pale, [0, 0.06, 0.467], [1.979, 0.599, 0.074])


def urn():
    jar("p923d23", 1.35, (0, 0, 0), False)
    for side in [-1, 1]:
        line(
            bronze,
            [
                [side * x, 0, z]
                for x, z in [
                    (0.121, 0.702),
                    (0.21, 0.744),
                    (0.284, 0.713),
                    (0.311, 0.622),
                    (0.245, 0.431),
                ]
            ],
            0.021,
        )


def candle():
    lat(
        gold,
        (0, 0, 0),
        [
            (0.14, 0),
            (0.15, 0.016),
            (0.113, 0.036),
            (0.064, 0.053),
            (0.039, 0.081),
            (0.041, 0.126),
            (0.029, 0.202),
            (0.074, 0.208),
            (0.078, 0.226),
            (0.01, 0.229),
        ],
        40,
        flute=0.021,
    )
    rod(cream, [0, 0, 0.213], [0, 0, 0.483], 0.046, k=24)
    rod(dark, [0, 0, 0.481], [0.002, 0, 0.509], 0.003)
    lat("lffb34c", (0, 0, 0.493), [(0.008, 0), (0.024, 0.032), (0.003, 0.093)])


# These are catalogue examples, not historical attributions.
ITEMS = [
    (
        "desk",
        "写字机と巻物",
        "prop",
        "7c",
        "書斎",
        "机 文机 書記 羽根ペン desk scroll",
        "引き出しは固定",
        desk,
        "c9b697",
    ),
    (
        "jar",
        "青釉の水差し",
        "prop",
        "bible",
        "中庭",
        "器 陶器 水瓶 jug",
        "中の水は省略",
        jar,
        "c4906c",
    ),
    (
        "portal",
        "石造りの門",
        "place",
        "7c",
        "市街",
        "門扉 階段 街道 gate",
        "戸は閉じた状態",
        portal,
        "849895",
    ),
    (
        "traveler",
        "旅装の商人",
        "person",
        "medieval",
        "街道",
        "商人 外套 旅人 merchant",
        "歩行開始時の姿勢のみ",
        figure,
        "809496",
    ),
    (
        "lamp",
        "真鍮の手提げ灯",
        "prop",
        "7c",
        "書斎",
        "机上 灯 火 燈 ランタン lantern",
        "光源は固定",
        lamp,
        "554f46",
    ),
    (
        "boat",
        "一本帆の小舟",
        "prop",
        "bible",
        "港",
        "船 水辺 漁 boat sail",
        "船底と操舵具を簡略化",
        boat,
        "91a8b2",
    ),
    (
        "stall",
        "果物の露店",
        "place",
        "medieval",
        "市街",
        "屋台 天幕 果実 market",
        "売り手は含まない",
        stall,
        "c5a98d",
    ),
    (
        "reader",
        "本を読む",
        "act",
        "7c",
        "書斎",
        "机 読書 写本 read",
        "本は閉じた持ち姿勢",
        lambda: figure(blue, red, "read"),
        "b79169",
    ),
    (
        "bundles",
        "革綴じの本",
        "prop",
        "medieval",
        "書斎",
        "本 机 ひも 書物 books",
        "ページは分かれていない",
        bundles,
        "9aa8a4",
    ),
    (
        "pavilion",
        "瓦屋根の回廊",
        "place",
        "7c",
        "中庭",
        "列柱 柱 廊下 arcade",
        "一間分の展示模型",
        pavilion,
        "b49b83",
    ),
    (
        "chair",
        "木の肘なし椅子",
        "prop",
        "modern",
        "書斎",
        "席 椅子 机 腰掛け chair",
        "背もたれと布は固定",
        chair,
        "89a6a6",
    ),
    (
        "well",
        "つるべ井戸",
        "place",
        "bible",
        "中庭",
        "水 井戸 桶 well",
        "水面は静止",
        well,
        "c8bdb0",
    ),
    (
        "porter",
        "水差しを抱える",
        "act",
        "bible",
        "中庭",
        "運ぶ 水くみ 瓶 carry",
        "手指の接触は概略",
        lambda: figure("f918050", cream, "carry"),
        "b8c2be",
    ),
    (
        "fruit",
        "柑橘の盛り鉢",
        "prop",
        "modern",
        "広間",
        "机上 果物 皿 fruit",
        "果実は一組の固定形",
        fruit,
        "7d9d91",
    ),
    (
        "scales",
        "皿天秤",
        "prop",
        "7c",
        "市街",
        "量り 市場 天秤 机上 scales",
        "左右の皿は水平で固定",
        scales,
        "627470",
    ),
    (
        "shepherd",
        "杖を持つ牧人",
        "person",
        "bible",
        "街道",
        "羊 飼い 杖 shepherd",
        "杖は手と一体",
        lambda: figure(leather, "fdbb87b", "staff"),
        "c2b198",
    ),
    (
        "tent",
        "縞布の天幕",
        "place",
        "medieval",
        "街道",
        "野営 テント tent",
        "幕の内側を簡略化",
        tent,
        "a98a72",
    ),
    (
        "signal",
        "片手を振る",
        "act",
        "7c",
        "港",
        "合図 挨拶 wave",
        "手を上げた一瞬だけ",
        lambda: figure("f485d7c", cream, "wave"),
        "b4a688",
    ),
    (
        "table",
        "長い食卓",
        "prop",
        "7c",
        "広間",
        "机 卓 料理 dinner table",
        "食器は卓上に固定",
        longtable,
        "bcb8a5",
    ),
    (
        "chest",
        "金具付きの木箱",
        "prop",
        "medieval",
        "港",
        "荷物 宝箱 chest",
        "ふたは開かない",
        chest,
        "799597",
    ),
    (
        "guide",
        "街道の案内人",
        "person",
        "7c",
        "街道",
        "先導 人 杖 guide",
        "杖は固定",
        lambda: figure(blue, "fc8a572", "guide"),
        "ae896e",
    ),
    (
        "fountain",
        "石の噴水",
        "place",
        "modern",
        "中庭",
        "庭 水 しぶき fountain",
        "水は形だけで静止",
        fountain,
        "99acab",
    ),
    (
        "direction",
        "遠くを指す",
        "act",
        "medieval",
        "港",
        "案内 指す point",
        "腕の角度は固定",
        lambda: figure(red, "f375b55", "show"),
        "a69685",
    ),
    ("lyre", "木製の竪琴", "prop", "bible", "広間", "弦 楽器 lyre", "音声なし", lyre, "ae9678"),
    (
        "urn",
        "双耳の壺",
        "prop",
        "bible",
        "港",
        "壺 アンフォラ urn",
        "陶器の厚みは概略",
        urn,
        "a1afab",
    ),
    (
        "hills",
        "山並みと白い雲",
        "sky",
        "modern",
        "山地",
        "昼 雲 空 sky mountain",
        "重ね絵用の立体模型",
        horizon,
        "a6bdc2",
    ),
    (
        "sunset",
        "夕映えの稜線",
        "sky",
        "7c",
        "山地",
        "夕日 山 空 sunset",
        "夕色の固定模型",
        lambda: horizon(True),
        "d89b70",
    ),
    (
        "seller",
        "果物売り",
        "person",
        "medieval",
        "市街",
        "商い 果実 vendor",
        "器と手の接触は概略",
        lambda: figure("fc5924c", blue, "fruit"),
        "cdbfa7",
    ),
    (
        "garden",
        "木陰の長椅子",
        "place",
        "modern",
        "中庭",
        "公園 庭 椅子 木 garden",
        "枝葉は塊で表現",
        garden,
        "a7a38e",
    ),
    (
        "candle",
        "卓上の燭台",
        "prop",
        "7c",
        "書斎",
        "机 明かり ろうそく candle",
        "火は固定の形",
        candle,
        "484848",
    ),
]


def load(name="desk", root=None):
    from studio import load_mesh

    folder = Path(root) if root else Path(__file__).resolve().parent / "examples"
    return load_mesh(folder / name / "model.glb")


def ground(x, y):
    return 0.0


def build(directory, variants=1):
    from studio import load_mesh, camera

    for j in range(variants):
        for i, (key, ja, kind, world, region, tags, limit, draw, bg) in enumerate(ITEMS):
            name = key if not j else f"{key}-{j + 1:02d}"
            dst = Path(directory) / name
            dst.mkdir(exist_ok=True, parents=True)
            g.clear(637 + i)
            draw()
            dims, origin = g.pack(dst / "model.glb", j)
            v, _ = load(name, directory)
            p = v[:, :3]
            assert np.allclose(np.ptp(p, axis=0), dims, atol=1e-5) and abs(p[:, 2].min()) < 1e-5
            eye, look, t = camera(p)
            times = ["day", "dusk", "night"]
            if key in ("hills", "boat", "scales", "traveler", "well"):
                times = ["day", "dusk"]
            card = dict(
                version=1,
                name=name,
                kind=kind,
                ja=ja + (f" {j + 1:02d}" if j else ""),
                words=tags.split(),
                module="samples.py",
                call=f"load('{name}')",
                world=world,
                region=region,
                hours=times,
                size_m=dims.round(5).tolist(),
                views=[
                    dict(
                        eye=eye.round(5).tolist(),
                        look=look.round(5).tolist(),
                        lens=round(36 / t, 5),
                        hour="day",
                        says=ja,
                    )
                ],
                never=[limit],
                asset="model.glb",
                order=1 + i + j * len(ITEMS),
                backdrop=bg,
                **{"from": "Original procedural study, MIT"},
            )
            if kind in ("place", "prop") and key not in ("boat", "lyre"):
                card.update(
                    stand=[[0, -round(dims[1] / 2 + 0.541, 5), 0]], ground="ground(x,y) -> z"
                )
            if key in ("desk", "table", "chair", "well", "portal", "garden"):
                card["stand"].append([round(dims[0] / 2 + 0.532, 5), 0, 90])
            if key == "chair":
                card["seat"] = [
                    [0, 0, round(float((0.5235 - origin[2]) * (1 + 0.018 * j)), 5), 180]
                ]
            if key == "garden":
                card["seat"] = [
                    [0, 0.03, round(float((0.504 - origin[2]) * (1 + 0.018 * j)), 5), 180]
                ]
            if key == "jar":
                card["points"] = {
                    "取っ手": [
                        [
                            round(float((0.27 - origin[0]) * (1 + 0.007 * j)), 6),
                            0,
                            round(0.49 * (1 + 0.018 * j), 6),
                        ]
                    ]
                }
            file = "part.json" if i % 2 == 0 else name + ".part.json"
            (dst / file).write_text(
                json.dumps(card, ensure_ascii=False, indent=2) + "\n", encoding="utf8"
            )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("directory", nargs="?", default="examples")
    p.add_argument("--variants", type=int, default=1)
    args = p.parse_args()
    build(args.directory, args.variants)
