"""Millimetres, Z up. Grids run left to right and top to bottom."""

from dataclasses import dataclass
from functools import lru_cache

import numpy as np

from surface import slab

V = np.asarray
X, Y, Z = np.eye(3)
tau = 2 * np.pi


def unit(a):
    return a / np.maximum(1e-10, np.linalg.norm(a, axis=-1, keepdims=True))


def grid(nx, ny):
    return np.meshgrid(np.linspace(0, 1, nx + 1), np.linspace(0, 1, ny + 1))


def xyz(*values):
    return np.stack(np.broadcast_arrays(*values), -1)


def axes(p):
    dv, du = np.gradient(p, axis=(0, 1))
    return unit(np.cross(dv, du)), unit(du)


@dataclass
class Part:
    name: str
    mat: object
    p: np.ndarray
    n: np.ndarray
    t: np.ndarray
    uv: np.ndarray
    f: np.ndarray


PALETTE = {
    "desk": ("604031", 0.62, 0),
    "board": ("925632", 0.64, 0),
    "rule": ("cb975e", 0.7, 0),
    "hide": ("773e29", 0.75, 0),
    "binding": ("50251e", 0.66, 0),
    "strap": ("9c4a29", 0.72, 0),
    "bronze": ("b07c3d", 0.36, 0.81),
    "steel": ("8e9491", 0.39, 0.79),
    "char": ("2e2119", 0.86, 0),
    "ink": ("0e0d0b", 0.13, 0),
    "pot": ("39332d", 0.32, 0.21),
    "reed": ("d7ad67", 0.62, 0),
    "pumice": ("d1b8a0", 0.92, 0),
    "fired": ("9c472e", 0.87, 0),
    "seal": ("ac472b", 0.78, 0),
    "leaf": ("d6bb88", 0.9, 0),
    "flesh": ("b08954", 0.93, 0),
    "cut": ("ab7641", 0.93, 0),
    "linen": ("ca965c", 0.88, 0),
    "cord": ("8e532b", 0.9, 0),
    "blood": ("6d2e1b", 0.81, 0),
}


@lru_cache(None)
def material(key):
    c, r, m = PALETTE[key]
    return slab(key, tuple(bytes.fromhex(c)), sum(map(ord, key)), r, m)


@lru_cache(200)
def tessellate(rows, cols):
    i = np.arange(rows * cols, dtype=np.int32).reshape(rows, cols)[:-1, :-1].ravel()
    return (i[:, None] + [0, cols, 1, 1, cols, cols + 1]).reshape(-1, 3)


class Scene:
    def __init__(self):
        self.parts = []

    def panel(self, name, m, p, repeat=(1, 1)):
        h, w = p.shape[:2]
        n, t = axes(p)
        if np.min(np.einsum("ijk,ijk->ij", n, n)) < 0.8:
            raise ValueError("Collapsed grid " + name)
        uv = xyz(*grid(w - 1, h - 1)) * repeat
        self.parts.append(
            Part(
                name,
                material(m) if isinstance(m, str) else m,
                p.reshape(-1, 3),
                n.reshape(-1, 3),
                t.reshape(-1, 3),
                uv.reshape(-1, 2),
                tessellate(h, w),
            )
        )

    def sheet(self, name, p, front, back, cut, thickness, n=None):
        if n is None:
            n, _ = axes(p)
        q = p - n * thickness
        self.panel(name, front, p)
        self.panel(name, back, q[:, ::-1])
        for a, b in [
            (p[0, ::-1], q[0, ::-1]),
            (p[-1], q[-1]),
            (p[:, 0], q[:, 0]),
            (p[::-1, -1], q[::-1, -1]),
        ]:
            self.panel(name, cut, np.stack([a, b]))

    def box(self, name, m, c, size, R=np.eye(3), repeat=(1, 1)):
        for i in range(3):
            a, b, d = np.roll((np.diag(size) @ R.T) * 0.5, i, axis=0)
            for k in (-1, 1):
                self.panel(
                    name,
                    m,
                    V(c)
                    + k * d
                    + np.stack([[-a * k + b, a * k + b], [-a * k - b, a * k - b]]),
                    repeat,
                )

    def turn(self, name, m, a, b, profile, n=20, aspect=1):
        # A profile is a list of (distance along segment as fraction, radius).
        a = V(a)
        b = V(b)
        axis = unit(b - a)
        x = unit(np.cross(Y if abs(axis[1]) < 0.9 else X, axis))
        y = np.cross(axis, x)
        angle = np.linspace(0, tau, n + 1)
        circle = np.cos(angle[:, None]) * x + aspect * np.sin(angle[:, None]) * y
        self.panel(
            name,
            m,
            np.stack([a + (b - a) * s + r * circle for s, r in reversed(profile)]),
        )

    def rod(self, name, m, a, b, r, n=12, end=None):
        t = r if end is None else end
        self.turn(
            name,
            m,
            a,
            b,
            [
                (0, 0.003),
                (0, r * 0.93),
                (0.022, r),
                (0.978, t),
                (1, t * 0.93),
                (1, 0.003),
            ],
            n,
        )

    def string(self, name, m, p, r, n=8):
        d = unit(np.gradient(V(p), axis=0))
        k = np.eye(3)[np.argmin(np.max(abs(d), axis=0))]
        x = unit(np.cross(d, k))
        y = np.cross(d, x)
        u = np.linspace(0, tau, n + 1)[None, :, None]
        q = V(p)[:, None, :] + r * (
            x[:, None, :] * np.cos(u) + y[:, None, :] * np.sin(u)
        )
        self.panel(name, m, q[::-1])

    def oval(self, name, m, c, size, n=20, wear=0):
        u, v = grid(n, n // 2)
        a = u * tau
        b = (0.5 - v) * 3.137
        scale = 1 + wear * (
            np.cos(5 * a + 2 * b)
            + 0.56 * np.sin(3 * a + 6 * b)
            + 0.53 * np.cos(13 * a + 10 * b)
        )
        self.panel(
            name,
            m,
            c
            + xyz(np.cos(a) * np.cos(b), np.sin(a) * np.cos(b), np.sin(b))
            * size
            * scale[:, :, None],
        )

    def move(self, first, R, c):
        for part in self.parts[first:]:
            part.p = part.p @ R.T + c
            part.n = part.n @ R.T
            part.t = part.t @ R.T
