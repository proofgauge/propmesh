"""Generate a small animated set. Coordinates are in metres, Z up."""

import math
from functools import lru_cache

import numpy as np
from numpy import cos, pi, sin

V = np.asarray
Z = V([0, 0, 1.0])


def unit(x):
    return x / np.maximum(np.linalg.norm(x, axis=-1, keepdims=True), 1e-8)


@lru_cache(None)
def faces(n, m):
    p = np.arange(n * m).reshape(n, m)[:-1, :-1].reshape(-1, 1)
    return np.vstack([p + [0, 1, m], p + [1, m + 1, m]])


def rgb(c):
    return list(bytes.fromhex(c)) if isinstance(c, str) else c


class Mesh:
    def __init__(self):
        self.parts = []

    def add(self, p, f, c, k=1):
        self.parts.append(
            (
                V(p).reshape(-1, 3),
                V(f),
                np.broadcast_to(rgb(c), (len(f), 3)),
                np.full(len(f), k, "i"),
            )
        )

    def grid(self, p, c, k=1):
        self.add(p, faces(*p.shape[:2]), c, k)

    def tube(self, points, r, c, k=1, n=9, ripple=0):
        p = V(points, float)
        d = np.diff(p, axis=0)
        a = unit(np.vstack([d[0], d[:-1] + d[1:], d[-1]]))
        x = unit(np.cross(a, np.eye(3)[np.argmin(abs(a).max(0))]))
        y = np.cross(a, x)
        u = np.linspace(0, 2 * pi, n + 1)
        s = np.broadcast_to(V(r), (len(p),))[:, None] * (
            1 + ripple * cos(11 * u + 0.3 * np.arange(len(p))[:, None])
        )
        self.grid(
            p[:, None]
            + x[:, None] * (s * cos(u))[..., None]
            + y[:, None] * (s * sin(u))[..., None],
            c,
            k,
        )

    def oval(self, p, r, c, k=1, n=12):
        u, v = np.meshgrid(np.linspace(0, 2 * pi, n + 1), np.linspace(-pi / 2, pi / 2, n // 2 + 1))
        self.grid(np.stack([cos(v) * cos(u), cos(v) * sin(u), sin(v)], -1) * r + p, c, k)

    def arrays(self, delta=0):
        off = 0
        vs = []
        fs = []
        cs = []
        ks = []
        for p, f, c, k in self.parts:
            vs.append(p)
            fs.append(f + off)
            cs.append(c)
            ks.append(k)
            off += len(p)
        return np.vstack(vs) + delta, np.vstack(fs), np.vstack(cs), np.concatenate(ks)


def joint(a, b, pole, length):
    d = unit(b - a)
    u = unit(pole - np.dot(d, pole) * d)
    return (a + b) * 0.5 + u * math.sqrt(max(0.0001, length**2 - ((a - b) ** 2).sum() / 4))


def cloth(g, points, c, rad, sz, k=1):
    for a, b in zip(points, points[1:], strict=False):
        g.tube(
            [a, a * 0.8 + b * 0.2, a * 0.15 + b * 0.85, b],
            [rad * 0.78, rad, rad * sz, rad * sz * 0.85],
            c,
            k,
            14,
            0.098,
        )
        g.oval(b, rad * sz * 0.91, c, k)


def actor(spec, t):
    """Tags 1 body, 2 head, 3 hands, 4 primary object, 5 secondary contour."""
    g = Mesh()
    job = spec["motion"]
    arch = job == "draw"
    row = job == "row"
    hike = job == "climb"
    if not (row or arch or hike):
        raise ValueError(job)
    coat = spec["cloak"]
    dark = "21171c"
    gold = "efaa59"
    leather = "4f261b"
    skin = "be7349"
    a = t * 2 * pi / (2.6 if row else 1.55)
    step = sin(a)
    stride = 0.245
    advance = a * stride * 2 / pi if hike else t * 0.20 if row else 0
    bend = 0.5 - 0.5 * cos(min(1, t / 5.7) * pi)
    rock = sin(a) * 0.21 if row else 0
    base = V([advance, 0, 0.98 - (0.034 * step**2 if hike else 0.017 if arch else 0.28)])
    shoulder = base + [
        0.10 + rock if row else 0.072 if hike else -0.026 * bend,
        0,
        0.47 + 0.005 * sin(3 * t),
    ]
    head = shoulder + [0.052 if not arch else 0.042, 0, 0.167 + 0.006 * sin(t * 1.9)]
    for side in (-1, 1):
        hip = base + [0, side * 0.09, 0]
        if hike:
            u = (a / (2 * pi) + (0.5 if side < 0 else 0)) % 1
            v = min(1, u * 2)
            foot = V(
                [
                    4
                    * stride
                    * (
                        math.floor(a / (2 * pi) + (0.5 if side < 0 else 0))
                        - (0.5 if side < 0 else 0)
                        + 0.75
                        - (1 - v * v * (3 - 2 * v))
                    ),
                    side * 0.09,
                    0.098 + 0.13 * sin(pi * v) ** 2,
                ]
            )
        else:
            foot = V(
                [
                    advance + (side * 0.275 if arch else 0.43 + 0.061 * side),
                    0.09 * side,
                    0.098 if arch else 0.165,
                ]
            )
        if not row:
            g.oval([foot[0] + 0.024, foot[1], 0.001], [0.185, 0.08, 0.003], "020002", 5)
        ankle = foot
        knee = joint(hip, ankle, V([1, 0, 0]), 0.457)
        cloth(g, [hip, knee, ankle], dark, 0.091, 0.81)
        g.oval(foot + [0.052, 0, -0.043], [0.14, 0.062, 0.056], dark)
    # Tunic, hem, leather sash, hood and nose silhouette.
    g.tube(
        [base - [0, 0, 0.304], base - [0, 0, 0.276], base, shoulder, head],
        [0.241, 0.239, 0.15, 0.199, 0.105],
        coat,
        1,
        24,
        0.088,
    )
    for z, w in ((0.026, 0.026), (0.09, 0.011), (-0.265, 0.009)):
        o = base + [0, 0, z]
        g.tube(
            [o - Z * w, o + Z * w], 0.179 if z > 0 else 0.238, leather if w > 0.015 else gold, 1, 19
        )
    g.oval(shoulder - [0, 0, 0.048], [0.17, 0.267, 0.14], coat)
    g.oval(head, [0.109, 0.096, 0.138], skin, 2, 20)
    g.oval(head + [0.099, 0, -0.004], [0.031, 0.022, 0.027], skin, 2)
    g.oval(head + [0.076, 0, -0.083], [0.061, 0.081, 0.071], dark, 2)
    for side in (-1, 1):
        g.tube(
            [head + [0.052, side * 0.083, 0.042], head + [0.1, side * 0.043, 0.016]], 0.012, dark, 2
        )
        g.oval(head + [0.082, side * 0.059, 0.004], [0.007, 0.01, 0.007], dark, 2)
    g.oval(head + [-0.036, 0, 0.062], [0.145, 0.123, 0.107], dark, 2, 18)
    g.oval(head + [-0.087, 0, -0.028], [0.098, 0.126, 0.161], dark, 2, 17)
    if row:
        p = head + [0, 0, 0.094]
        g.tube([p - 0.009 * Z, p, p + 0.125 * Z], [0.268, 0.276, 0.009], "ae6230", 2, 26)
    else:
        p = head + [-0.031, 0, 0.086]
        g.tube([p - 0.041 * Z, p + 0.026 * Z], [0.154, 0.135], coat, 2, 22, 0.028)
        g.tube([p - 0.046 * Z, p - 0.039 * Z], 0.156, gold, 2, 24)
    g.oval(shoulder + [0.01, 0, 0.042], [0.165, 0.181, 0.083], coat)
    # Travelling cloak in the wind.
    if not row:
        u, v = np.meshgrid(np.linspace(0, 1, 21), np.linspace(-1, 1, 17))
        if hike:
            p = (
                np.stack(
                    [
                        -0.085
                        - u**1.13
                        * (
                            0.515
                            + 0.36 * cos(1.97 * v)
                            + 0.10 * v
                            + 0.044 * sin(3 * t - 4 * u + v * 4)
                        )
                        - 0.12 * sin(u * 5 + v),
                        v * (0.18 + 0.26 * u) + 0.045 * cos(v * 13 + 3 * u - t),
                        -0.04
                        - u * (0.885 + 0.17 * sin(2 * v))
                        + 0.12 * u * sin(8 * u - 4 * t + 3 * v)
                        + 0.045 * sin(9 * v + u * 3) * u,
                    ],
                    -1,
                )
                + shoulder
            )
            g.grid(p, coat, 5)
            g.grid(p[:, -3:-1] - [0.006, 0.004, 0.005], gold, 5)
        p = (
            np.stack(
                [
                    -0.13 - u * (0.71 + 0.06 * v),
                    -0.032 + 0.054 * sin(9 * u - 4 * t + v),
                    0.105
                    - 0.18 * u
                    + 0.054 * sin(10 * u - 3 * t)
                    + (0.046 + 0.026 * u) * v
                    + 0.075 * u * sin(3 * t + u * 4),
                ],
                -1,
            )
            + shoulder
        )
        g.grid(p, "ee6735", 5)
    if row:
        start = base + [0.239 + 0.114 * sin(a), -0.058, 0.448 + 0.053 * sin(a)]
        end = base + [1.10 - 0.68 * cos(a), -0.91, -0.63 + 0.174 * sin(a)]
        g.tube([start, end], 0.022, "91522b", 4)
        g.tube(
            [start * 0.23 + end * 0.77, end, end + [0.01, 0, -0.011]],
            [0.035, 0.089, 0.008],
            leather,
            4,
            7,
        )
        hands = [start * 0.74 + end * 0.26, start]
    elif arch:
        left = shoulder + [0.615, 0.028, 0.071 + 0.063 * bend]
        right = shoulder + [0.335 - 0.336 * bend, -0.168, 0.024 + 0.081 * bend]
        hands = [right, left]
        u = np.linspace(-1, 1, 39)
        p = left + np.stack(
            [
                (-0.173 - 0.126 * bend) * (1 - cos(u * pi * 0.74)) + 0.067 * u**8,
                0 * u,
                0.75 * u * (1 - 0.09 * bend),
            ],
            -1,
        )
        g.tube(p, 0.011 + 0.013 * (1 - abs(u)), "9c4724", 4, 8)
        g.tube([p[0], right, p[-1]], 0.0044, "58371f", 4, 5)
        tip = right + unit(left - right) * 0.874
        g.tube([right, tip], 0.007, "54341f", 4, 6)
        g.tube([tip - 0.067 * unit(tip - right), tip], [0.022, 0.001], dark, 4)
        for s in (-1, 1):
            g.tube(
                [right + [0.018, 0, s * 0.017], right + [0.127, 0.021, s * 0.007]],
                [0.013, 0.005],
                gold,
                4,
            )
        g.tube(
            [base + [-0.23, -0.092, -0.046], shoulder + [-0.206, -0.143, 0.033]],
            [0.062, 0.089],
            leather,
            5,
        )
        for j in range(6):
            p = shoulder + [-0.21, -0.175 + j * 0.019, 0]
            q = p + [-0.082 - j * 0.012, 0, 0.27 + 0.09 * cos(j)]
            g.tube([p, q], 0.007, dark, 5, 5)
            g.tube([q - 0.095 * Z, q], [0.014, 0.024], gold, 5, 5)
    else:
        phi = (a / (2 * pi) + 0.15) % 1
        v = min(1, phi * 2)
        foot = V(
            [
                4
                * stride
                * (math.floor(a / (2 * pi) + 0.15) + 0.75 - (1 - v * v * (3 - 2 * v)) - 0.15)
                + 0.42,
                -0.285,
                0.13 * sin(pi * v) ** 2,
            ]
        )
        right = base + [
            0.389 + (foot[0] - advance - 0.42) * 0.5,
            -0.28,
            0.214 + 0.065 * sin(a + 0.8),
        ]
        hands = [right, base + [0.05 - 0.292 * sin(a), 0.238, -0.074]]
        g.tube(
            [foot, right, right + 0.436 * unit(right - foot)], [0.015, 0.021, 0.018], "6a3e26", 4, 8
        )
        g.oval(right + 0.436 * unit(right - foot), [0.023, 0.023, 0.036], gold, 4)
        g.oval(shoulder + [-0.236, 0, -0.124], [0.137, 0.213, 0.253], leather)
        g.oval(shoulder + [-0.244, -0.263, 0.035], [0.096, 0.018, 0.096], leather)
        g.tube(
            [shoulder + [-0.244, -0.267, 0.035], shoulder + [-0.244, 0.267, 0.035]],
            0.096,
            "85603d",
            1,
            13,
        )
    for s, h in zip((-1, 1), hands, strict=True):
        root = shoulder + [0, s * (0.135 if arch else 0.173), 0]
        elbow = joint(
            root, h, V([-1.23, -0.77, -0.39]) if arch and s < 0 else V([-0.53, s * 0.43, -1]), 0.333
        )
        cloth(g, [root, elbow], coat, 0.093, 0.78)
        wrist = 0.81 * h + 0.19 * elbow
        cloth(g, [elbow, wrist], leather, 0.066, 0.65)
        g.tube([wrist * 0.82 + elbow * 0.18, wrist], 0.059, gold, 1)
        g.tube([wrist, h], 0.043, skin, 3)
        g.oval(h, [0.055, 0.046, 0.062], skin, 3)
        g.oval(h + [-0.023, -0.028, 0.017], [0.032, 0.026, 0.04], skin, 3)
    if row:
        u, v = np.meshgrid(np.linspace(-1, 1, 47), np.linspace(0, pi, 13))
        hull = np.stack(
            [
                2.28 * u,
                0.468 * (1 - abs(u) ** 2.1) * cos(v),
                0.34 + 0.49 * u**4 - 0.43 * sin(v) * (1 - abs(u) ** 4),
            ],
            -1,
        ) + [advance, 0, 0]
        g.grid(hull, "482715", 5)
        for j in (0, 12):
            g.tube(hull[j], 0.033, "915731", 5)
            g.tube(hull[j] - Z * 0.086, 0.013, gold, 5, 6)
        g.tube([[advance, -0.32, 0.47], [advance, 0.32, 0.47]], 0.163, leather, 5)
        for x in (-0.85, 0, 0.9):
            g.tube([[advance + x, -0.392, 0.32], [advance + x, 0.392, 0.32]], 0.047, "823b21", 5)
    return g, V([advance, 0, 1.0])


def place(spec):
    g = Mesh()
    rng = np.random.default_rng(spec["seed"])
    forest = spec["setting"] == "wood"
    water = spec["setting"] == "lake"
    if spec["setting"] not in ("wood", "pass", "lake"):
        raise ValueError("setting")
    if not water:
        xs = np.linspace(-13, 15, 120)
        s, u = np.meshgrid(xs, [-0.98, -0.68, -0.47, 0.46, 0.89, 1.18])
        j = rng.uniform(-0.1, 0.1, s.shape)
        h = -(np.maximum(abs(u) - 0.48, 0) ** 1.25) * (1 + 0.24 * sin(s * 5)) + j * (abs(u) > 0.5)
        g.grid(np.stack([s, u, h], -1), "271d1d", 5)
        for row in (0, -1):
            edge = np.stack([s[row], u[row], h[row]], -1)
            g.grid(np.stack([edge, edge * [1, 0.82, 0] - [0, 0, 5]]), "14101a", 5)
        for _ in range(158):
            x = rng.uniform(-6, 12)
            y = rng.choice([-0.798, 0.84]) + rng.uniform(-0.16, 0.16)
            r = rng.uniform(0.08, 0.352)
            g.oval(
                [x, y, -0.23],
                [r * 1.24, r, r * 0.866],
                rng.choice(["442e21", "311f1c", "21181a"]),
                5,
                7,
            )
        pts = []
        fs = []
        for _ in range(430):
            x = rng.uniform(-5, 11)
            y = rng.choice([-1, 1]) * rng.uniform(0.55, 0.78)
            for _ in range(5):
                h = rng.uniform(0.08, 0.42)
                p = [x + rng.uniform(-0.12, 0.12), y, -0.114]
                k = len(pts)
                pts.extend(
                    [p, V(p) + [0.016, 0.011, 0], V(p) + [rng.uniform(-0.3, 0.15), 0.031, h]]
                )
                fs.append([k, k + 1, k + 2])
        g.add(pts, fs, "3b3023", 5)
    # Conifer silhouettes in two planes. Vary the gaps by location.
    for _ in range(48 if forest else 19):
        x = rng.uniform(-26, 24)
        y = rng.uniform(6, 21)
        tall = rng.uniform(2, 11) if forest else rng.uniform(1, 6)
        h0 = -rng.uniform(1.2, 4)
        if abs(x) < 6:
            tall *= 0.4
        if water:
            h0 = 0
            tall *= 0.35
            if abs(x) < 7:
                continue
            g.oval([x, y, -0.08], [1.76, 0.97, 0.27], [46, 46, 46], 7)
        c = [min(53, 2 + y * 1.67)] * 3
        orig = V([x, y, h0])
        g.tube([orig, orig + Z * tall], [0.105, 0.006], c, 7, 6)
        pts = []
        fs = []
        for _ in range(74):
            b = rng.uniform(0.27, 0.97)
            a = rng.uniform(-pi, pi)
            d = V([cos(a), sin(a), 0]) * tall * (1 - b) * 0.25 * rng.uniform(0.6, 1.33)
            p = orig + Z * b * tall
            k = len(pts)
            pts.extend(
                [
                    p - 0.026 * Z * tall,
                    p + 0.054 * Z * tall,
                    p + d - Z * np.linalg.norm(d) * 0.62,
                    p + d * 0.64 - Z * np.linalg.norm(d) * 0.72,
                ]
            )
            fs.extend([[k, k + 1, k + 2], [k, k + 3, k + 2]])
        g.add(pts, fs, c, 7)
    return g
