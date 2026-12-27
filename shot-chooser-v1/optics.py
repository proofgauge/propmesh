"""Perspective camera with 36 mm horizontal gate. All image coordinates have origin at top left."""

import ctypes as C
from pathlib import Path

import numpy as np
from loader import V, Z, scene, unit

GATE = 36.0
RATIO = 16 / 9


def axes(cam):
    f = unit(V(cam["aim"]) - V(cam["eye"]))
    right = unit(np.cross(f, Z))
    if np.linalg.norm(right) < 0.8 or cam["mm"] <= 0:
        raise ValueError("Camera must be levelable with positive focal length")
    return f, right, np.cross(right, f)


def project(cam, points):
    f, r, u = axes(cam)
    p = V(points) - cam["eye"]
    depth = p @ f
    k = cam["mm"] / GATE / np.maximum(0.01, depth)
    return np.stack([0.5 + (p @ r) * k, 0.5 - (p @ u) * k * RATIO, depth], -1)


def pack(cam, width, center):
    f, r, u = axes(cam)
    pitch = GATE / cam["mm"] / width
    sun = unit(V(cam["sun"]))
    light = cam["tone"] == "light"
    point = V(cam.get("source", center + sun * (1.95 if light else 2.38)))
    return V(
        [
            cam["eye"],
            f,
            r * pitch,
            u * pitch,
            sun,
            center,
            point,
            [1 if light else -1, cam.get("spot_gain", 1), 0],
        ],
        "f",
    )


def anchors(person):
    h = person.get("height", 1.7)
    return V(person["at"]) + Z * h * V([0, 0.48, 0.765, 0.927, 1.0])[:, None]


class Stage:
    def __init__(self, row, folder):
        self.row = row
        self.v, self.f, self.atlas, self.lead = scene(row, folder)
        self.person = row["people"][self.lead - 1]
        self.points = anchors(self.person)
        self.center = self.points[2]
        lib = C.CDLL(str(Path(__file__).with_name("libdraft.so").resolve()))
        ptr = C.c_void_p
        n = C.c_int
        lib.prepare.argtypes = [ptr, n, ptr, n, ptr]
        lib.prepare.restype = ptr
        lib.release.argtypes = [ptr]
        lib.render.argtypes = [ptr, ptr, n, n, n, n, n, ptr, ptr, ptr]
        lib.probe.argtypes = [ptr, ptr, n, ptr]
        lib.release.restype = lib.render.restype = lib.probe.restype = None
        self.lib = lib
        self.ptr = lib.prepare(
            self.v.ctypes.data, len(self.v), self.f.ctypes.data, len(self.f), self.atlas.ctypes.data
        )
        if not self.ptr:
            raise RuntimeError("Unable to prepare Embree scene")

    def probe(self, lines):
        rays = np.ascontiguousarray(lines, "f").reshape(-1, 2, 3)
        out = np.empty((len(rays), 2), "f")
        self.lib.probe(self.ptr, rays.ctypes.data, len(rays), out.ctypes.data)
        return out

    def render(self, cams, width=448, aa=1, quick=False):
        if not cams or width < 32 or width > 4096 or not 1 <= aa <= 4:
            raise ValueError("Check frame count, width and samples")
        poses = np.stack([pack(camera, width, self.center) for camera in cams])
        shape = (len(cams), round(width / RATIO), width)
        rgb = np.empty((*shape, 3), "u1")
        ids = np.empty(shape, "u1")
        z = np.empty(shape, "f")
        self.lib.render(
            self.ptr,
            poses.ctypes.data,
            len(cams),
            width,
            shape[1],
            aa,
            int(quick),
            rgb.ctypes.data,
            ids.ctypes.data,
            z.ctypes.data,
        )
        return list(zip(rgb, ids, z, strict=True))

    def __enter__(self):
        return self

    def __exit__(self, *_):
        if self.ptr:
            self.lib.release(self.ptr)
            self.ptr = None
