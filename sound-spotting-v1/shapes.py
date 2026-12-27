"""Meters, Y up. Procedural surfaces for the four short films."""

import numpy as np
from math import sin, cos, pi
import ctypes as C
from pathlib import Path
from motions import CAMERAS

v = np.asarray
X, Y, Z = np.eye(3)


def unit(x):
    return x / np.maximum(1.0e-10, np.linalg.norm(x, axis=-1, keepdims=True))


def rx(a):
    return v([[1.0, 0, 0], [0, cos(a), -sin(a)], [0, sin(a), cos(a)]])


def ry(a):
    return v([[cos(a), 0, sin(a)], [0, 1, 0], [-sin(a), 0, cos(a)]])


def rz(a):
    return v([[cos(a), -sin(a), 0], [sin(a), cos(a), 0], [0, 0, 1]])


def axes(d):
    y = unit(v(d, float))
    z = unit(np.cross(X if abs(y[0]) < 0.92 else Y, y))
    return np.stack([np.cross(y, z), y, z], axis=1)


def color(code):
    return (v(list(bytes.fromhex(code))) / 255) ** 2.18 if isinstance(code, str) else code


def grid(n, m):
    i = np.arange(n * m).reshape(n, m)[:-1, :-1].ravel()
    return np.stack([i, i + 1, i + m, i + m + 1, i + m, i + 1], axis=1).reshape(-1, 3)


class Form:
    def __init__(self):
        self.i = 0
        self.v = []
        self.f = []

    def surface(self, p, n, mat, mode=0, at=None, R=None):
        f = grid(*p.shape[:2])
        p = p.reshape(-1, 3)
        n = n.reshape(-1, 3)
        rest = p.copy()
        if R is not None:
            p = p @ R.T
            n = n @ R.T
        if at is not None:
            p = p + at
        self.v.append(
            np.column_stack([p, n, np.broadcast_to(color(mat), p.shape), rest, np.full(len(p), mode)])
        )
        self.f.append(f + self.i)
        self.i += len(p)

    def insert(self, mesh, at, R=None):
        points, tri = mesh
        p = points.copy()
        if R is not None:
            p[:, :3] = p[:, :3] @ R.T
            p[:, 3:6] = p[:, 3:6] @ R.T
        p[:, :3] += at
        self.v.append(p)
        self.f.append(tri + self.i)
        self.i += len(p)

    def data(self):
        return np.ascontiguousarray(np.concatenate(self.v), "f"), np.ascontiguousarray(
            np.concatenate(self.f), "i"
        )

    def block(self, c, size, m, mode=0, edge=0.002, R=None):
        half = v(size) / 2
        edge = min(edge, min(half) * 0.6)
        for axis in range(3):
            i, j = (axis + 1) % 3, (axis + 2) % 3

            def coord(k):
                t = half[k]
                return [-t, -t + edge, t - edge, t] if edge > 0 else [-t, t]

            for sign in [-1, 1]:
                a, b = np.meshgrid(coord(i), coord(j))
                p = np.zeros((*a.shape, 3))
                p[:, :, axis] = sign * half[axis]
                p[:, :, i] = a
                p[:, :, j] = b
                if edge:
                    q = np.clip(p, edge - half, half - edge)
                    n = unit(p - q)
                    p = q + edge * n
                    n = unit(n * abs(n) ** 2)
                else:
                    n = p * 0
                    n[:, :, axis] = sign
                self.surface(p, n, m, mode, v(c), R)

    def lathe(self, c, profile, m, mode=0, n=60, R=None):
        y, r = v(profile).T
        a = np.linspace(0, 2 * pi, n + 1)
        p = np.stack(
            [
                np.outer(r, np.cos(a)),
                np.broadcast_to(y[:, None], (len(y), len(a))),
                np.outer(r, np.sin(a)),
            ],
            2,
        )
        d = unit(np.diff(v(profile), axis=0))
        dy, dr = unit(np.vstack([d[0], d[:-1] + d[1:], d[-1]])).T
        normals = np.stack(
            [
                np.outer(dy, np.cos(a)),
                np.broadcast_to(-dr[:, None], (len(dr), len(a))),
                np.outer(dy, np.sin(a)),
            ],
            2,
        )
        self.surface(p, normals, m, mode, v(c), R)

    def ball(self, c, r, m, mode=0, n=30, R=None):
        a, t = np.meshgrid(np.linspace(0, 2 * pi, n + 1), np.linspace(-pi / 2, pi / 2, n // 2 + 1))
        d = np.stack([np.cos(a) * np.cos(t), np.sin(t), np.sin(a) * np.cos(t)], -1)
        self.surface(d * r, unit(d / r), m, mode, v(c), R)

    def rod(self, a, b, r, m, mode=0, n=12):
        d = np.subtract(b, a)
        h = np.linalg.norm(d)
        self.lathe(
            a, [(0, 0), (0, r), (0.012 * h, r), (0.988 * h, r), (h, r), (h, 0)], m, mode, n, axes(d)
        )

    def ring(self, c, r, t, m, mode=0, R=None, n=40):
        u = np.linspace(0, 2 * pi, 11)
        self.lathe(c, list(zip(t * np.sin(u), r + t * np.cos(u))), m, mode, n, R)


def image(scene, idx, w, aa):
    h = w * 9 // 16
    assert w % 16 == 0
    pts, faces = scene
    eye, target, angle = CAMERAS[idx]
    camera = v([eye, target], dtype="f")
    im = np.empty((h, w, 3), dtype="u1")
    run = C.CDLL(str(Path(__file__).resolve().with_name("stage.so"))).picture
    p, i = C.c_void_p, C.c_int
    run.argtypes = [p, i, p, i, p, C.c_float, i, i, i, i, p]
    assert len(pts) > faces.max() and faces.min() >= 0 and pts.shape[1] == 13 and np.isfinite(pts).all()
    code = run(
        pts.ctypes.data,
        len(pts),
        faces.ctypes.data,
        len(faces),
        camera.ctypes.data,
        angle,
        idx,
        w,
        h,
        aa,
        im.ctypes.data,
    )
    if code:
        raise ValueError(code)
    return im
