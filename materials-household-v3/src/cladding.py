"""One-metre cuts. Panel local frame across, back, up in mm."""

from shapes import *

BAYS = 76
RUN = 1004.0
APOTHEM = RUN / (2 * np.tan(pi / BAYS))


def panel(s, tag, variant, at, axes, mirror=False):
    s.name = tag

    # 3 mm rounded edges. Depth from front is 38 mm.
    def emit(P, N):
        p = P @ axes + at
        s.grid(
            MARBLE + variant,
            p,
            (-1 if mirror else 1) * P[..., 0] * 0.000996,
            (1000 - P[..., 2]) * 0.000498,
            V([1.0, 1.0, 1.0]),
            N @ axes,
        )

    a = np.array([-1.0, -0.997, -0.99, 0.99, 0.997, 1.0])
    u, v = np.meshgrid(a, a)
    for d in [
        xyz(u, -1, v),
        xyz(-u, 1, v),
        xyz(1, u, v),
        xyz(-1, -u, v),
        xyz(u, v, 1),
        xyz(u, -v, -1),
    ]:
        size = V([500, 19, 1000])
        g = np.sign(d) * (
            size - np.where(abs(d) > 0.999, 0.0, np.where(abs(d) > 0.993, 1.5, 3.0))
        )
        inside = np.clip(g, 3 - size, size - 3)
        N = unit(g - inside)
        emit(inside + N * 3 + [0, 19, 1000], N)


wall = np.eye(3)
floor = V([X, -Z, Y])


def cladding(kind, seed):
    s = Shape(0, seed=seed)
    offset = (seed - 17) % 8
    if kind == "slab":
        panel(s, "Slab", offset, [0, 0, 0], wall)
    elif kind == "bookmatch":
        for i in (-1, 1):
            panel(s, "Left" if i < 0 else "Right", offset, [502 * i, 0, 0], wall, i > 0)
    else:
        for iz in range(2):
            for j in range(BAYS):
                a = (j + 0.5) * pi * 2 / BAYS
                o = Y @ rot(a) * APOTHEM - Y * APOTHEM + Z * (2004 * iz)
                pair = iz == 0 and j in (0, BAYS - 1)
                k = 0 if pair else (j + 3 * iz) % 8
                panel(
                    s,
                    "Band_%d_%02d" % (iz, j),
                    (k + offset) % 8,
                    o,
                    rot(a),
                    pair and j == BAYS - 1,
                )
        # Keep complete flags only. The outside strip takes a separate pavement.
        for j in range(12):
            for i in range(24):
                x, y = RUN * (i - 11.5), -2004 * (j + 0.5)
                if np.hypot(abs(x) + 500, abs(y + APOTHEM) + 1000) > APOTHEM:
                    continue
                o = [x, y - 1000, 0]
                panel(s, "Floor_%02d_%02d" % (i, j), (i + 3 * j + offset) % 8, o, floor)
        s.name = "Border"

        # Radial limestone bed behind the complete rectangular cuts.
        def turning(profile, tint):
            r, z = V(profile, float).T
            u, h = np.meshgrid(
                lin(0, 2 * pi, BAYS * 3),
                np.r_[0, np.cumsum(np.hypot(np.diff(r), np.diff(z)))],
            )
            p = xyz(r[:, None] * cos(u), r[:, None] * sin(u) - APOTHEM, z[:, None])
            s.grid(ROCK, p, u * 3280, h, tint)

        turning(
            [
                (1, -76),
                (APOTHEM + 86, -76),
                (APOTHEM + 86, 4011),
                (APOTHEM + 53, 4011),
                (APOTHEM + 53, -3),
                (1, -3),
            ],
            V([0.284, 0.253, 0.215]),
        )
        for z, mirror in [(0, 1), (4004, -1)]:
            prof = V(
                [
                    (32, 0),
                    (-57, 0),
                    (-57, 23),
                    (-39, 30),
                    (-39, 87),
                    (-18, 105),
                    (-18, 119),
                    (-32, 122),
                    (-32, 132),
                    (-24, 141),
                    (8, 141),
                ]
            )
            prof = prof[::mirror] * [1, mirror] + [APOTHEM, z]
            turning(prof, V([0.372, 0.328, 0.272]))
    s.details = dict(panel_mm=[1000, 38, 2000], gap_mm=4)
    if kind == "lining":
        s.details.update(radius_mm=float(APOTHEM), bays=BAYS)
    return s
