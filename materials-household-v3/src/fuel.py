"""Pieces cut from charred branches, ends included."""

from vessels import *


def twig(s, tag, L, D, angle, tilt, p, live, solo=False):
    s.name = tag
    rng = s.r
    seed = rng.uniform(-pi, pi, 3)
    T = V([[cos(tilt), 0, sin(tilt)], Y, [-sin(tilt), 0, cos(tilt)]]) @ rot(angle)
    n, m = (92, 26) if solo else (30, 9)

    def point(t, a):
        r = (
            D
            * 0.5
            * (
                1
                + 0.073 * cos(3 * a + seed[0] + 0.34 * t)
                + 0.049 * cos(6 * a + seed[1] + 0.93 * t)
                + 0.047 * cos(9 * a + 0.5 * sin(6 * t))
                + 0.032 * sin(15 * a - 3 * t)
            )
        )
        r *= 1 - 0.137 * np.abs(2 * t - 1) ** 17 + 0.096 * (t - 0.5)
        return xyz(
            (t - 0.5) * L,
            r * cos(a) + 0.057 * L * sin(pi * t),
            r * sin(a) + 0.044 * L * sin(pi * t),
        )

    tone = V([0.033, 0.032, 0.032]) * rng.uniform(0.74, 1.14)
    ash = V([0.68, 0.645, 0.588])
    t = np.r_[
        0, 0.019, 0.054, lin(0.085, 0.914, 38 if solo else 13), 0.957, 0.982, 1.0
    ][:, None]
    left = []
    right = []
    cuts = 5 if solo else 3
    phase = rng.uniform(0.16, 1.12)
    for j in range(cuts):
        base = phase + j * 2 * pi / cuts
        a = (
            base
            + 0.13 * sin(5 * t + 1.71 * j + seed[1])
            + 0.049 * sin(16 * t + seed[2])
            + rng.uniform(-0.042, 0.042, t.shape)
        )
        w = clip(
            2.9 * sin(t * pi) ** 0.56
            - 0.28
            - 0.57 * cos(11 * t + 2 * j + phase)
            - 0.88 * sin(23 * t + j + phase)
        )
        w = (
            (0.03 + 0.077 * w)
            * rng.uniform(0.32, 1.49, t.shape)
            * rng.uniform(0.64, 1.36)
        )
        edges = a + w * np.array([-1, -0.56, 0.56, 1])
        left.append(edges[:, :1])
        right.append(edges[:, -1:])
        branch = point(t, edges)
        branch[:, 1:3, 1:] *= (1 - 0.128 * w / 0.104)[:, :, None]
        hot = live and (j in (0, 1, 3) or (solo and j == 2))
        for q in range(3):
            sl = slice(q, q + 2)
            c = tone * 0.22 if q != 1 or not hot else V([0.781, 0.025, 0.001])
            s.grid(
                HOT if q == 1 and hot else CARBON,
                branch[:, sl] @ T + p,
                L * t,
                edges[:, sl] * D * 0.5,
                c,
            )
    for j in range(cuts):
        nxt = left[(j + 1) % cuts] + (2 * pi if j + 1 == cuts else 0)
        a = right[j] + (nxt - right[j]) * lin(0, 1, 17 if solo else 9)
        dry = clip(
            (
                abs(t - 0.5)
                - 0.399
                + 0.018 * cos(8 * a + seed[1])
                + 0.039 * sin(3 * a + seed[0])
            )
            * 9.4
        )
        patch = clip(
            0.29
            + 0.52 * sin(7 * a + t * 13)
            + 0.26 * cos(9 * a - seed[1])
            + 0.38 * cos(a * 2 + seed[0])
        )
        c = col(tone, ash, dry * (0.061 + 0.76 * patch))
        c = col(c, ash, 0.116 * clip(patch - 0.883) * 5)
        surface = point(t, a)
        s.grid(CARBON, surface @ T + p, t * L, a * D * 0.5, c)
    for j in range(2):
        a, r = np.meshgrid(
            lin(0, 2 * pi, n), V([1, 0.897, 0.47, 0.003])[:: 1 if j else -1]
        )
        edge = point(np.full_like(a, j), a)
        q = edge.copy()
        q[..., 1:] *= r[..., None]
        q[..., 0] -= (2 * j - 1) * 0.56 * (1 - r)
        f = clip((r - 0.726) * 4) * clip(
            0.42 + 0.49 * sin(6 * a + seed[1]) + 0.274 * cos(14 * a)
        )
        c = col(tone * 2.8, ash, f)
        s.grid(CUT, q @ T + p, 0.458 * r * cos(a), 0.458 * r * sin(a), c)
    return dict(
        name=tag,
        length_mm=float(L),
        diameter_mm=float(D),
        lit=bool(live),
        axis=T[0].tolist(),
    )


def fuel(kind, seed=17):
    s = Shape(dict(brazier=1, basket=19).get(kind, 0), seed=seed)
    logs = []
    if kind == "brazier" or kind == "basket":
        small = kind == "brazier"
        s.name = "Fired_bowl" if small else "Willow"
        (vessels if small else woven)(s)
        s.place(s.name, [0, 0, 0])
        outer = 154 if small else 227
        z = 107 if small else 409
        s.name = "Bed"
        s.pot(
            [
                (0, 80 if small else 16),
                (outer * 0.861, 82 if small else 18),
                (outer, z - 18),
                (outer * 0.937, z - 9),
                (outer * 0.39, z + 6),
                (0, z + 7),
            ],
            [0.024, 0.021, 0.019],
            CARBON,
            n=84,
            wear=0.29,
        )
        # Offset interlocking tiers with a narrower, loose top layer.
        j = 0
        for level in range(3):
            radius = outer * (0.93 - 0.206 * level)
            direction = s.r.uniform(0, pi)
            for row in np.arange(-radius + 11, radius, 24.1):
                arc = np.sqrt(max(0, radius**2 - row**2))
                start = -arc
                while arc - start > 31:
                    L = min(arc - start, s.r.uniform(40.5, 79.65))
                    d = s.r.uniform(17, 26)
                    a = direction + s.r.uniform(-0.394, 0.394)
                    x = start + L * 0.5
                    height = (
                        z
                        + 13
                        + level * 20.46
                        - 18 * (row * row + x * x) / (outer**2)
                        + s.r.uniform(-4, 4)
                    )
                    at = V([x, row, height]) @ rot(direction)
                    logs.append(
                        twig(
                            s,
                            f"Char_{j:03}",
                            L,
                            d,
                            a,
                            s.r.uniform(-0.19, 0.157),
                            at,
                            small and s.r.random() < 0.54,
                        )
                    )
                    j += 1
                    start += L + s.r.uniform(-0.4, 3.5)
    else:
        lit = kind == "burning"
        for j, L in enumerate([79.0, 48.0, 30.5, 58.3, 71.0, 41.0]):
            p = [
                [-23, 33, 0],
                [51, 30, 0],
                [-56, -22, 0],
                [5, -18, 0],
                [67, -25, 0],
                [-9, 9, 0],
            ][j]
            a = [0.13, -0.317, 0.41, -0.56, -1.11, -0.416][j]
            tag = "Wood_%02d" % j
            logs.append(
                twig(
                    s,
                    tag,
                    L,
                    [28, 21, 18, 23, 24, 14][j],
                    a,
                    0.056,
                    [0, 0, 0],
                    lit,
                    True,
                )
            )
            s.place(tag, p)
    s.details["pieces"] = logs
    return s
