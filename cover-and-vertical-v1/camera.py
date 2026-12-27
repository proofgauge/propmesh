import ctypes as C
import json
from functools import lru_cache
from pathlib import Path

import numpy as np
from numpy import cos, sin
from stage import V, actor, place, rgb


@lru_cache(None)
def library():
    lib = C.CDLL(str(Path(__file__).resolve().with_name("scenery.so")))
    lib.paint.restype = None
    i = C.c_int
    p = C.c_void_p
    lib.paint.argtypes = [i, i, p, p, p, i, p, p, p, i, p, p]
    return lib


def camera(target, yaw, pitch, distance, height, center, size):
    a, b = np.deg2rad([yaw, pitch])
    fw = V([-sin(a) * cos(b), cos(a) * cos(b), -sin(b)])
    r = V([cos(a), sin(a), 0.0])
    lens = size[1] * distance / height
    return V(
        [target - fw * distance, r, np.cross(r, fw), fw, [lens, *np.multiply(size, center)]], "f"
    )


def project(points, cam, size):
    q = (points - cam[0]) @ cam[1:4].T
    if np.min(q[:, 2]) < 0.02:
        raise ValueError("Camera intersects subject")
    return (q[:, :2] / q[:, 2:] * [1, -1] * cam[4, 0] + cam[4, 1:]) / size


def rect(x):
    return np.r_[x.min(0), x.max(0)]


def mesh_join(a, b):
    p, f, c, k = a
    u, t, d, h = b
    return np.vstack([p, u]), np.vstack([f, t + len(p)]), np.vstack([c, d]), np.concatenate([k, h])


class Scene:
    def __init__(self, person, place_data, light, build_person=actor, build_place=place):
        self.person = person
        self.site = place_data
        self.light = light
        self.place = build_place(place_data).arrays()
        self.build_person = build_person
        self.water = place_data["setting"] == "lake"

    def subject(self, t, offset):
        g, target = self.build_person(self.person, t)
        return g.arrays(offset), target + offset

    def image(self, arrays, cam, t, size):
        w, h = size
        rgb_out = np.empty((h, w, 3), "u1")
        ids = np.zeros((h, w), "i")
        v, f, c, k = mesh_join(arrays, self.place)
        light = self.light
        environment = [
            *[rgb(x) for x in light["palette"]],
            light["direction"],
            light["sun"],
            [light["radius"], t, int(self.water)],
        ]
        par = [
            np.ascontiguousarray(x, d)
            for x, d in zip(
                [cam, environment, v, f, c, k], ["f", "f", "f", "i", "f", "i"], strict=True
            )
        ]
        if (
            par[0].shape != (5, 3)
            or par[1].shape != (9, 3)
            or par[2].shape != (len(v), 3)
            or par[3].shape != (len(k), 3)
            or par[4].shape != par[3].shape
            or par[5].shape != (len(k),)
            or not all(np.isfinite(v).all() for v in par)
            or par[3].min() < 0
            or par[3].max() >= len(v)
            or not 8 <= w <= 8192
            or not 8 <= h <= 8192
        ):
            raise ValueError("Malformed stage, camera or lights")
        a, b, e, f, d, g = (x.ctypes.data for x in par)
        library().paint(
            w, h, a, b, e, len(v), f, d, g, len(k), rgb_out.ctypes.data, ids.ctypes.data
        )
        return rgb_out, ids


def example(n):
    data = json.loads(Path("examples.json").read_text())[n]
    return Scene(data["person"], data["place"], data["light"])
