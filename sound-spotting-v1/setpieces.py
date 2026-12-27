"""Tabletop stages built entirely from surfaces of revolution, rails and foliage."""

from shapes import *
from motions import *
from functools import lru_cache
import time

GOLD = "b78045"
METAL = "785535"
DARK = "38271c"
OLIVE = "85933c"
BRICK = "aa5434"
MARBLE = "b09f82"


def wall(s, g, y0, z, d, course, material):
    for j in range(8):
        x = -4 + j % 2 * 0.245
        while x < 3.5:
            w = g.uniform(0.63, 1.47) * course * 1.98
            s.block(
                [x + w / 2, y0 + (j + 0.5) * course, z + g.uniform(-0.013, 0.013)],
                [w - 0.0025, course - 0.003, d],
                color(material) * g.uniform(0.69, 1.12),
                0,
                0.008,
            )
            x += w
    s.block([0, y0 + 4 * course, z - 0.184], [9, 8 * course, 0.245], color(material) * 0.32)


def desk(s, g, w, depth, y=0, n=12):
    for j in range(n):
        d = depth / n
        s.block(
            [0, y - 0.049, depth / 2 - d * (j + 0.5)],
            [w, 0.098, d - 0.001],
            color("83502c") * g.uniform(0.73, 1.17),
            1,
            0.0021,
        )
    s.block([0, y - 0.135, depth * 0.5 - 0.074], [w, 0.096, 0.115], "452014", 1)
    for j in range(15):
        s.ball([(j - 7) * w / 15, y - 0.036, depth / 2], [0.01, 0.01, 0.003], METAL, 2, 10)


def lamp(s, c):
    a = Form()
    a.lathe(
        [0, 0, 0],
        [
            (0, 0),
            (0, 0.061),
            (0.007, 0.079),
            (0.027, 0.055),
            (0.051, 0.036),
            (0.065, 0.067),
            (0.118, 0.113),
            (0.128, 0.11),
            (0.124, 0),
        ],
        "976334",
        2,
    )
    for h, r in [(0.01, 0.081), (0.059, 0.056), (0.116, 0.113), (0.129, 0.109)]:
        a.ring([0, h, 0], r, 0.004, GOLD, 2)
    a.lathe(
        [0, 0.12, 0],
        [(0, 0), (0.003, 0.024), (0.021, 0.016), (0.066, 0.002), (0.075, 0)],
        "ffe2a6",
        4,
        n=22,
    )
    s.insert(a.data(), c)


def crypt(s, g):
    wall(s, g, -0.38, -1.32, 0.34, 0.37, "72614d")
    s.block([0, -0.105, -0.08], [3.9, 0.21, 1.698], "948068", 0, 0.014)
    for h in [0.137, 0.183, 0.216]:
        for j in (-1, 1):
            s.block([j * 1.119, h, -1.067], [2.034, 0.031, 0.123], "a18560", 0, 0.003)
    for sign in (-1, 1):
        x = 0.701 * sign
        for y, w, h, depth in [
            (0.049, 0.482, 0.098, 0.614),
            (0.116, 0.429, 0.04, 0.572),
            (0.164, 0.388, 0.063, 0.512),
            (0.533, 0.362, 0.68, 0.478),
            (0.878, 0.393, 0.031, 0.485),
            (0.924, 0.429, 0.068, 0.521),
            (0.978, 0.532, 0.053, 0.579),
        ]:
            s.block([x, y, 0], [w, h, depth], "897c66" if h > 0.25 else "b4956e", 0, 0.006)
        for dx in [-0.111, 0.111]:
            s.block([x + dx, 0.537, 0.241], [0.025, 0.634, 0.015], "634d39", 0, 0.0027)
        for h in (0.262, 0.784):
            s.block([x, h, 0.247], [0.264, 0.018, 0.012], GOLD, 2)
        for j in range(4):
            h = 0.349 + j * 0.119
            s.block([x, h, 0.24], [0.071, 0.071, 0.008], METAL, 2, 0.001, rz(0.785))
            s.ball([x, h, 0.246], [0.014, 0.014, 0.007], GOLD, 2, 10)
        s.rod([sign * 1.028, 0, -0.84], [sign * 1.028, 2.5, -0.84], 0.206, "85745a", 0, 20)
    lamp(s, [0.13, 0, 0.169])
    for i in range(65):
        x = g.uniform(-1.3, 1.3)
        z = g.uniform(-0.69, 0.59)
        if abs(x) < 0.49 and abs(z) < 0.3:
            continue
        r = g.uniform(0.002, 0.016)
        s.ball([x, 0.003, z], [r, r * 0.4, r * 0.7], "ad9069", 0, 7)
    for h in (0.372, 1.144):
        s.block([0, h, -1.096], [1.156, 0.044, 0.095], "ad9170", 0, 0.004)
    for k in range(13):
        s.block([(k - 6) * 0.085, 0.47, -1.124], [0.058, 0.058, 0.035], METAL, 2, 0.001, rz(0.785))


def pottery(s, c, scale, m):
    f = Form()
    f.lathe(
        [0, 0, 0],
        [
            (0, 0),
            (0, 0.09),
            (0.009, 0.099),
            (0.03, 0.092),
            (0.082, 0.126),
            (0.156, 0.151),
            (0.239, 0.151),
            (0.288, 0.12),
            (0.335, 0.063),
            (0.37, 0.056),
            (0.378, 0.067),
            (0.391, 0.067),
            (0.397, 0.052),
            (0.374, 0.048),
            (0.325, 0.051),
            (0.252, 0.11),
            (0.16, 0.12),
            (0.139, 0),
        ],
        m,
        3,
        44,
    )
    for y, r in [(0.166, 0.152), (0.179, 0.152), (0.226, 0.152), (0.297, 0.111)]:
        f.ring([0, y, 0], r, 0.0028, "ecd094", 3)
    f.ring([0.117, 0.31, 0], 0.058, 0.011, m, 3, rx(pi / 2))
    p, i = f.data()
    p[:, :3] *= scale
    s.insert((p, i), c)


def leaves(s, g, c, scale=1.0, n=9):
    for j in range(n):
        a = 2 * pi * (j + g.uniform(-0.35, 0.35)) / n
        d = v([cos(a), 0, sin(a)])
        z = np.cross(Y, d)
        length = g.uniform(0.087, 0.252) * scale
        high = g.uniform(0.042, 0.256) * scale
        u, t = np.meshgrid(np.linspace(0, 1, 8), [-1, 0, 1])
        center = u[:, :, None] * length * d + (high * u - 0.68 * high * u * u)[:, :, None] * Y
        w = np.sin(u * pi) * scale * 0.042
        pts = v(c) + center + z * (t * w)[:, :, None] + Y * (0.3 * abs(t) * w)[:, :, None]
        nrm = unit(Y + z * (t * 0.45)[:, :, None])
        s.surface(
            pts,
            nrm,
            color(g.choice(["37623b", "708137", "acaf48", "649353", "4c7439"])) * g.uniform(0.63, 1.12),
            5,
        )


def shop(s, g):
    s.block([0, 0.3, -0.856], [3, 2, 0.155], "c6a07c")
    for j in (-1, 1):
        s.block([j * 0.592, 0.471, -0.68], [0.067, 1.631, 0.148], DARK, 1)
    s.block([0, 0.552, -0.722], [3.5, 0.079, 0.226], DARK, 1)
    desk(s, g, 2.32, 1.41)
    pottery(s, [0.432, 0, -0.299], 1.23, BRICK)
    pottery(s, [0.65, 0, -0.356], 0.91, "6a724b")
    pottery(s, [-0.71, 0, -0.391], 1.32, "886044")
    pottery(s, [-0.474, 0, -0.453], 0.846, "32585d")
    s.lathe(
        [0, 0, 0],
        [
            (0, 0),
            (0, 0.162),
            (0.01, 0.172),
            (0.023, 0.165),
            (0.034, 0.21),
            (0.074, 0.248),
            (0.135, 0.264),
            (0.144, 0.269),
            (0.156, 0.259),
            (0.158, 0.234),
            (0.135, 0.225),
            (0.082, 0.21),
            (0.074, 0.174),
            (0.074, 0),
        ],
        "427476",
        3,
        n=80,
    )
    for y, r in [(0.043, 0.219), (0.056, 0.232), (0.131, 0.263), (0.151, 0.263)]:
        s.ring([0, y, 0], r, 0.0025, "dec397", 2)
    for i in range(52):
        a = i * 2 * pi / 52
        s.ball([0.253 * cos(a), 0.097, 0.253 * sin(a)], [0.007, 0.012, 0.007], "dfbc8e", 3, 10)
    for j in range(85):
        a = g.uniform(-pi, pi)
        r = g.uniform(0.154, 0.199)
        s.ball(
            [r * cos(a), 0.077, r * sin(a)],
            [0.006, 0.003, 0.005],
            g.choice(["713f11", "b59125", "d0a747"]),
            0,
            7,
        )
    leaves(s, g, [-0.367, 0.005, 0.103], 0.72)
    for j in range(32):
        x, z = g.uniform(0.29, 0.48), g.uniform(0.134, 0.266)
        s.ball([x, 0.006, z], [0.006, 0.006, 0.005], g.choice(["bd9332", "8d341d", "8e6933"]), 0, 8)


def box_trim(s, top):
    for j in (-1, 1):
        x = j * 0.34
        if top:
            s.block([x, 0.081, 0], [0.052, 0.009, 0.557], METAL, 2)
            s.block([x, 0.04, 0.28], [0.052, 0.083, 0.009], METAL, 2)
            for z in (-0.232, -0.12, 0, 0.12, 0.232):
                s.ball([x, 0.086, z], [0.007, 0.004, 0.007], GOLD, 2, 12)
        else:
            s.block([x, 0.198, 0.279], [0.052, 0.261, 0.012], METAL, 2)
        for y in [0.018, 0.058] if top else [0.096, 0.148, 0.203, 0.258, 0.309]:
            s.ball([x, y, 0.288], [0.008, 0.008, 0.005], GOLD, 2, 14)


def hall(s, g):
    wall(s, g, -0.431, -1.701, 0.47, 0.337, "9e8067")
    desk(s, g, 3.41, 1.495)
    for sign in (-1, 1):
        x = sign * 1.281
        s.rod([x, -0.32, -1.15], [x, 2.48, -1.15], 0.241, "bdac8e", 0, 20)
        for h in [0.01, 0.122, 0.966, 1.051]:
            s.ring([x, h, -1.15], 0.251, 0.044, MARBLE, 0)
        for j in range(5):
            s.block(
                [sign * (0.5 + j * 0.1), 0.75, -1.092],
                [0.115, 1.43, 0.066],
                color("7a2730") * (0.82 + j % 2 * 0.2),
                0,
                0.003,
                ry((j % 2 - 0.5) * 0.46),
            )
        s.block([sign * 0.7, 0.126, -1.026], [0.516, 0.029, 0.018], GOLD, 2)
        lamp(s, [sign * 0.766, 0, -0.318])
        s.block([sign * 0.493, 0.197, 0], [0.055, 0.288, 0.544], "6a361e", 1)
        for d in (-1, 1):
            s.ball([sign * 0.42, 0.044, d * 0.198], [0.064, 0.044, 0.054], DARK, 1)
            s.block([sign * 0.525, 0.195, d * 0.177], [0.011, 0.274, 0.039], METAL, 2)
        s.block([0, 0.197, sign * 0.254], [0.974, 0.29, 0.042], "713619", 1)
    s.block([0, 0.066, 0], [1.068, 0.065, 0.596], DARK, 1, 0.008)
    s.block([0, 0.105, 0], [1.017, 0.012, 0.561], "995532", 1)
    s.block([0, 0.278, 0], [0.915, 0.025, 0.443], "38151c")
    s.block([0, 0.294, 0], [0.916, 0.007, 0.454], "4f171f")
    for j in range(16):
        x, z = g.uniform(-0.34, 0.34), g.uniform(-0.169, 0.169)
        s.rod([x, 0.297, z], [x, 0.301 + 0.0001 * j, z], 0.031, GOLD, 2, 20)
    for side in (-1, 1):
        s.block([0, 0.332, side * 0.269], [1.041, 0.02, 0.023], METAL, 2)
    for j in range(-4, 5):
        x = 0.103 * j
        if not j:
            continue
        s.block([x, 0.192, 0.276], [0.072, 0.072, 0.014], DARK, 1, 0.002, rz(pi / 4))
        s.block([x, 0.192, 0.286], [0.044, 0.044, 0.009], GOLD, 2, 0.002, rz(pi / 4))
        s.ball([x, 0.192, 0.293], [0.012, 0.012, 0.005], "324949", 2, 12)
    s.block([0, 0.204, 0.289], [0.121, 0.154, 0.036], METAL, 2, 0.006)
    s.ring([0, 0.207, 0.308], 0.028, 0.005, GOLD, 2, rx(pi / 2))
    s.ball([0, 0.204, 0.31], [0.01, 0.018, 0.002], "180f0f")
    box_trim(s, False)


def orchard(s, g):
    wall(s, g, -0.42, -2.317, 0.323, 0.378, "b19771")
    s.block([0, -0.45, -0.861], [8, 0.32, 5], "b39871")
    for j in range(5):
        s.block(
            [(j - 2) * 0.58, -0.115, 0],
            [0.579, 0.23, 1.086],
            color("c7a87b") * g.uniform(0.83, 1.12),
            0,
            0.003,
        )
    s.block([0, -0.229, 0], [2.971, 0.052, 1.135], MARBLE)
    for k in range(13):
        x = g.uniform(-2.124, 2.124)
        z = g.uniform(-1.97, -0.84)
        leaves(s, g, [x, -0.233, z], g.uniform(2.2, 4.17), 13)
    for sign in (-1, 1):
        x = sign * 1.104
        s.lathe(
            [x, -0.241, -1.68],
            [(0, 0.382), (0.143, 0.382), (0.224, 0.336), (0.272, 0.37), (0.329, 0.25), (2.53, 0.202)],
            MARBLE,
        )
        for h in [0.173, 0.272, 1.18]:
            s.ring([x, h, -1.68], 0.25, 0.018, "ab7947")
        pottery(s, [sign * 1.199, 0, -0.173], 1.711, "a65332")
        leaves(s, g, [sign * 1.199, 0.657, -0.173], 1.44)
    for k in range(68):
        a = g.uniform(0, 2 * pi)
        c = v([0.19, 1.526, -0.884]) + v([1.53 * cos(a), g.uniform(-0.51, 0.322), 0.45 * sin(a)])
        leaves(s, g, c, g.uniform(1.21, 2.4), 7)
    for i in range(11):
        x = g.uniform(-1.04, 1.04)
        s.ball(
            [x, 0.002, g.uniform(0.32, 0.476)],
            [0.042, 0.002, 0.015],
            g.choice(["aba133", "63702f", "974921"]),
            5,
            8,
            ry(g.uniform(0, 3)),
        )
    for x in [-0.58, 0, 0.58]:
        s.block([x, -0.115, 0.543], [0.119, 0.119, 0.007], "7e654c", 0, 0.003, rz(pi / 4))
        s.block([x, -0.115, 0.549], [0.087, 0.087, 0.011], "bea171", 0, 0.003, rz(pi / 4))
        s.ball([x, -0.115, 0.554], [0.023, 0.023, 0.006], "587f72", 3)


@lru_cache
def body(idx):
    s = Form()
    [crypt, shop, hall, orchard][idx](s, np.random.default_rng(90 + idx))
    return s.data()


@lru_cache
def cover():
    s = Form()
    s.block([0, 0.039, 0], [1.066, 0.078, 0.55], "7f4021", 1, 0.007)
    for i in (-1, 1):
        for y in [0.009, 0.067]:
            s.block([0, y, i * 0.276], [1.081, 0.015, 0.016], GOLD, 2)
        s.block([i * 0.513, 0.079, 0], [0.023, 0.013, 0.546], GOLD, 2)
        s.block([i * 0.395, -0.006, 0], [0.031, 0.015, 0.514], DARK, 1)
    for j in (-1, 0, 1):
        s.block([j * 0.22, -0.003, 0], [0.146, 0.014, 0.146], DARK, 1, 0.002, ry(0.785))
        s.ring([j * 0.22, -0.012, 0], 0.054, 0.005, METAL, 2)
    # Bolted cheeks carry the rotating hasp pin in front of the lip.
    for side in (-1, 1):
        x = side * 0.037
        s.block([x, 0.04, 0.288], [0.018, 0.061, 0.042], METAL, 2, 0.002)
        s.ball([x, 0.025, 0.311], [0.004, 0.004, 0.003], GOLD, 2, 12)
    box_trim(s, True)
    return s.data()


@lru_cache
def clasp():
    s = Form()
    s.block([0, -0.068, 0.005], [0.049, 0.138, 0.01], GOLD, 2)
    s.block([0, -0.126, 0.01], [0.046, 0.046, 0.012], GOLD, 2, 0.002, rz(0.785))
    s.ball([0, -0.126, 0.02], [0.012, 0.012, 0.009], DARK, 2, 16)
    s.rod([-0.047, 0, 0], [0.047, 0, 0], 0.019, "c49249", 2, 20)
    return s.data()


def frame(idx, k):
    t = k / FPS
    s = Form()
    s.insert(body(idx), [0.0, 0.0, 0.0])
    if idx == 0:
        c = v(pendulum(t))
        r = axes([0, 1.775, 0] - c)
        s.rod(c, [0, 1.775, 0], 0.009, "896140", 1)
        s.ball(c, 0.092, "ce8644", 2, 50, r)
        for h, a in [(0.062, 0.069), (0.07, 0.06), (0.105, 0.028), (0.119, 0.021)]:
            s.ring(c + r @ Y * h, a, 0.0032, "e4bc6d", 2, r)
        s.lathe(
            c, [(0.066, 0.058), (0.089, 0.039), (0.111, 0.029), (0.148, 0.021), (0.152, 0)], GOLD, 2, R=r
        )
        for a in np.linspace(0, 2 * pi, 10, endpoint=False):
            d = r @ v([cos(a), 0, sin(a)])
            s.ball(c + d * 0.091, [0.002, 0.012, 0.007], DARK, 1, 14, r @ ry(-a))
    if idx == 1:
        c = v(pestle(t))
        r = rz(-0.248 + c[0] * 1.4)
        # A single turned profile keeps the round toe tangent to the shaft.
        toe = [(0.055 * sin(a), 0.055 * cos(a)) for a in np.linspace(-pi / 2, 0.192, 19)]
        s.lathe(
            c,
            toe + [(0.042, 0.048), (0.085, 0.039), (0.311, 0.031), (0.387, 0.045), (0.765, 0.046)],
            "a69781",
            0,
            R=r,
        )
        for h in [0.19, 0.196, 0.211, 0.217, 0.24]:
            s.ring(c + r @ Y * h, 0.037, 0.0021, METAL, 2, r)
    if idx == 2:
        a, b = angles(t)
        hinge = v([0.0, 0.342, -0.275])
        s.insert(cover(), hinge + rx(-a) @ v([0.0, 0, 0.275]), rx(-a))
        s.insert(clasp(), hinge + rx(-a) @ v([0, 0.054, 0.582]), rx(-a - b))
    if idx == 3:
        for i, (_, _, _, r, _, _) in enumerate(BALLS):
            c = v(ball(i, t))
            angle = rz(-c[0] / r)
            s.ball(c, r, ["ad472e", "866442", "506460"][i], [3, 1, 0][i], 42, angle)
            if i < 2:
                for y in (-0.32, 0.32):
                    s.ring(
                        c + angle @ Y * (y * r),
                        r * (1 - y * y) ** 0.5 - 0.001,
                        0.0015,
                        "e2bd79" if i == 0 else "382517",
                        2,
                        angle,
                    )
    return s.data()


def poster(width=800):
    from PIL import Image

    for i, k in enumerate([24, 42, 42, 116]):
        start = time.perf_counter()
        d = frame(i, k)
        im = image(d, i, width, 2)
        Image.fromarray(im).save(f"work/{i}.png")
        print(i, len(d[1]), time.perf_counter() - start, flush=True)


if __name__ == "__main__":
    Path("work").mkdir(exist_ok=True)
    poster()
