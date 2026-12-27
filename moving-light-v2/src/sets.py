"""Procedural test sets. Coordinates in metres with Z up."""

from forms import *
import math

MATS.update(
    {
        "Skin": (None, 1, 0.72, 0),
        "Face": (None, 1, 0.74, 0),
        "Finger": (None, 1, 0.67, 0),
        "Parchment": ("stucco", 0.34, 0.76, 0),
        "Ink": (None, 1, 0.6, 0),
        "Sea": (None, 1, 0.132, 0),
        "Mountain": (None, 1, 0.9, 0),
        "Fire": (None, 1, 0.6, 0),
        "City": (None, 1, 0.75, 0),
        "Eye": (None, 1, 0.24, 0),
        "Foliage": (None, 1, 0.96, 0),
        "Gold": ("stucco", 0.135, 0.32, 0.65),
    }
)


def oval(name, mat, c, r, col, rot=0, k=16):
    t = np.linspace(-pi / 2 + 0.002, pi / 2 - 0.002, k)
    lathe(
        name,
        mat,
        c,
        list(zip(np.cos(t) * r[0], np.sin(t) * r[2])),
        col,
        k * 2,
        rot,
        stretch=(1, r[1] / r[0]),
    )


def shape(name, mat, p, col=1.0):
    h, w = p.shape[:2]
    v, u = np.indices((h, w))
    add(name, mat, p, grid(h, w), np.stack([u / (w - 1), v / (h - 1)], 2), col)


def tree(p, h, slender=False):
    name = "Cypress" if slender else "Orchard"
    p = V(p)
    pole(name, "Timber", p, p + [0, 0, h * 0.84], h * 0.027, 0.43, 10, h * 0.01)
    for i in range(17 if slender else 9):
        a = i * 2.4
        z = 0.19 + 0.75 * i / 17 if slender else R(0.48, 0.89)
        r = (0.056 * (1.18 - z) + 0.013 if slender else R(0.13, 0.265)) * h
        b = p + V([r * cos(a), r * sin(a), z * h])
        pole(
            name, "Timber", p + [0, 0, h * (z - 0.29)], b, h * 0.009, 0.42, 8, h * 0.004
        )
        for j in range(4):
            q = b + R(-0.6, 0.6, 3) * r
            col = V([0.042, 0.084, 0.031] if slender else [0.117, 0.164, 0.064]) * R(
                0.62, 1.51
            )
            dot = 0.046 if slender else 0.104
            a1 = np.linspace(-pi / 2 + 0.002, pi / 2 - 0.002, 8)[:, None]
            b1 = np.linspace(0, 2 * pi, 13)[None, :]
            unit = np.stack(
                np.broadcast_arrays(
                    np.cos(a1) * np.cos(b1), np.cos(a1) * np.sin(b1), np.sin(a1)
                ),
                axis=2,
            )
            points = q + unit * h * dot * [1, 1, 2.1 if slender else 0.92] * R(
                0.74, 1.3, unit.shape[:2] + (1,)
            )
            shape(
                name,
                "Foliage",
                points,
                col * R(0.72, 1.21, points.shape).reshape(-1, 3),
            )


def archway(x, y, r, h, angle=0):
    for s in [-1, 1]:
        q = spin(angle) @ [(r + 0.186) * s, 0, 0] + [x, y, 0]
        column("Arcade", *q[:2], 0.204, h, fluted=True)
    arch("Arcade", x, y, h, r, 0.51, 0.386, angle, fill=True)
    block("Arcade", "Lime", (x, y, h + r + 0.56), (2 * r + 0.84, 0.69, 0.15), 1, angle)


def house(x, y, h, w):
    w2 = w * R(0.79, 1.06)
    col = V([0.662, 0.54, 0.39]) * R(0.58, 1.09)
    slab(
        "Houses",
        x,
        y,
        h - max(w * 1.8, h + 1.0),
        w,
        w2,
        max(w * 1.8, h + 1.0),
        "City",
        col,
    )
    slab("Houses", x, y, h, w + 0.15, w2 + 0.15, 0.18, "City", col * 0.75)
    for dx in [-0.23, 0.23]:
        slab(
            "Houses",
            x + w * dx,
            y - w2 * 0.5,
            h - 0.359 * w,
            w * 0.112,
            0.06,
            w * 0.182,
            "City",
            col * 0.115,
        )


def tower(x, y, h, w):
    slab("Keep", x, y, h - 4 * w, w * 1.54, w * 1.54, 3.94 * w, "Lime", 1.02)
    slab(
        "Keep",
        x,
        y,
        h - 0.22 * w,
        w * 1.69,
        w * 1.69,
        0.26 * w,
        "City",
        [0.45, 0.298, 0.137],
    )
    for a in range(4):
        for i in range(-1, 2):
            q = spin(a * pi * 0.5) @ [i * 0.565 * w, 0.731 * w, 0] + [x, y, h]
            slab("Keep", *q, 0.29 * w, 0.254 * w, 0.302 * w, "Lime", 0.78)


def ridges(x, y, scale=1):
    for i in range(3):
        u = np.linspace(-1, 1, 550)[None, :]
        v = np.linspace(0, 1, 43)[:, None]
        z = (
            2.6
            + 2.4 * i
            + 2.3 * np.sin(u * 11 + i * 2 + v * 0.47)
            + 2.64 * np.cos(u * 17 - 1.52 * i + v * 3)
        )
        for k in range(6):
            z += (
                np.sin(u * 21 * (2**k) + v * k * 2 + R(0, 6)) * 0.756
                + np.sin(v * 17 * (2**k) + u * 15) * 0.49
            ) * 0.727**k
        p = np.stack(
            np.broadcast_arrays(
                x + u * 135 * scale,
                y + (i + v) * 18 * scale,
                z * scale - 14 * scale * (1 - v) ** 2,
            ),
            2,
        )
        shape("Ridges", "Mountain", p, [0.174, 0.17, 0.118])


def bay():
    # Curved wavelets and a bent headland. Corrugations alter reflected highlights.
    u = np.linspace(-326, 345, 661)[None, :]
    v = np.linspace(-284, 329, 514)[:, None]
    z = (
        0.039 * np.sin(1.39 * v + 0.082 * u)
        + 0.041 * np.cos(0.22 * u + 2.09 * v)
        + 0.021 * np.sin(2.3 * u - v)
        + 0.018 * np.cos(u * 2.6 + 1.17 * v)
    )
    shape(
        "Sea", "Sea", np.stack(np.broadcast_arrays(u, v, z), 2), [0.031, 0.177, 0.202]
    )

    def shore(x):
        return (
            57
            + 41 * np.sin(x * 0.021)
            + 18 * np.sin(0.071 * x + 0.49)
            + 9 * np.cos(x * 0.117)
        )

    def terrain_z(x, y):
        d = np.clip((y - shore(x)) / 150, 0, 1)
        return (
            d
            * (
                42
                + 21 * np.sin(x * 0.031 + y * 0.013)
                + 8 * np.cos(y * 0.096 + 0.024 * x)
                + 6 * np.sin(x * 0.126 - 0.086 * y)
            )
            + 1.84
        )

    u = np.linspace(-400, 399, 620)[None, :]
    v = np.linspace(-0.03, 1, 165)[:, None]
    y = shore(u) + v * 198
    h = terrain_z(u, y) - np.clip(-v * 190, 0, 12) + R(-0.46, 0.46, y.shape)
    for i in range(6):
        m = 2**i
        h += (
            np.clip(v * 4, 0, 1)
            * 0.625**i
            * (
                2.91 * np.sin((u * 0.16 + y * 0.26) * m + 1.19)
                + 1.67 * np.cos((u * 0.61 - y * 0.29) * m + 0.52)
            )
        )
    tint = np.clip(
        0.68
        + 0.16 * np.cos(u * 0.14 + v * 4)
        + 0.13 * np.sin(u * 0.05 + v * 27)
        + R(-0.051, 0.052, y.shape),
        0.21,
        1.23,
    )
    hue = V([0.178, 0.232, 0.076])[None, None, :] + [0.267, 0.083, 0.044] * np.clip(
        h[:, :, None] / 43, 0, 1
    )
    shape(
        "Coast",
        "Mountain",
        np.stack(np.broadcast_arrays(u, y, h), 2),
        (hue * tint[:, :, None]).reshape(-1, 3),
    )
    for i in range(419):
        x = R(-121, 141)
        y = shore(x) + R(6, 84)
        if R() < 0.102:
            tree((x, y, terrain_z(x, y) - 1.45), R(4.1, 9.3), True)
        elif abs(x - 6) < 74 or 93 < x < 117:
            house(x, y, terrain_z(x, y) + R(1.6, 6.18), R(3.4, 6.7))
    for x in [-54, 4, 37, 86]:
        y = shore(x) + 14
        tower(x, y, terrain_z(x, y) + 15, 5)
    for x, y in [(-27, 5), (-48, -32), (20, -19), (44, 16), (6, -36)]:
        w = R(0.53, 1.26)
        lathe(
            "Fishing boats",
            "Timber",
            (x, y, 0),
            [(0.1, -0.31), (1.0, 0.11), (1.24, 0.96), (0.93, 1), (0.3, 0.4)],
            0.48,
            20,
            stretch=(3 * w, w),
        )
        pole("Fishing boats", "Timber", (x, y, 0.5), (x, y, 7 * w), 0.093, 0.62)
        p = V([[x, y, 7 * w], [x, y, 1.35], [x + 2.76 * w, y - 0.39, 1.35]])
        add(
            "Fishing boats",
            "Wool",
            p,
            [[0, 1, 2]],
            [[0, 0], [0, 1], [1, 1]],
            [0.98, 0.79, 0.57],
        )
    ridges(0, 255, 6.41)


def geometry(room):
    parts.clear()
    lights.clear()
    rng.bit_generator.state = np.random.default_rng(767245).bit_generator.state
    globals()[room]()
    return parts


# Every stem is attached to the same height field used by the renderer.
MATS.update(
    {
        "Blade": (None, 1, 0.81, 0),
        "Grove": (None, 1, 0.83, 0),
        "Bark": ("wood", 0.62, 0.86, 0),
        "Hill": ("earth", 1.43, 0.91, 0),
        "Floret": (None, 1, 0.71, 0),
    }
)


def hill(x, y):
    return (
        0.08 * np.sin(0.78 * x + 0.49 * y)
        + 0.056 * np.cos(0.85 * y - 0.34 * x)
        + 0.044 * np.sin(1.16 * x + 1.29 * y)
        + 0.011 * y
    )


def path(x, y):
    return abs(x - 1.112 - 1.26 * np.sin(0.427 * y) - 0.13 * y)


def clumps():
    x, y = R(-10.9, 11.2, 21800), R(-1.59, 15.43, 21800)
    keep = (abs(x) < (y + 5.55) * 0.896) & (
        path(x, y) > 0.398 + R(-0.29, 0.16, len(x)) + 0.113 * np.cos(y * 1.53)
    )
    x, y = x[keep], y[keep]
    n = len(x)
    nv = 7
    roots = np.stack([x, y, hill(x, y) - 0.012], 1)
    h = R(0.114, 0.279, n) * (0.915 + 0.2 * np.cos(y * 0.94 + x * 1.63))
    c = R(0.722, 1.31, (n, 1)) * V([0.281, 0.417, 0.086])
    c += np.maximum(0.04, np.cos(y * 1.32 + x * 0.48) + np.sin(x * 1.36 - y * 0.14))[
        :, None
    ] * [0.102, 0.013, 0.008]
    parent = roots
    roots = np.repeat(roots, nv, 0) + R(-1, 1, (n * nv, 3)) * [0.056, 0.056, 0.006]
    d = R(0, 6.2831853, n * nv)
    u = R(0.007, 0.017, n * nv)
    w = np.stack([np.cos(d) * u, np.sin(d) * u, 0 * d], 1)
    aim = R(0.03, 0.191, n * nv)
    z = R(0.52, 1.31, n * nv) * np.repeat(h, nv)
    bend = np.stack([-np.sin(d) * aim + 0.029 * z, np.cos(d) * aim, z * 0], 1)
    mid = roots + bend * 0.277 + np.stack([z * 0, z * 0, z * 0.61], 1)
    tip = roots + bend + np.stack([z * 0, z * 0, z], 1)
    p = np.stack([roots - w, roots + w, mid - w * 0.71, mid + w * 0.71, tip], 1)
    col = np.repeat(c, nv, 0) * R(0.71, 1.19, (n * nv, 1))
    colors = (
        col[:, None, :] * V([0.39, 0.42, 0.86, 0.94, 1.38])[None, :, None]
    ).reshape(-1, 3)
    f = np.arange(n * nv)[:, None, None] * 5 + V([[[0, 1, 3], [0, 3, 2], [2, 3, 4]]])
    add("Blade", "Blade", p, f, np.zeros((p.size // 3, 2)), colors)
    for i in range(0, n, 19):
        if y[i] > 10:
            continue
        stem = parent[i] + [R(-0.09, 0.09), R(-0.09, 0.09), h[i] + R(0.059, 0.131)]
        pole("Bloom", "Blade", parent[i], stem, 0.0023, [0.227, 0.312, 0.051], 4)
        angle = R(0, 6)
        tint = V([1, 0.668, 0.105] if i % 4 else [0.96, 0.86, 0.684])
        q = (
            stem
            + np.stack(
                [np.cos(A0 + angle), np.sin(A0 + angle), np.cos(5 * A0) * 0.19 + 0.114],
                1,
            )
            * (0.026 + 0.008 * np.cos(5 * A0))[:, None]
        )
        shape("Blossom", "Floret", np.stack([q, q * 0.32 + stem * 0.68]), tint)


A0 = np.linspace(0, 2 * pi, 21)


def bough(a, b, c, ra, rb):
    t = np.linspace(0, 1, 21)[:, None]
    mid = (1 - t) ** 2 * a + 2 * t * (1 - t) * b + t * t * c
    axis = unit(np.gradient(mid, axis=0))
    start = unit(np.cross(axis[0], [0.23, 0.884, -0.327]))
    x = []
    for v in axis:
        start = unit(start - (v @ start) * v)
        x.append(start)
    x = np.array(x)
    side = np.cross(axis, x)
    angle = np.linspace(0, 2 * pi, 37)
    r = ((1 - t) * ra + t * rb) * (
        1
        + 0.143 * np.sin(angle * 7 + 5 * t)
        + 0.056 * np.sin(angle * 10 - 3 * t)
        + 0.052 * np.sin(angle * 3 + 3 * t)
    )
    p = mid[:, None, :] + r[:, :, None] * (
        x[:, None, :] * np.cos(angle)[None, :, None]
        + side[:, None, :] * np.sin(angle)[None, :, None]
    )
    col = 0.89 + 0.24 * np.sin(angle * 7 + 5 * t) + 0.16 * np.sin(angle * 10 - 3 * t)
    uv = np.stack(np.broadcast_arrays(angle * ra, t * np.linalg.norm(c - a)), 2)
    add(
        "Trunk",
        "Bark",
        p,
        grid(len(t), len(angle)),
        uv,
        col.reshape(-1, 1) * [0.77, 0.742, 0.681],
    )


def orchard():
    x, y = np.meshgrid(np.linspace(-17, 17, 286), np.linspace(-4, 23, 256))
    v = np.stack([x, y, hill(x, y)], 2)
    c = V([0.481, 0.712, 0.24]) + (np.clip(1.25 - path(x, y) * 1.975, 0, 1))[
        :, :, None
    ] * [0.672, 0.464, 0.874]
    c *= R(0.8, 1.16, c.shape)
    add("Field", "Hill", v, grid(*x.shape), v[:, :, :2], c.reshape(-1, 3))
    clumps()
    for i in range(165):
        x = R(-9.3, 9.3)
        y = R(0.75, 14.7)
        a = R(0.06, 0.285)
        oval(
            "Rock",
            "Tuff",
            [x, y, hill(x, y) - 0.019],
            [a, a * 0.81, a * 0.603],
            V([0.944, 0.87, 0.78]) * R(0.75, 1.17),
            k=6,
        )
    for i in range(199):
        y = R(-0.7, 14.7)
        x = 1.11 + 1.26 * sin(0.427 * y) + 0.13 * y + R(-0.53, 0.53)
        r = R(0.012, 0.081)
        oval("Rock", "Tuff", [x, y, hill(x, y)], [r, r * 0.76, r * 0.381], 0.98, k=4)
    p = V([-2.19, 4.89, hill(-2.19, 4.89) - 0.19])
    t = p + [0.04, -0.11, 1.32]
    bough(p, p + [-0.365, 0.19, 0.84], t, 0.346, 0.219)
    for i in range(7):
        a = 2.39996 * i
        u = V([cos(a), sin(a), 0])
        bough(
            p + 0.6 * np.array([0, 0, 1.0]), p + 0.154 * u, p + u * 0.758, 0.172, 0.044
        )
    crowns = []
    for i in range(10):
        a = i * 2.39996
        end = (
            t + V([cos(a), sin(a), 0]) * R(0.963, 1.82) + [0.154, 0.05, R(1.03, 2.317)]
        )
        if i == 4:
            end = t + [-0.827, 0.391, 2.792]
        if i == 9:
            end = t + [1.62, 0.381, 1.991]
        k = R(0.35, 0.67)
        a0 = t - [0, 0, 0.222]
        q0 = t + V([(end[0] - t[0]) * 0.864, (end[1] - t[1]) * 0.572, 0.324])
        joint = (
            a0 * (1 - k) ** 2
            + q0 * 2 * k * (1 - k)
            + end * k * k
            + R(-1, 1, 3) * [0.177, 0.149, 0.069]
        )
        bough(
            a0,
            0.487 * a0 + 0.513 * joint + [0.17 * cos(3 * i), -0.129, 0.057],
            joint,
            0.169,
            0.092,
        )
        bough(
            joint, 0.57 * joint + 0.43 * end + [-0.152, 0.021, 0.149], end, 0.095, 0.026
        )
        fork = end + V([0.837 * cos(i * 4.3), 0.693 * sin(i * 3.4), -0.517])
        bough(
            joint,
            0.684 * joint + 0.316 * fork + [0.081, 0.12, 0.093],
            fork,
            0.069,
            0.0153,
        )
        crowns.extend([fork, fork + [0.378, 0.014, -0.073]])
        for j in range(8):
            center = end + R(-1, 1, 3) * [0.716, 0.734, 0.369] + [0.03, 0, 0.28]
            pole("Bark", "Bark", end, center, 0.021, 0.581, 8, 0.008)
            crowns.append(center)
    # Ellipsoidal outer shells made of individually folded pointed leaves.
    tips = []
    for center in crowns:
        for j in range(14):
            q = center + R(-1.0, 1.0, 3) * [0.48, 0.444, 0.32]
            pole("Bark", "Bark", center, q, 0.0059, 0.643, 5, 0.0027)
            tips.append(q)
    tips = np.array(tips)
    n = len(tips) * 43
    b = np.repeat(tips, 43, axis=0)
    a = R(0, pi * 2, n)
    d = np.stack([np.cos(a), np.sin(a), R(-0.623, 1.0, n)], 1)
    side = unit(np.cross(d, [0, 0, 1]))
    v = d * R(0.088, 0.182, (n, 1))
    p = b + d * R(0, 0.233, (n, 1))
    q = p + 0.53 * v
    w = side * R(0.012, 0.036, (n, 1))
    points = np.stack([p, q + w, q + [0, 0, 0.011], q - w, p + v], 1)
    f = np.arange(n)[:, None, None] * 5 + V(
        [[[0, 1, 2], [2, 1, 4], [0, 2, 3], [3, 2, 4]]]
    )
    dye = V([0.162, 0.277, 0.068]) * R(0.51, 1.57, (n, 1)) + np.maximum(
        0, -d[:, 2:]
    ) * [0.187, 0.173, 0.159]
    add("Crown", "Grove", points, f, np.zeros((n * 5, 2)), np.repeat(dye, 5, axis=0))
    for i in range(29):
        x, y = R(-20, 20), R(13, 22)
        tree([x, y, hill(x, y) - 0.389], R(2.2, 5.4), i % 4 == 0)
    for i in range(32):
        house(R(-32, 32), R(26, 37), R(1.367, 3.4), R(2.0, 4.8))
    ridges(0, 62, 0.814)


def terrace():
    pave("Terrace", -7.0, 8.2, -7.1, 5.5)
    wall("Rise", -7.3, 8.21, 5.614, -0.1, 0.414, cap=True)
    wall("Right", -7.2, 5.61, 4.53, 0, 3.77, side=True, cap=True)
    for j in range(4):
        archway(2.79, 4.18 - 2.995 * j, 1.281, 2.774, pi / 2)
    for x, y, z in [
        (2, 1, 0.923),
        (1.563, 0.656, 0.521),
        (2.194, 1.336, 1.284),
        (-2.28, 3.94, 0.972),
        (-2.92, 3.844, 0.64),
    ]:
        urn("Jar", (x, y, 0), z)
    column("Column", -2.928, 1.622, 0.244, 2.963, fluted=True)
    column("Column", -5.553, 3.21, 0.228, 2.776, fluted=True)
    for i in range(3):
        slab(
            "Steps",
            0.51,
            4.851 + 0.157 * i,
            0.134 * i,
            1.745 - 0.127 * i,
            1.13 - 0.281 * i,
            0.134,
            "Paving",
            0.98,
        )
    for x, y, h in [
        (-5.62, 9.1, 7.338),
        (-4.4, 8, 6.437),
        (4.377, 11.7, 7.546),
        (5.67, 10, 6.453),
    ]:
        tree((x, y, -2.43), h, True)
    for j in range(233):
        x, y = R(-56, 56), R(11, 81)
        h = R(-0.547, 2.2) + 0.11 * (y - 11) + 1.616 * math.sin(0.156 * x + 0.102 * y)
        house(x, y, h, R(2.847, 5.977))
    for x, y, h in [(-1.247, 29, 6.64), (5.73, 42, 8.641), (-9.63, 42, 7.484)]:
        tower(x, y, h, 2.8)
    ridges(-9, 95, 1.59)
