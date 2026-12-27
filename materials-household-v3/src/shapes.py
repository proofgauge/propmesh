"""Geometry in millimetres. Z up, nominal origin at the centre of the base."""

from maps import MAPS, ROOT
import numpy as np, json, struct
from numpy import array as V, cos, sin, pi
from collections import defaultdict
from functools import lru_cache

X, Y, Z = np.eye(3)
(
    CLAY,
    WOOD,
    ROCK,
    REED,
    LINEN,
    METAL,
    HIDE,
    BREAD,
    FRUIT,
    CHAR,
    BONE,
    POLISH,
    IRON,
    GLAZE,
) = range(14)
END, EDGE, BASE, ASH, GLASS = 15, 16, 17, 18, 19
NAMES = MAPS[:11] + [
    "worn",
    "iron",
    "slip",
    "emitter",
    "rings",
    "edge",
    "fired",
    "ember",
    "glass",
]
TEX = [*range(11), 1, 5, 0, 0, 11, 5, 12, 13, 10]
SPAN = [
    144,
    228,
    101,
    127,
    45,
    144,
    87,
    105,
    39,
    62,
    54,
    191,
    148,
    139,
    40,
    1,
    73,
    128,
    1,
    148,
]
ROUGH = [
    0.873,
    0.715,
    0.84,
    0.852,
    0.953,
    0.406,
    0.643,
    0.974,
    0.814,
    0.97,
    0.561,
    0.275,
    0.534,
    0.417,
    1.0,
    0.801,
    0.201,
    0.874,
    0.981,
    0.164,
]
METALNESS = (
    [0.0] * 5 + [0.66] + [0.0] * 6 + [0.745, 0.0, 0.0, 0.0, 0.875, 0.0, 0.0, 0.0]
)
clay = V([0.631, 0.215, 0.074])
earth = V([0.376, 0.139, 0.056])
sand = V([0.847, 0.546, 0.284])
ivory = V([0.921, 0.805, 0.584])
oak = V([0.445, 0.213, 0.083])
wood = V([0.285, 0.124, 0.043])
walnut = V([0.16, 0.055, 0.019])
fiber = V([0.675, 0.46, 0.217])
rust = V([0.36, 0.101, 0.026])
coal = V([0.032, 0.028, 0.025])
brass = V([0.547, 0.311, 0.116])
oxidized = V([0.068, 0.195, 0.128])
patina = V([0.51, 0.239, 0.071])
steel = V([0.064, 0.061, 0.061])
bright = V([0.51, 0.518, 0.492])
leather = V([0.183, 0.061, 0.025])
stone = V([0.518, 0.455, 0.354])
GOLD, SILVER, CARBON, CUT, SOFT, HOT, MARBLE = range(20, 27)
NAMES += ["gold", "silver", "twig", "cut", "hide", "fissure"] + MAPS[19:]
TEX += [14, 14, 15, 16, 17, 18] + list(range(19, 27))
SPAN += [148, 46, 57, 1, 77, 52] + [1] * 8
ROUGH += [0.268, 0.376, 0.989, 0.982, 0.714, 0.98] + [0.284] * 8
METALNESS += [1.0, 0.983, 0.0, 0.0, 0.0, 0.0] + [0.0] * 8


def lin(a, b, n):
    return np.linspace(a, b, n + 1)


def xyz(*a):
    return np.stack(np.broadcast_arrays(*a), axis=-1)


def unit(a):
    return a / np.maximum(1.0e-12, np.linalg.norm(a, axis=-1, keepdims=True))


def rot(angle):
    return V([[cos(angle), sin(angle), 0], [-sin(angle), cos(angle), 0], [0, 0, 1]])


def col(a, b, w):
    return V(a) + (V(b) - a) * np.asarray(w)[..., None]


def clip(a):
    return np.clip(a, 0, 1)


@lru_cache(None)
def triangles(m, n):
    j = np.arange(m * n).reshape(m, n)[:-1, :-1].reshape(-1, 1)
    return np.vstack([j + [0, 1, n + 1], j + [0, n + 1, n]])


def gl(p):
    return p[..., [0, 2, 1]] * [1, 1, -1]


def join(chunks):
    offset = 0
    vs = []
    fs = []
    for v, f in chunks:
        vs.append(v)
        fs.append(f + offset)
        offset += len(v)
    return np.vstack(vs), np.vstack(fs)


class Shape:
    def __init__(self, idx, age=0.63, seed=17, far=False):
        self.variant = (seed - 17) % 5
        self.patina = False
        self.idx = idx
        self.seed = seed
        self.age = age
        self.far = far
        self.name = "Body"
        self.details = {}
        self.origins = {}
        self.r = np.random.default_rng(10009 * idx + seed)
        self.phase = self.r.uniform(-pi, pi, 8)
        self.tint = self.r.uniform(0.53, 1.27, 3)
        self.groups = defaultdict(list)

    def res(self, a, b):
        return b if self.far else a

    def grid(self, k, p, u, v, c, n=None):
        if n is None:
            a, b = np.gradient(p, axis=(1, 0))
            n = unit(np.cross(a, b))
            weak = np.linalg.norm(n, axis=-1) < 0.8
            n[weak] = Z
        uv = np.stack(np.broadcast_arrays(u, v), axis=-1) / SPAN[k] + self.r.uniform(
            0, 3, 2
        )
        if k in (END, ASH, CUT) or k >= MARBLE:
            uv = np.stack(np.broadcast_arrays(u, v), axis=-1) + 0.5
        original = c
        c = np.broadcast_to(c, p.shape)
        # Variation in finish, grain, soot and contact polish is retained in the file.
        t = self.phase
        dots = sin((p @ V([0.667, 0.578, 0.439])) + t[2]) * sin(
            p[..., 0] * 0.393 + p[..., 2] * 0.61 + t[5]
        )
        marks = 0.043 * dots + 0.041 * cos(p @ V([0.083, 0.21, 0.11]) + t[4])
        adj = 1 + marks - self.age * 0.074
        c = c * adj[..., None] * (0.53 + 0.47 * self.tint)
        if k in (METAL, IRON) and self.patina:
            w = clip(
                0.483 * sin(0.31 * p[..., 0] + t[0])
                + 0.46 * cos(0.55 * p[..., 1] + 0.39 * p[..., 2] + t[2])
                + 0.39 * dots
                - 0.31
            )
            c = col(c, oxidized if k == METAL else rust, 0.9 * w * self.age)
        if k >= MARBLE or k in (HOT, GOLD, SILVER, CUT, CARBON):
            c = np.broadcast_to(original, p.shape)
        vtx = np.concatenate([p, n, uv, c], axis=2).reshape(-1, 11)
        self.groups[self.name, k].append((vtx, triangles(*p.shape[:2])))

    def pot(
        self,
        profile,
        c=clay,
        k=CLAY,
        n=72,
        l=20,
        o=(0, 0, 0),
        axes=None,
        xy=(1, 1),
        fn=None,
        wear=1.0,
    ):
        radii, z = V(profile, float).T
        length = np.r_[0, np.hypot(np.diff(radii), np.diff(z)).cumsum()]
        a, d = np.meshgrid(lin(0, 2 * pi, self.res(n, l)), length)
        z = np.broadcast_to(z[:, None], a.shape).copy()
        r = np.maximum(0.012, radii[:, None]) * np.ones_like(a)
        t = self.phase
        h = max(np.ptp(z), 0.2)
        g = (z - z.min()) / h
        r *= 1 + wear * (
            0.016 * cos(2 * a + t[0])
            + 0.009 * sin(5 * a + t[1] + g * 1.8)
            + 0.003 * cos(9 * a + g * 7 + t[3])
        )
        z += (
            wear
            * h
            * (0.006 * sin(4 * a + t[6]) + 0.004 * sin(a * 7 + t[0]))
            * g
            * clip(r / radii.max() * 1.2)
        )
        # One broad lip knock plus two narrow edge nicks.
        chip = np.zeros_like(a)
        for j in [1, 3, 4]:
            chip += np.exp(-(1 - cos(a - t[j])) * ([0, 44, 0, 171, 296][j]))
        chip = clip(chip) * self.age * wear * clip((g - 0.854) * 7)
        z -= 0.054 * h * chip
        r *= 1 - 0.047 * chip
        tint = np.broadcast_to(c, (*a.shape, 3)).copy()
        tint *= (
            1
            + self.age
            * (
                0.127 * sin(3 * a + t[0] + g)
                + 0.063 * sin(13 * a - t[4] + g * 8)
                + 0.051 * cos(d * 0.57)
            )[..., None]
            * clip(r / radii.max() * 2)[..., None]
        )
        if k in (CLAY, GLAZE):
            tint = col(tint, sand, 0.636 * chip)
        if fn is not None:
            r, z, tint = fn(a, g, r, z, tint)
        p = xyz(r * cos(a) * xy[0], r * sin(a) * xy[1], z)
        if axes is not None:
            p = p @ axes
        if k in (CLAY, GLAZE, WOOD, POLISH):
            # Polar coordinates on the wall. Cap regions use a Cartesian chart.
            rim = max(1.0, radii.max())
            flat = np.abs(np.diff(radii)) > 2.29 * np.abs(
                np.diff(V(profile, float)[:, 1])
            )
            flat &= np.minimum(radii[1:], radii[:-1]) < rim * 0.899
            steps = [0, *list(np.where(flat[1:] != flat[:-1])[0] + 1), len(flat)]
            for start, end in zip(steps, steps[1:]):
                sl = slice(start, end + 1)
                if flat[start]:
                    u = r[sl] * cos(a[sl])
                    v = r[sl] * sin(a[sl])
                    if k in (CLAY, GLAZE):
                        paint = col(
                            tint[sl],
                            np.mean(tint[sl], axis=1)[:, None],
                            clip(1.0 - 1.54 * r[sl] / rim),
                        )
                        self.grid(BASE, p[sl] + o, u, v, paint)
                    else:
                        self.grid(
                            END, p[sl] + o, u * 0.46 / rim, v * 0.46 / rim, tint[sl]
                        )
                elif k in (WOOD, POLISH):
                    self.grid(k, p[sl] + o, d[sl], a[sl] * rim, tint[sl])
                else:
                    self.grid(k, p[sl] + o, a[sl] * rim, d[sl], tint[sl])
        elif self.idx in [1, 6, 8, 13, 14, 19, 22] and axes is None:
            # A shallow dish needs cartesian grain across its floor.
            self.grid(
                k, p + o, 1.02 * p[..., 0] + 0.178 * z, p[..., 1] + 0.151 * z, tint
            )
        else:
            self.grid(k, p + o, a * radii.max(), d, tint)

    def ball(self, o, r, c, k, n=18, l=7, noise=0.012, axes=None, fn=None):
        n = self.res(n, l)
        u, v = np.meshgrid(lin(0, 2 * pi, n), lin(-1.5701, 1.5701, max(3, n // 2)))
        b = cos(v)
        t = self.r.uniform(-pi, pi)
        dist = 1 + noise * (
            b * sin(3 * u + t + 3 * v)
            + 0.57 * b * cos(5 * u + t + 4 * v)
            + 0.37 * sin(6 * v + t)
        )
        p = xyz(b * cos(u), b * sin(u), sin(v)) * dist[..., None] * r
        tint = np.broadcast_to(c, p.shape).copy()
        if fn is not None:
            p, tint = fn(p, tint, u, v)
        if axes is not None:
            p = p @ axes
        if self.idx in [2, 28]:
            self.grid(
                k,
                p + o,
                p[..., 0] + 0.12 * p[..., 2],
                p[..., 1] - 0.23 * p[..., 2],
                tint,
            )
        else:
            self.grid(k, p + o, u * r[0], v * r[2], tint)

    def box(self, o, d, c, k=WOOD, bevel=0.116, axes=None, n=4):
        # The roundover is measured per axis to keep it visible on thin lips.
        n = self.res(n, 1)
        a = lin(-1, 1, n)
        if n > 2:
            a[1:-1] = lin(-1 + bevel, 1 - bevel, n - 2)
        u, v = np.meshgrid(a, a)
        for i, p in enumerate(
            [
                xyz(u, v, 1),
                xyz(u, -v, -1),
                xyz(1, u, v),
                xyz(-1, -u, v),
                xyz(-u, 1, v),
                xyz(u, -1, v),
            ]
        ):
            R = V(d) * 0.5
            core = p.clip(-1 + bevel, 1 - bevel)
            norm = unit((p - core) / R)
            if n == 1:
                norm = np.broadcast_to([Z, -Z, X, -X, Y, -Y][i], p.shape)
            p = (core + unit(p - core) * bevel) * R
            if n == 1:
                p = p / (1 - bevel + bevel / np.sqrt(3))
            if axes is not None:
                p = p @ axes
                norm = norm @ axes
            A, B = [(0, 1), (0, 1), (1, 2), (1, 2), (0, 2), (0, 2)][i]
            if k in (WOOD, POLISH):
                longest = np.argmax(R)
                if longest not in [A, B]:
                    self.grid(END, p + o, u * 0.452, v * 0.452, V(c) * 0.866, norm)
                elif R[A] >= R[B]:
                    self.grid(k, p + o, u * R[A], v * R[B], c, norm)
                else:
                    self.grid(k, p + o, v * R[B], u * R[A], c, norm)
            else:
                self.grid(k, p + o, u * R[A], v * R[B], c, norm)

    def cord(self, path, r, c, k=WOOD, n=10, l=5, ratio=1.0, up=None, cap=True):
        p = V(path, dtype=float)
        N = self.res(n, l)
        tangent = unit(np.gradient(p, axis=0))
        if up is None:
            up = Z if np.max(abs(tangent[:, 2])) < 0.995 else Y
        if np.max(abs(tangent @ up)) > 0.9999:
            up = unit(V([0.421, 0.518, 0.775]))
        u = unit(np.cross(tangent, up))
        v = np.cross(tangent, u)
        d = np.r_[0, np.linalg.norm(np.diff(p, axis=0), axis=-1).cumsum()]
        r = np.broadcast_to(r, (len(p),))
        m = r.max()
        c = np.broadcast_to(c, (len(p), 3))
        if cap:
            d = np.r_[-r[0], d, d[-1] + r[-1]]
            r = np.r_[0.01 * r[0], r, 0.01 * r[-1]]
            p, u, v, c = [np.vstack([a[0], a, a[-1]]) for a in (p, u, v, c)]
        a, h = np.meshgrid(lin(0, 2 * pi, N), d)
        b = (
            p[:, None]
            + (r[:, None] * cos(a))[..., None] * u[:, None]
            + (r[:, None] * sin(a) * ratio)[..., None] * v[:, None]
        )
        if k in (WOOD, POLISH) and cap:
            for sl, t in [(slice(0, 2), 0), (slice(-2, None), -1)]:
                x = cos(a[sl]) * r[sl, None] / r[t] * 0.0046
                y = sin(a[sl]) * r[sl, None] / r[t] * 0.0046
                self.grid(END, b[sl], x, y, c[sl, None, :] * 0.886)
            self.grid(k, b[1:-1], h[1:-1], a[1:-1] * m, c[1:-1, None, :])
        elif k in (WOOD, POLISH, REED):
            self.grid(k, b, h, a * m, c[:, None, :])
        else:
            self.grid(k, b, a * m, h, c[:, None, :])

    def ring(self, o, r, w, c, k, xy=(1, 1), n=36, l=11, axes=None):
        t = lin(0, 2 * pi, self.res(n, l))
        p = xyz(xy[0] * r * cos(t), xy[1] * r * sin(t), 0)
        up = Z
        if axes is not None:
            p = p @ axes
            up = axes[2]
        self.cord(p + o, w, c, k, 7, 4, up=up, cap=False)

    def fitted(self):
        result = {}
        for name, chunks in self.groups.items():
            v, f = join(chunks)
            v[:, :3] *= 0.001
            result[name] = (v, f)
        return result

    def place(self, name, offset, angle=0.0, floor=True, scale=1.0):
        items = [
            q for (key, k), chunks in self.groups.items() if key == name for q in chunks
        ]
        z = min(v[:, 2].min() for v, f in items) if floor else 0
        for v, f in items:
            v[:, :3] = (v[:, :3] - Z * z) @ rot(angle) * scale + offset
            v[:, 3:6] = v[:, 3:6] @ rot(angle)
        self.origins[name] = V(offset) * 0.001
