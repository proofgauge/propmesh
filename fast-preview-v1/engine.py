"""Small CPU preview, camera and light dictionaries, numpy output in native units."""

import ctypes as C
import os
import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from gltf import V, Z, parse, unit
from PIL import Image


def load():
    name = {"win32": "preview.dll", "darwin": "libpreview.dylib"}.get(sys.platform, "libpreview.so")
    folder = Path(__file__).resolve().parent
    path = next(
        (
            f
            for f in [folder / name, folder / "build" / name, folder / "build" / "Release" / name]
            if f.exists()
        ),
        None,
    )
    if path is None:
        raise FileNotFoundError("Build preview.cpp first")
    dll = C.CDLL(str(path))
    ptr, n = C.c_void_p, C.c_int
    for fn, out, args in [
        ("create", ptr, [n]),
        ("attach", n, [ptr, ptr, n, ptr, n, ptr, n, n, ptr, n]),
        ("update", None, [ptr, n, ptr]),
        ("commit", n, [ptr]),
        ("release", None, [ptr]),
        ("positions", ptr, [ptr, n]),
        ("draw", None, [ptr, ptr, ptr, n, n] + [ptr] * 6 + [n]),
    ]:
        getattr(dll, fn).restype = out
        getattr(dll, fn).argtypes = args
    return dll


def camera(cam, w):
    eye = V(cam["eye"], float)
    f = unit(V(cam["aim"]) - eye)
    r = unit(np.cross(f, cam.get("up", Z)))
    if np.linalg.norm(r) < 0.9 or cam["mm"] <= 0:
        raise ValueError("Invalid camera or up")
    return V(
        [
            eye,
            f,
            r,
            np.cross(r, f),
            [w * cam["mm"] / cam.get("sensor", 36), cam.get("near", 0.015), cam.get("far", 2000)],
        ],
        "f",
    )


def lighting(settings):
    sun = unit(V(settings.get("sun", [0.75, -0.8, 1.0])))
    radius = settings.get("radius", 0.012)
    tangent = unit(np.cross(sun, Z if abs(sun[2]) < 0.98 else [1, 0, 0])) * radius
    return V(
        [
            sun,
            settings.get("color", [0.79, 0.693, 0.52]),
            settings.get("sky", [0.159, 0.184, 0.22]),
            tangent,
            np.cross(sun, tangent),
            settings.get("lamp", [0] * 3),
            settings.get("power", [0] * 3),
            [radius, int("lamp" in settings), settings.get("ao", 0.75)],
        ],
        "f",
    )


def ptr(x):
    return x.ctypes.data


@dataclass
class Frame:
    rgb: np.ndarray
    depth: np.ndarray
    object: np.ndarray
    person: np.ndarray
    flow: np.ndarray
    sun: np.ndarray

    @classmethod
    def empty(cls, w, h):
        def alloc(dt, n=1):
            return np.empty((h, w, n) if n > 1 else (h, w), dt)

        return cls(alloc("u1", 3), alloc("f"), alloc("u4"), alloc("u2"), alloc("f", 2), alloc("f"))

    def save(self, stem):
        p = Path(stem)
        p.parent.mkdir(exist_ok=True, parents=True)
        Image.fromarray(self.rgb).save(str(p) + ".png")
        np.savez_compressed(str(p) + ".npz", **vars(self))

    def panels(self):
        x, y = self.flow.transpose(2, 0, 1)
        hsv = np.stack(
            [
                ((np.arctan2(y, x) / np.pi * 0.5 + 1) % 1) * 255,
                np.full_like(x, 223),
                np.minimum(255, np.hypot(x, y) * 47),
            ],
            -1,
        ).astype("u1")
        wheel = Image.frombytes("HSV", self.depth.shape[::-1], hsv.tobytes()).convert("RGB")

        def labels(array):
            return np.stack(
                [(array.astype("u4") * k) % 251 for k in (117, 61, 183)], axis=2
            ).astype("u1")

        def grey(x):
            return np.repeat(np.uint8(255 * x)[:, :, None], 3, axis=2)

        return np.vstack(
            [
                np.hstack(
                    [
                        self.rgb,
                        grey((self.depth > 0) / (1 + self.depth * 0.193)),
                        labels(self.object),
                    ]
                ),
                np.hstack([labels(self.person), V(wheel), grey(self.sun)]),
            ]
        )


class Library:
    def __init__(self, root):
        self.root = Path(root)
        self.contents = {}
        self.reads = 0

    def get(self, name):
        path = (self.root / name).resolve()
        if path not in self.contents:
            self.contents[path] = parse(path)
            self.reads += 1
        return self.contents[path]


class Scene:
    def __init__(self, lib, items, workers=None):
        self.lib = lib
        self.items = items
        self.dll = load()
        self.handle = self.dll.create(
            max(1, min(workers or int(os.getenv("PREVIEW_WORKERS", 4)), 64))
        )
        self.old = None
        self.assets = []
        self.states = []
        self.mapping = {}
        self.triangles = 0
        self.next_id = 1
        try:
            for item in items:
                a = lib.get(item["file"])
                self.assets.append(a)
                base = self.next_id
                self.next_id += len(a.nodes)
                actor = int(item.get("person", 0))
                if not 0 <= actor < 65536:
                    raise ValueError("Person ID must fit uint16")
                for i, node in enumerate(a.nodes):
                    if "mesh" in node:
                        self.mapping[base + i] = [item["file"], node.get("name", i), actor]
                m = a.matrices(item, 0)
                self.states.append((m, False))
                self.dll.attach(
                    self.handle,
                    ptr(a.v),
                    len(a.v),
                    ptr(a.f),
                    len(a.f),
                    ptr(a.rgb),
                    base,
                    actor,
                    ptr(m),
                    int("animation" in item),
                )
                self.triangles += len(a.f)
            self.commit()
        except BaseException:
            self.close()
            raise

    def commit(self):
        if self.dll.commit(self.handle):
            raise RuntimeError("Embree scene build failed")

    def pose(self, t):
        for i, (a, settings) in enumerate(zip(self.assets, self.items, strict=True)):
            if "animation" not in settings:
                continue
            m = a.matrices(settings, t)
            prior, moved = self.states[i]
            change = not np.array_equal(m, prior)
            if change or moved:
                self.dll.update(self.handle, i, ptr(m) if change else None)
            self.states[i] = (m, change)
        self.commit()

    def positions(self, i):
        if not self.handle:
            raise RuntimeError("Closed scene")
        n = len(self.assets[i].v)
        raw = (C.c_float * (6 * n)).from_address(self.dll.positions(self.handle, i))
        return np.ctypeslib.as_array(raw).reshape(n, 6).copy()

    def draw(self, cam, light, t=0, size=(640, 360), cut=False, reuse=True):
        if not self.handle:
            raise RuntimeError("Closed scene")
        w, h = size
        if not 8 <= w <= 8192 or not 8 <= h <= 8192:
            raise ValueError("Invalid size")
        self.pose(t)
        c = camera(cam, w)
        reset = self.old is None or cut or self.old[0] != size
        pair = np.stack([c, c if reset else self.old[1]])
        key = lighting(light)
        if not np.isfinite(pair).all() or not np.isfinite(key).all():
            raise ValueError("Invalid setup")
        same = not reset and np.array_equal(c, self.old[1]) and np.array_equal(key, self.old[2])
        self.old = (size, c, key)
        out = Frame.empty(w, h)
        self.dll.draw(
            self.handle,
            ptr(pair),
            ptr(key),
            w,
            h,
            *[ptr(a) for a in vars(out).values()],
            int(reuse and same),
        )
        if reset:
            out.flow.fill(0)
        return out

    def close(self):
        if self.handle:
            self.dll.release(self.handle)
            self.handle = None

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()
