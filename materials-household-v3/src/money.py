"""Uninscribed silver, irregular flans and a leather drawstring bag."""

from shapes import *
from scipy.interpolate import PchipInterpolator
from scipy.special import expit


def effigy(x, y):
    # Invented, unnamed profile facing right. Height is expressed in mm.
    def oval(u, v, w, h, angle=0):
        a = (x - u) * cos(angle) + (y - v) * sin(angle)
        b = (y - v) * cos(angle) - (x - u) * sin(angle)
        return np.exp(-((a / w) ** 2 + (b / h) ** 2))

    edge = [
        [0.15, -0.694],
        [0.233, -0.642],
        [0.087, -0.521],
        [0.069, -0.354],
        [0.285, -0.354],
        [0.347, -0.306],
        [0.347, -0.23],
        [0.396, -0.178],
        [0.353, -0.153],
        [0.403, -0.124],
        [0.361, -0.05],
        [0.464, -0.029],
        [0.473, 0.009],
        [0.348, 0.175],
        [0.362, 0.269],
        [0.297, 0.421],
        [0.161, 0.499],
        [-0.022, 0.525],
        [-0.277, 0.418],
    ]
    d = np.full_like(x, 50.0)
    inside = np.zeros_like(x, bool)
    poly = edge + [
        [-0.394, 0.189],
        [-0.36, -0.11],
        [-0.224, -0.299],
        [-0.259, -0.436],
        [-0.509, -0.559],
        [-0.31, -0.635],
        edge[0],
    ]
    for (a, b), (c, e) in zip(poly, poly[1:]):
        u, v = c - a, e - b
        t = clip(((x - a) * u + (y - b) * v) / (u * u + v * v))
        d = np.minimum(d, (x - a - u * t) ** 2 + (y - b - v * t) ** 2)
        if abs(v) > 1.0e-6:
            inside ^= ((b > y) != (e > y)) & (x < a + (y - b) * u / v)
    body = expit(np.sqrt(d) * np.where(inside, 73, -73))
    z = (
        0.172
        + 0.151 * oval(-0.08, 0.19, 0.355, 0.416)
        + 0.125 * oval(0.185, -0.029, 0.151, 0.17)
    )
    z += 0.086 * oval(0.336, -0.012, 0.117, 0.059, -0.42) - 0.092 * oval(
        0.226, 0.107, 0.075, 0.056
    )
    z += 0.082 * oval(0.212, 0.185, 0.127, 0.026, 0.159) + 0.074 * oval(
        0.216, 0.104, 0.068, 0.024, -0.14
    )
    z -= 0.066 * oval(0.318, -0.156, 0.12, 0.013, 0.045) + 0.096 * oval(
        0.349, -0.037, 0.04, 0.021
    )
    z += 0.071 * oval(0.309, -0.252, 0.061, 0.069) + 0.086 * oval(
        -0.108, -0.52, 0.31, 0.035, 0.51
    )
    z = body * z
    z += 0.116 * oval(-0.071, 0.032, 0.073, 0.105, 0.48) - 0.102 * oval(
        -0.071, 0.032, 0.031, 0.064, 0.48
    )
    for row in range(3):
        for j, a in enumerate(
            np.linspace(0.48 + row * 0.24, 3.61 - row * 0.19, 14 - row * 3)
        ):
            rad = 0.473 - 0.077 * row + 0.02 * cos(7 * a)
            u, v = -0.073 + rad * cos(a), 0.128 + rad * sin(a)
            z += 0.185 * oval(u, v, 0.092, 0.063, a + 0.36) - 0.113 * oval(
                u, v, 0.043, 0.025, a + 0.17
            )
    z += 0.068 * oval(0.066, 0.383, 0.321, 0.038, -0.21)
    return z


def coin(s, i, single=False):
    name = s.name = f"Silver_{i + 1:02}"
    rng = s.r
    phi = rng.uniform(0, 2 * pi, 5)
    R = rng.uniform(12.344, 12.647)
    n, h = (208, 101) if single else (138, 52)

    def radius(a):
        return R * (
            1
            + 0.0092 * sin(3 * a + phi[0])
            + 0.006 * cos(7 * a + phi[1])
            + 0.0047 * sin(16 * a + phi[2])
            + 0.0032 * sin(21 * a + phi[3])
        )

    a, r = np.meshgrid(lin(0, pi * 2, n), lin(0.00013, 1, h))
    x, y = r * cos(a), r * sin(a)
    z = effigy(x + 0.039 * cos(phi[0]), y + 0.039 * sin(phi[1]))
    z += 0.117 * np.exp(-(((r - 0.818) / 0.014) ** 2))
    z += 0.172 * np.exp(-(((r - 0.881) / 0.029) ** 2)) * clip(0.31 + 0.69 * cos(42 * a))
    z += 0.016 * sin(23 * x + phi[4]) * sin(22 * y) + 0.01 * cos(31 * a) * r * r
    z = 2.398 + 0.602 * (z - z.min()) / np.ptp(z)
    z -= 0.071 * clip((r - 0.94) / 0.06)
    color = V([0.873, 0.88, 0.838]) * rng.uniform(0.812, 1.0)
    patina = clip((z - 2.432) * 2.09)
    c = col(color * 0.187, color * 1.017, patina)
    c *= (
        1
        - 0.45
        * clip(
            0.21
            + 0.52 * cos(13 * x + 11 * y + phi[1]) * sin(7 * y + 16 * x)
            + 0.367 * cos(23 * x + 13 * y)
        )[..., None]
    )
    p = xyz(x * radius(a), y * radius(a), z)
    s.grid(SILVER, p, p[..., 0], p[..., 1], c)
    # In the radial chart the outward direction runs down the rows.
    v, f = s.groups[name, SILVER][-1]
    v[:, 3:6] *= -1
    s.groups[name, SILVER][-1] = (v, f[:, ::-1])
    a, t = np.meshgrid(lin(0, pi * 2, n), [0, 0.068, 0.239, 0.71, 0.923, 1])
    rr = radius(a) * (0.996 + 0.004 * clip(11 * t) * clip(13 * (1 - t))) / 0.996
    # Preserve both rims and a non-circular hammered edge.
    rr = np.minimum(rr, 12.996)
    P = xyz(rr * cos(a), rr * sin(a), z[-1] * t)
    s.grid(SILVER, P, a * R, t * 2.5, color * (0.428 + 0.38 * sin(t * pi))[..., None])
    a, r = np.meshgrid(lin(0, pi * 2, n), lin(0.00013, 1, 11))
    q = xyz(
        r * radius(a) * cos(a),
        r * radius(a) * sin(a),
        0.097 * (sin(pi * r) ** 2) * (0.545 + 0.454 * cos(a * 7)),
    )
    q[-1, :, 2] = 0
    q[0, :, 2] = 0
    s.grid(SILVER, q, q[..., 0], q[..., 1], color * 0.64)
    return name


def purse(s):
    name = s.name = "Pouch"
    keys = np.array(
        [
            [0, 0.6],
            [0.004, 29],
            [0.021, 38],
            [0.081, 48],
            [0.218, 54],
            [0.414, 52],
            [0.54, 45],
            [0.692, 28],
            [0.757, 20],
            [0.804, 19.7],
            [0.871, 24],
            [0.942, 34],
            [1.0, 37.6],
        ]
    )
    shape = PchipInterpolator(keys[:, 0], keys[:, 1])

    def surface(a, t):
        fold = (
            a
            + 0.155 * sin(4.83 * t + 3 * a)
            + 0.071 * sin(7 * t + a)
            + 0.067 * cos(2 * a)
        )
        f = (
            0.63 * cos(8 * fold)
            + 0.318 * cos(13 * fold + 0.7)
            + 0.135 * sin(21 * fold + t)
        )
        gathers = 0.036 + 0.196 * clip((t - 0.118) * 1.88) + 0.079 * clip(8 * t - 7)
        f += 0.29 * cos(3 * a - 4 * t) + 0.224 * sin(7 * a + t * 18)
        weight = clip(1.23 - 7.47 * np.exp(-(((t - 0.782) / 0.039) ** 2)))
        r = shape(t) * (1 + gathers * weight * f + 0.024 * sin(3 * a))
        z = 131 * t + (5.8 * sin(4 * a + t) + 3.78 * sin(7 * a + 0.7)) * t**8
        z += 1.8 * sin(6 * a + 8 * t) * sin(t * pi) * cos(1.5 * pi * t)
        r += (
            1.58
            * sin(48 * t + cos(4 * a) * 2.741)
            * np.exp(-(((t - 0.196) / 0.158) ** 2))
        )
        return xyz(
            r * cos(a) - 2.45 * sin(5 * t), 0.726 * r * sin(a) + 0.81 * cos(9 * t), z
        )

    a, t = np.meshgrid(lin(0, 2 * pi, 178), np.r_[0, 0.004, 0.008, lin(0.011, 1, 104)])
    p = surface(a, t)
    tint = V([0.234, 0.067, 0.019])
    c = (
        tint
        * (
            0.88
            + 0.25 * cos(8 * a + 1.3 * t)
            + 0.12 * sin(12 * t + 4 * a)
            + 0.081 * sin(16 * a + 2.54 * t)
        )[..., None]
    )
    s.grid(SOFT, p, a * 41, t * 131, c)
    v = V([1.0, 0.956, 0.927, 0.834, 0.757])[:, None]
    a = a[:5]
    q = surface(a, v)
    q[1:, :, :2] *= 0.909
    q[0] = p[-1]
    s.grid(SOFT, q, a * 32, v * 131, tint * 0.45)
    s.cord(p[-1], 1.24, V([0.351, 0.132, 0.048]), SOFT, 8, cap=False)
    for side in (-1, 1):
        t = lin(0.038, 0.974, 126)
        a = np.full_like(t, pi if side < 0 else 0)
        b = surface(a, t)
        s.cord(b, 1.23, tint * 0.48, SOFT, 9)
        for j in range(2, 124, 4):
            s.cord(b[j : j + 3] + side * X * 1.15, 0.378, oak, LINEN, 5)
    a = lin(0, 4.02 * pi, 117) - 1.53
    s.cord(
        xyz(24.5 * cos(a) + 1.64, 17.92 * sin(a) + 0.59, 99.7 + (a + 1.53) * 0.496),
        2.03,
        wood * 1.61,
        SOFT,
        11,
    )
    for j in (-1, 1):
        a = lin(0, pi, 45)
        s.cord(
            xyz(1 + j * 21 * sin(a), -18.6 - 12 * sin(a), 102 + 7 * sin(2 * a)),
            1.62,
            oak,
            SOFT,
            10,
        )
        t = lin(0, 1, 31)
        s.cord(
            xyz(
                1 + j * (8 * t + 5 * sin(5 * t)),
                -18 - 33 * t,
                101 - 47 * t + 3 * sin(pi * t),
            ),
            1.46,
            wood,
            SOFT,
            10,
        )
    s.ball([1, -18, 102], [6, 5.53, 5.61], wood, SOFT, 25)
    s.place(name, [-82, 49, 0], 0.263)


def money(kind, seed=17):
    s = Shape(55, seed=seed)
    if kind == "silver":
        coin(s, 0, True)
        return s
    purse(s)
    pts = []
    if kind == "scatter":
        while len(pts) < 30:
            x, y = s.r.uniform([-168, -114], [171, 91])
            if ((x + 82) / 76) ** 2 + ((y - 49) / 65) ** 2 < 1:
                continue
            if min([np.hypot(x - a, y - b) for a, b, _ in pts] + [1000]) >= 26.4:
                pts.append((x, y, 0))
    else:
        for x, y, count in [
            (55, 16, 7),
            (25, 9, 5),
            (45, -17, 4),
            (70, -7, 4),
            (39, 40, 3),
            (81, 27, 2),
            (12, -16, 2),
            (-10, 21, 1),
            (91, -32, 1),
            (4, -49, 1),
        ]:
            for j in range(count):
                a, b = s.r.uniform(-1.8, 1.8, 2)
                if j and np.hypot(x + a - pts[-1][0], y + b - pts[-1][1]) > 3.5:
                    a, b = 0, 0
                pts.append([x + a, y + b, 3 * j])
        # Move entire stacks apart if their irregular edges would intersect.
        for i, (x, y, z) in enumerate(pts):
            if z:
                continue
            j = i + 1
            while j < len(pts) and pts[j][2]:
                j += 1
            while any(
                v[2] == w[2] and np.linalg.norm(V(v)[:2] - V(w)[:2]) < 26.16
                for v in pts[i:j]
                for w in pts[:i]
            ):
                for v in pts[i:j]:
                    v[0] += (x - 49) * 0.051
                    v[1] += (y - 11) * 0.051
    for i, p in enumerate(pts):
        s.place(coin(s, i), p, s.r.uniform(-pi, pi))
    s.details["coins"] = len(pts)
    return s
