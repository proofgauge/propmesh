"""Procedural surface helpers. Metres, +Z up and +Y forward."""

from dataclasses import dataclass
from functools import lru_cache
from math import cos, pi, sin

import numpy as np

V = np.asarray
X, Y, Z = np.eye(3)


def unit(x):
    return x / np.maximum(1e-12, np.linalg.norm(x, axis=-1, keepdims=True))


def rx(t):
    c, s = cos(t), sin(t)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


def ry(t):
    c, s = cos(t), sin(t)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def rz(t):
    c, s = cos(t), sin(t)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


def frame(z):
    z = unit(z)
    a = unit(np.cross(Y if abs(z[1]) < 0.9 else X, z))
    return np.stack((a, np.cross(z, a), z), axis=1)


def sat(a):
    return np.clip(a, 0, 1)


def cubic(t):
    return t * t * (3 - 2 * t)


def smooth(a, b, x):
    return cubic(sat((x - a) / (b - a)))


def mix(a, b, t):
    return a + (b - a) * t


def signed_pow(x, n):
    return np.sign(x) * np.abs(x) ** n


@lru_cache(None)
def faces(h, w):
    i = np.arange(h * w).reshape(h, w)[:-1, :-1].ravel()
    return (
        np.stack((i, i + 1, i + w, i + w, i + 1, i + w + 1), 1)
        .reshape(-1, 3)
        .astype("i")
    )


def normals(p, f):
    n = np.zeros_like(p, dtype=float)
    a, b, c = p[f].transpose(1, 0, 2)
    v = np.cross(b - a, c - a)
    for k in range(3):
        np.add.at(n, f[:, k], v)
    return unit(n)


@dataclass
class Piece:
    node: str
    mat: str
    p: np.ndarray
    n: np.ndarray
    f: np.ndarray


class Model:
    def __init__(self, root):
        self.root = root
        self.node = root
        self.parts = []

    def add(self, p, f, m, n=None):
        p = np.array(p, "f").reshape(-1, 3)
        f = np.array(f, "i").reshape(-1, 3)
        if n is None:
            n = normals(p, f)
        self.parts.append(Piece(self.node, m, p, V(n, "f").reshape(-1, 3), f))

    def panel(self, p, m, closed=False):
        p = V(p)
        f = faces(*p.shape[:2])
        n = normals(p.reshape(-1, 3), f).reshape(p.shape)
        if closed:
            n[:, 0] = n[:, -1] = unit(n[:, 0] + n[:, -1])
        self.add(p, f, m, n)

    def quad(self, a, b, c, d, m):
        self.panel([[a, b], [d, c]], m)

    def box(self, c, size, m, R=None):
        pts = CUBE * V(size) * 0.5
        self.add(
            c + (pts if R is None else pts @ R.T), CF, m, CN if R is None else CN @ R.T
        )

    def oval(self, c, r, m, R=None, n=20, b=10, power=1.0):
        a, t = np.meshgrid(
            np.linspace(0, 2 * pi, n + 1), np.linspace(-pi * 0.5, pi * 0.5, b + 1)
        )
        p = signed_pow(
            np.stack((np.cos(t) * np.cos(a), np.cos(t) * np.sin(a), np.sin(t)), 2),
            power,
        ) * V(r)
        self.panel(c + (p if R is None else p @ R.T), m, True)

    def spin(self, c, axis, profile, m, n=20, floor=None):
        a = np.linspace(0, 2 * pi, n + 1)[None, :]
        t, r = V(profile).T
        p = np.stack(
            [
                r[:, None] * np.cos(a),
                r[:, None] * np.sin(a),
                np.broadcast_to(t[:, None], (len(t), n + 1)),
            ],
            2,
        )
        p = c + p @ frame(axis).T
        if floor is not None:
            p[:, :, 2] = np.maximum(floor, p[:, :, 2])
        self.panel(p, m, True)

    def rod(self, a, b, r, m, n=10, end=None, caps=True):
        a, b = V(a), V(b)
        d = b - a
        l = np.linalg.norm(d)
        if l < 1e-8:
            return
        profile = [(0, r), (l, r if end is None else end)]
        if caps:
            profile = [(0, 0), *profile, (l, 0)]
        self.spin(a, d, profile, m, n)

    def line(self, points, r, m, n=7):
        p = np.array(points)
        axis = unit(np.gradient(p, axis=0))
        u = np.empty_like(axis)
        u[0] = frame(axis[0])[:, 0]
        for i in range(1, len(u)):
            x = u[i - 1] - axis[i] * np.dot(axis[i], u[i - 1])
            u[i] = unit(x) if np.linalg.norm(x) > 1e-6 else frame(axis[i])[:, 0]
        v = np.cross(axis, u)
        a = np.linspace(0, 2 * pi, n + 1)[None, :, None]
        self.panel(
            p[:, None] + r * (u[:, None] * np.cos(a) + v[:, None] * np.sin(a)), m, True
        )

    def ring(self, c, axis, r, w, m, n=28, b=8):
        a = np.linspace(0, 2 * pi, b + 1)
        self.spin(c, axis, np.stack((w * np.sin(a), r + w * np.cos(a)), 1), m, n)


def sides(t, span):
    p, q = np.meshgrid(t, t)
    l = []
    for j in range(3):
        for sign in (-1, 1):
            grid = np.stack([p, q * sign, np.full_like(p, sign * span)], axis=2)
            l.append(np.roll(grid, j, axis=2).reshape(-1, 3))
    f = faces(len(t), len(t))
    return np.concatenate(l), np.concatenate([f + i * len(t) ** 2 for i in range(6)])


CUBE, CF = sides([-1.0, 1.0], 1.0)
CN = unit(np.repeat(CUBE.reshape(6, 4, 3).mean(1), 4, axis=0))
