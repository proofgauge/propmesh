from shapes import *


def woven(s):
    screen = s.idx == 10
    R, H = {8: (42, 46), 10: (114, 54), 19: (284, 446)}[s.idx]
    n = s.res(28 if not screen else 34, 12)
    m = s.res(15 if not screen else 6, 6 if not screen else 3)
    v = s.variant
    wobble = [0.067, 0.102, 0.035, 0.121, 0.045][v]

    def path(a, h, add=0):
        base = 0.78 + 0.19 * sin(2.12 * h + 0.149) if not screen else 0.954 + 0.024 * h
        bulge = 1 + (0.039 * v - 0.071) * cos(pi * h) if not screen else 1.0
        r = (
            R
            * base
            * bulge
            * (
                1
                + wobble * sin(3 * a + s.phase[0]) * (0.17 + h * 0.57)
                + 0.027 * cos(2 * a + s.phase[2])
            )
            + add
        )
        return xyz(
            r * cos(a),
            r * sin(a) * (0.852 if screen else 0.93),
            H * h * (1 + wobble * 0.617 * cos(a * 4 + s.phase[6])),
        )

    # Odd/even crossing displacements have opposite signs on warp and weft.
    delta = min(R * 0.034, H / m * 0.426)
    for j in range(m):
        a = lin(0, 2 * pi, 2 * n)
        h = (j + 0.5) / m
        width = s.r.uniform(0.786, 0.97)
        prof = lin(-width / 2, width / 2, s.res(3, 1))
        aa, q = np.meshgrid(a, prof)
        p = path(
            aa, h + q / m, delta * (cos(n * 0.5 * aa + j * pi) + 0.269 - 0.61 * q * q)
        )
        c = fiber * s.r.uniform(0.67, 1.158) * (1 - 0.26 * s.age * h)
        s.grid(REED, p, aa * R, H * q / m, c * (1 - 0.64 * q[..., None] ** 2))
    for j in range(n):
        w = s.r.uniform(0.55, 0.846)
        q, h = np.meshgrid(lin(-0.5 * w, 0.5 * w, s.res(3, 1)), lin(0, 1, 2 * m))
        a = (j + q) * pi * 2 / n
        p = path(a, h, -delta * (sin(m * pi * h + pi * j) - 0.233 + 0.68 * q * q))
        s.grid(
            REED,
            p,
            H * h,
            q * R * pi * 2 / n,
            oak * s.r.uniform(0.95, 1.73) * (1 - 0.5 * q[..., None] ** 2),
        )
        if not s.far and j % 4 == v % 4:
            z = lin(0.978, 1.042 + s.r.uniform(0.01, 0.044), 4)
            s.cord(
                path(2 * pi * j / n + 0.04 * (z - 1) * 8, z, delta * 0.631),
                lin(delta * 0.813, 0.15 * delta, 4),
                fiber,
                REED,
                5,
                3,
                0.522,
            )
    for h in (0, 1):
        a = lin(0, 2 * pi, s.res(72, 16))
        s.cord(
            path(a, h),
            R * (0.047 if screen else 0.04),
            rust if s.idx == 8 else fiber * 0.836,
            REED,
            7,
            4,
            cap=False,
        )
    if not screen:
        s.pot(
            [(0, 0), (R * 0.861, 0), (R * 0.864, 0.042 * H), (0, 0.043 * H)],
            oak,
            REED,
            n=42,
            l=13,
            xy=(1, 0.925),
        )
    if not s.far:
        a = lin(0, 2 * pi, s.res(398, 56))
        s.cord(
            path(a, 1 + cos(52 * a) * R * 0.046 / H, R * 0.051 * sin(52 * a)),
            0.014 * R,
            sand,
            REED,
            5,
            3,
            cap=False,
        )


def vessels(s):
    i = s.idx
    t = s.phase
    age = s.age

    def slip(a, g, r, z, c):
        soot = clip(
            0.31
            + 0.21 * sin(5 * a + g * 6)
            + 0.22 * cos(9 * a - t[2])
            + sin(2 * a + t[1]) * 0.21
            - g * 0.45
        )
        band = (abs(g - 0.724) < 0.035) | (abs(g - 0.648) < 0.017)
        c *= 1 - age * 0.726 * soot[..., None]
        if i == 1:
            c *= (
                1
                - age
                * 1.19
                * clip((0.77 + 0.18 * cos(6 * a + t[2])) * (r < 167) * (g > 0.221))[
                    ..., None
                ]
            )
            c[g < 0.335] *= [1.0, 1.42, 1.58]
        if i == 3:
            c = col(c, sand, 0.256 + 0.051 * sin(z * 0.46))
            c = col(c, walnut, 0.88 * clip((0.31 - g) * 7))
            c *= 1 - 0.43 * band[..., None]
        if i == 4:
            stripe = (
                ((g > 0.594) & (g < 0.615))
                | ((g > 0.806) & (g < 0.876))
                | ((g > 0.286) & (g < 0.342))
                | (g < 0.049)
            )
            c = col(c, walnut, stripe * 0.936)
            c = col(
                c,
                earth,
                0.74
                * ((abs(g - 0.70 - 0.035 * cos(14 * a + t[1])) < 0.015) & (r > 50)),
            )
            c = col(
                c,
                wood,
                0.77
                * (
                    (abs(g - 0.659) < 0.028)
                    | (abs(g - 0.729) < 0.018)
                    | (abs(g - 0.321) < 0.019)
                ),
            )
        return r, z, c

    if i == 1:
        s.pot(
            [
                (0, 0),
                (131, 0),
                (141, 7),
                (142, 13),
                (133, 18),
                (118, 56),
                (140, 66),
                (158, 69),
                (182, 82),
                (199, 103),
                (216, 129),
                (214, 137),
                (197, 152),
                (181, 148),
                (174, 124),
                (140, 95),
                (76, 81),
                (0, 82),
            ],
            earth,
            fn=slip,
        )
        s.ring([0, 0, 127], 211, 4.8, walnut, CLAY)
        if not s.far:
            for j in range(91):
                a = 2 * pi * j / 91
                s.ball(
                    [195 * cos(a), 195 * sin(a), 149],
                    [5.6, 5.0, 3.9],
                    earth * 0.76,
                    CLAY,
                    7,
                    4,
                    0.21,
                )
