"""A two-metre loom plan in mm. Directly drawn ornaments, never copied from the reference library."""

import numpy as np
from PIL import Image, ImageDraw
from math import sin, cos, pi, hypot
from catalog import DYES, make

A = "1e3449"
B = "ba4632"
G = "daa450"
L = "eed9ac"
H = "55352d"
R = "79312c"
Y = "9c8255"
K = "302831"
S = "6c7954"
TAU = 2 * pi


class Plan:
    def __init__(self, c, width):
        self.c = c
        self.r = np.random.default_rng(c.seed)
        self.scale = width / 2000
        self.img = Image.new("RGB", (width, width // 2), "#" + DYES[c.dye])
        self.d = ImageDraw.Draw(self.img)

    def custom_ground(self, color):
        if make(self.c.name).dye == self.c.dye:
            self.box(1000, 500, 2000, 1000, color)

    def pt(self, x, y):
        return round(x * self.scale), round((1000 - y) * self.scale)

    def line(self, pts, color, t=1, closed=False):
        if closed:
            pts = [*pts, pts[0]]
        self.d.line(
            [self.pt(x, y) for x, y in pts],
            fill="#" + color,
            width=max(1, round(t * self.scale)),
            joint="curve",
        )

    def fill(self, pts, color):
        self.d.polygon([self.pt(*p) for p in pts], fill="#" + color)

    def box(self, x, y, w, h, color):
        self.d.rectangle([self.pt(x - w / 2, y + h / 2), self.pt(x + w / 2, y - h / 2)], fill="#" + color)

    def oval(self, x, y, w, h, color, a=0):
        if not a:
            self.d.ellipse([self.pt(x - w, y + h), self.pt(x + w, y - h)], fill="#" + color)
        else:
            self.fill(
                [
                    (
                        x + w * cos(a) * cos(u) - h * sin(a) * sin(u),
                        y + w * sin(a) * cos(u) + h * cos(a) * sin(u),
                    )
                    for u in np.arange(0, TAU, 0.24)
                ],
                color,
            )

    def flower(self, x, y, r, n, colors, theta=0):
        core, petal, edge = colors
        for k in range(n):
            a = theta + TAU * k / n
            u, v = x + 0.624 * r * cos(a), y + 0.624 * r * sin(a)
            self.oval(u, v, 0.403 * r, 0.23 * r, edge, a)
            self.oval(u, v, 0.307 * r, 0.132 * r, petal, a)
        self.oval(x, y, r * 0.357, r * 0.357, core)
        self.oval(x, y, r * 0.162, r * 0.162, edge)

    def diamond(self, x, y, w, h, color):
        self.fill([(x - w, y), (x, y + h), (x + w, y), (x, y - h)], color)

    def band(self, y, h, colors, lo=0, hi=2000):
        ink, c1, c2, trim = colors
        self.box((lo + hi) / 2, y, hi - lo, h, ink)
        for side in [-1, 1]:
            for d, m, col in [(0.48, 0.041, trim), (0.41, 0.03, c1), (0.36, 0.016, c2)]:
                self.box((lo + hi) / 2, y + side * h * d, hi - lo, h * m, col)
        x = lo + 0.45 * h
        while x < hi - h * 0.33:
            w = self.r.uniform(0.23, 0.37) * h
            self.diamond(x, y, w, 0.291 * h, c1)
            self.diamond(x, y, w * 0.794, 0.229 * h, ink)
            self.diamond(x, y, w * 0.512, 0.141 * h, c2)
            self.oval(x, y, h * 0.05, h * 0.05, trim)
            for s in [-1, 1]:
                self.box(x + s * w, y, 0.044 * h, 0.072 * h, c2)
            x += 2 * w + h * 0.134

    def curl(self, x, y, r, a, color, w):
        pts = []
        for f in np.arange(0, 1, 0.012):
            u = a + TAU * f * 1.362
            pts.append((x + r * (1 - 0.847 * f) * cos(u), y + r * (1 - 0.847 * f) * sin(u)))
        self.line(pts, color, w)

    def medallion(self):
        for k, rad in enumerate([128, 123, 119, 95, 91, 88, 35, 32, 27, 21]):
            self.oval(1000, 500, rad, rad, [G, L, B, G, L, "203c62", L, G, B, L][k])
        for i in range(18):
            a = i * TAU / 18
            x, y = 1000 + 107 * cos(a), 500 + 107 * sin(a)
            self.oval(x, y, 7, 6, L, a)
            self.oval(x, y, 4.2, 3.1, R, a)
            for k in [-1, 1]:
                aa = a + 0.168
                self.diamond(1000 + (107 + 4 * k) * cos(aa), 500 + (107 + 4 * k) * sin(aa), 2.77, 2.77, G)
        for k in range(4):
            a = TAU * (k + 0.37) / 4
            x, y = 1000 + 63 * cos(a), 500 + 63 * sin(a)
            self.curl(x, y, 24, a, G, 3.27)
            self.oval(x, y, 17, 9.5, G, a + 0.62)
            self.oval(x, y, 13.5, 7, B, a + 0.62)
            for j in range(4):
                u = a + 0.44 + j * 0.26
                self.oval(1000 + 55 * cos(u), 500 + 55 * sin(u), 9, 4.8, L if j % 2 else G, u)
            self.diamond(1000 + 41 * cos(a), 500 + 41 * sin(a), 4.7, 6.5, "c9442a")
        self.flower(1000, 500, 19, 7, [R, G, B])

    def square(self):
        for i in range(72):
            x = 222 + i * 16
            self.oval(x, 500, 9.4, 4.3, A, (-1) ** i * 0.51)
        self.flower(230, 500, 36, 7, [G, Y, A])
        self.diamond(1020, 500, 162, 162, A)
        for r, c in [(119, G), (116, A), (78, L), (73, A), (69, "d8bd88")]:
            self.box(1020, 500, r * 2, r * 2, c)
        for sign in [-1, 1]:
            for j in range(-4, 5):
                for x, y in [(1020 + j * 22, 500 + 97 * sign), (1020 + 97 * sign, 500 + j * 22)]:
                    self.curl(x, y, 9, 0.7, L, 1.34)
        for a in np.arange(0, TAU, pi / 2):
            x, y = 1020 + 46 * cos(a), 500 + 46 * sin(a)
            self.curl(x, y, 19, a, A, 3.41)
            for b in (-0.72, 0.72):
                self.oval(1020 + 55 * cos(a + b), 500 + 55 * sin(a + b), 17, 7, A, a + b)
        self.flower(1020, 500, 22, 6, [H, Y, A])

    def vine(self):
        self.box(1000, 519, 371, 325, K)
        self.box(1000, 519, 363, 318, "c6a678")
        for n in range(3):
            for i in range(3):
                x, y = 888 + i * 112 + self.r.uniform(-5, 5), 415 + n * 103 + self.r.uniform(-6, 5)
                a = (i + n) * 2.72
                self.curl(x, y, self.r.uniform(46, 54), a, K, 6.1)
                self.flower(x, y, 19.7, 4, [G, B, K], a)
                for k in range(5):
                    b = k * 1.258 + a
                    self.oval(x + 35 * cos(b), y + 35 * sin(b), 10, 6, K if k % 2 == 0 else B, b + 0.87)
                    self.oval(x + 35 * cos(b), y + 35 * sin(b), 4.7, 1.3, L, b + 0.87)

    def tent(self):
        self.custom_ground("392d28")
        for i in range(31):
            x = self.r.uniform(0, 2000)
            self.box(x, 500, self.r.uniform(0.6, 23), 1000, self.r.choice(["45342b", "211f20", "5b463b"]))
        for x in [610, 1008, 1280]:
            self.box(x, 500, 123, 1000, "8c3321")
            for s in [-1, 1]:
                for q, t, c in [(3, 2, G), (45, 5, L), (54, 3, K), (60, 2, G), (71, 6, R)]:
                    self.box(x + s * q, 500, t, 1000, c)
            y = 13.0
            for j in range(17):
                y += self.r.uniform(73, 102)
                self.diamond(x, y, 39, 40, G)
                self.diamond(x, y, 32, 35, H)
                self.diamond(x, y, 27, 29, L)
                self.diamond(x, y, 22, 25, A if j % 2 == 0 else B)
                self.flower(x, y, self.r.uniform(12, 20), int(self.r.integers(3, 8)), [G, H, G], j * 0.65)

    def ogive(self):
        self.band(62, 62, [H, G, K, L])
        self.band(918, 87, [H, G, B, L])
        for col in range(-4, 5):
            for j in range(-2, 3):
                x = 1000 + col * 224 + self.r.uniform(-13, 13)
                y = 500 + 253 * j + col % 2 * 127 + self.r.uniform(-11, 11)
                if y < 95 or y > 860:
                    continue
                v = self.r.uniform(121, 138)
                w = self.r.uniform(98, 111)
                for side in [-1, 1]:
                    pts = []
                    for t in np.linspace(-1, 1, 70):
                        pts.append((x + side * w * (1 - abs(t) ** 1.63), y + t * v))
                    self.line(pts, "b99958", 6.4)
                    for i in range(3, 69, 5):
                        xx, yy = pts[i]
                        self.curl(xx, yy, 8.9, 0.51 * i, G, 1.86)
                        self.oval(xx - side * 13, yy, 10, 3, G, 0.7 * i)
                self.flower(x, y, self.r.uniform(21, 29), int(self.r.integers(5, 11)), [G, A, L], j)
                count = int(self.r.integers(8, 14))
                for i in range(count):
                    a = i * TAU / count
                    self.oval(x + 41 * cos(a), y + 48 * sin(a), 18, 8.4, G, a)
                    self.oval(x + 41 * cos(a), y + 48 * sin(a), 11.4, 5.61, A, a)
                for s in [-1, 1]:
                    if self.r.random() < 0.57:
                        self.flower(x, y + self.r.uniform(74, 84) * s, 18, 6, [L, A, G], 0.498)
                    else:
                        self.curl(x, y + 79 * s, 17, pi * s, G, 3.44)
                    self.curl(x + 72 * s, y, 11, self.r.uniform(0.1, 4.2), G, 2.91)
                    self.oval(x + 69 * s, y - 18, 13, 3.6, G, s * 1.02)

    def rosettes(self):
        for j in range(-11, 12):
            for i in range(-18, 19):
                x = 1000 + i * 56 + (j % 2) * 28 + self.r.uniform(-4, 4)
                y = 500 + j * 47 + self.r.uniform(-4, 4)
                n = self.r.choice([6, 7, 8])
                rad = self.r.uniform(15, 20)
                self.flower(x, y, rad, n, [B, G, "d5a857"], self.r.uniform(0, 1))
                if self.r.random() > 0.36:
                    self.flower(x + 28, y, 8.6, 4, [A, L, "b65832"], 0.79)
                else:
                    self.diamond(x + 28, y, 7, 12, L)
                for s in (-1, 1):
                    self.diamond(x + s * 14, y + 23, 4, 6, L)
        for q, h in [(126, 78), (325, 53), (678, 64), (846, 70)]:
            self.band(q, h, [A, G, B, L])

    def fruit(self):
        for i in range(-5, 6):
            for j in range(-3, 4):
                x = 1000 + i * 203 + (j % 2) * 97 + self.r.uniform(-17, 17)
                y = 510 + j * 161 + self.r.uniform(-13, 13)
                if not 191 < y < 819:
                    continue
                r = self.r.uniform(0.75, 1.24)
                if (j + i) % 3 == 0 and (i or j):
                    self.flower(
                        x, y, self.r.uniform(32, 46), int(self.r.integers(5, 11)), [G, B, "dfb17a"], i + j
                    )
                    self.curl(x + 33, y - 40, 22, 1.74, G, 3.21)
                    self.curl(x - 33, y + 40, 24, 5.1, G, 3.36)
                    continue
                for s in [-1, 1]:
                    self.line(
                        [(x + s * 68 * sin(t * pi), y - 73 + 151 * t) for t in np.arange(0, 1, 0.02)],
                        "d5a66e",
                        4.21,
                    )
                    for d in [-1, 1]:
                        self.curl(x + s * 52, y + d * 24, 17, d * s, "dfad70", 3.8)
                        self.oval(x + s * 49, y + d * 42, 15, 4.71, G, d * s)
                    self.oval(x + s * 19, y - 36, 26, 7, G, -s * self.r.uniform(0.34, 0.91))
                    a = self.r.uniform(-0.33, 0.28)
                    self.line(
                        [
                            (x + s * 84 * sin(t * pi + 1.7 + a), y + 168 * t - 76)
                            for t in np.linspace(0, 1, 63)
                        ],
                        "ce945e",
                        2.74,
                    )
                    self.flower(
                        x + 91 * s,
                        y + 8 * sin(i),
                        self.r.uniform(11, 22),
                        int(self.r.integers(4, 9)),
                        [R, Y, G],
                        a,
                    )
                self.oval(x, y, 28 * r, 33 * r, G)
                self.oval(x, y, 21 * r, 27 * r, "85231c")
                self.fill(
                    [
                        (x - 18, y + 45),
                        (x - 9, y + 39),
                        (x, y + 51),
                        (x + 9, y + 39),
                        (x + 18, y + 45),
                        (x + 9, y + 29),
                        (x - 9, y + 29),
                    ],
                    G,
                )
                for z in [-1, 0, 1]:
                    for b in range(-1, 2):
                        self.oval(x + z * 11, y + b * 14, 3.21, 4.85, "d8ae71")
        self.band(857, 91, [S, G, R, H])
        self.band(131, 96, [S, G, R, H])

    def knots(self):
        self.custom_ground("88703f")
        for i in range(-9, 10):
            for j in range(-5, 6):
                x = 1000 + 114 * i + 57 * (j % 2) + self.r.uniform(-5, 5)
                y = 500 + 109 * j + self.r.uniform(-6, 6)
                if (i + 3 * j) % 5 == 2:
                    self.diamond(x, y, 46, 46, "382b45")
                    self.diamond(x, y, 36, 36, "c79e62")
                    self.flower(x, y, 28, 5, ["c7a04c", Y, K], i * j)
                    continue
                tilt = self.r.uniform(-0.068, 0.068)
                for k in range(4):
                    a = k * pi / 2 + tilt
                    shape = [(-49, -17), (-15, -51), (8, -27), (-19, 0), (0, 19), (19, 0)]
                    points = [(x + u * cos(a) - v * sin(a), y + u * sin(a) + v * cos(a)) for u, v in shape]
                    self.line(points, "d2a84e", 13)
                    self.line(points, "393049", 7)
                    self.line(points, "232b36", 2.47)

    def lace(self):
        for j in range(-7, 8):
            for i in range(-13, 14):
                x = 1000 + i * 79 + 39 * (j % 2) + self.r.uniform(-10, 10)
                y = 500 + j * 64 + self.r.uniform(-8, 8)
                self.flower(x, y, self.r.uniform(11, 20), 6, ["bc9953", L, "fff5d6"], self.r.uniform(-1, 1))
                for s in [-1, 1]:
                    self.curl(x + 28 * s, y + s * 14, 14, 0.46, "f8e7bf", 4.1)
                    self.oval(x + 16 * s, y - 21, 15, 4.36, "f8e7bf", s * 0.764)
        self.band(152, 62, ["d3bc8c", "a58963", L, "fff2da"])
        self.band(815, 62, ["c2ad83", L, "b89872", "fff2da"])

    def draw(self):
        k = self.c.name
        if k == "round":
            self.medallion()
        elif k == "flower":
            self.rosettes()
        elif k == "knot":
            self.knots()
        elif k == "flax":
            for j in range(8):
                self.line(
                    [
                        (1000 + 7 * sin(j * 0.59) + self.r.uniform(-3, 3), 438 + j * 14),
                        (1004 + 6 * cos(j), 446 + j * 14),
                        (1006 + 10 * sin(j), 453 + j * 14),
                    ],
                    H,
                    1.4,
                )
            for x in [684, 725, 1354]:
                self.box(x, 500, 2.65, 1000, "b88f62")
        elif k == "mend":
            self.custom_ground("b68558")
            for x in [765, 775, 1272, 1281]:
                self.box(x, 500, 2.55, 1000, "623f2e")
        elif k == "rug":
            self.custom_ground("4c3224")
            for i in range(-8, 9):
                self.box(
                    1000 + i * 126 + self.r.uniform(-16, 16), 500, self.r.uniform(14, 45), 1000, "672e1e"
                )
                self.box(1000 + i * 126 + 25, 500, 5, 1000, "856039")
                self.box(1000 + i * 126 - 21, 500, 9, 1000, "23252a")
            for j in range(182):
                self.box(1000, j * 5.5 + self.r.uniform(-1, 1), 2000, self.r.uniform(0.86, 2.15), "402320")
        else:
            getattr(self, k)()
        for edge in [0, 1000]:
            s = 1 if edge == 0 else -1
            for h, color in [(19, H), (15, G), (9, H), (4, L)]:
                self.box(1000, edge + s * h / 2, 2000, h, color)
        return np.asarray(self.img)
