"""Image-space evidence from camera rays. Pixel units always refer to the input view."""

from pathlib import Path
import ctypes as C
import numpy as np
from glb import V, Z, unit

lib = C.CDLL(str(Path(__file__).with_name("pixels.so")))
paint = lib.paint
I = C.c_int
P = C.c_void_p
paint.restype = None
paint.argtypes = [P, I, P, I, P, I, I, I, I, I, P, P]
INF = np.float32(1.0e12)


def crop(a, b):
    x, y, u, v = a
    i, j, k, l = b
    return max(x, i), max(y, j), min(u, k), min(v, l)


def positive(box):
    return box[2] > box[0] and box[3] > box[1]


def sub(a, b):
    return np.s_[b[1] - a[1] : b[3] - a[1], b[0] - a[0] : b[2] - a[0]]


class View:
    def __init__(self, cam, meta, parts):
        w, h = self.w, self.h = int(cam.get("width", 960)), int(cam.get("height", 540))
        if min(w, h) < 32 or max(w, h) > 4096 or w * h > 9_000_000:
            raise ValueError("image size out of bounds")
        self.eye = V(cam["eye"], float)
        d = unit(V(cam["target"]) - self.eye)
        r = unit(np.cross(d, V(cam.get("up", Z), float)))
        if np.linalg.norm(r) < 0.99:
            raise ValueError("degenerate camera basis")
        u = unit(np.cross(r, d))
        angle = np.radians(cam.get("roll", 0))
        r, u = r * np.cos(angle) + u * np.sin(angle), u * np.cos(angle) - r * np.sin(
            angle
        )
        self.axes = V([r, u, d])
        self.roll = np.degrees(np.arctan2(r[2], u[2]))
        self.near = cam.get("near", 0.02)
        self.focal = h / (2 * np.tan(np.radians(cam.get("vfov", 36)) / 2))
        lamp = meta.get("light", {})
        self.source = unit(V(lamp.get("to_light", [-0.362, -0.768, 1.11]), float))
        self.exposure = lamp.get("exposure", 1)
        self.cfg = V(
            [
                self.eye,
                r,
                u,
                d,
                [w / 2, h / 2, self.focal],
                [self.near, lamp.get("ambient", 0.38), lamp.get("direct", 0.78)],
                self.source,
            ],
            "f",
        )
        if not np.isfinite(self.cfg).all() or self.near <= 0 or self.focal <= 0:
            raise ValueError("invalid camera")
        self.id = np.full((h, w), -1, "i")
        self.z = np.full((h, w), INF, "f")
        self.rgb = np.full(
            (h, w, 3), V(lamp.get("sky", [0.364, 0.474, 0.549]), "f"), "f"
        )
        self.whole = (0, 0, w, h)
        self.parts = parts
        self.shapes = {}
        self.cache = {}
        self.hit_pixels = {}
        self.resident = 0
        main = meta.get("main")
        self.main_z = np.full((h, w), INF, "f")
        for p in parts:
            self.shapes.setdefault(p.name, []).append(p)
            q = self.hull(p)
            p.frame = q
            p.box = crop(q, self.whole)
            if not positive(p.box):
                continue
            hit, energy = self.raster(p, p.box, False)
            z = hit[:, :, 0]
            block = sub(self.whole, p.box)
            visible = z < self.z[block]
            self.id[block][visible] = p.index
            self.z[block][visible] = z[visible]
            self.rgb[block][visible] = energy[visible, None] * p.color
            if main and p.actor == main:
                np.minimum(z, self.main_z[block], out=self.main_z[block])
        counts = np.bincount(self.id.ravel() + 1, minlength=len(parts) + 1)
        for p in parts:
            p.visible = int(counts[1 + p.index])
        self.rgb *= self.exposure
        self.gray = np.clip(self.rgb, 0, 1) @ V([0.2126, 0.7152, 0.0722], "f")
        self.bits = np.clip(np.sqrt(np.maximum(self.rgb, 0)) * 255, 0, 255).astype("u1")

    def project(self, pos):
        v = (V(pos) - self.eye) @ self.axes.T
        xy = V([self.w / 2, self.h / 2]) + self.focal * v[..., :2] * [
            1,
            -1,
        ] / np.maximum(v[..., 2:3], self.near)
        return np.concatenate((xy, v[..., 2:3]), -1)

    def hull(self, p):
        a, b = p.lo, p.hi
        xyz = V(
            [
                [x, y, z]
                for x in (a[0], b[0])
                for y in (a[1], b[1])
                for z in (a[2], b[2])
            ]
        )
        uv = self.project(xyz)
        if uv[:, 2].max() <= self.near:
            return (0, 0, 0, 0)
        if uv[:, 2].min() < self.near:
            return self.whole
        return tuple(
            np.r_[np.floor(uv[:, :2].min(0) - 1), np.ceil(uv[:, :2].max(0) + 1)].astype(
                int
            )
        )

    def raster(self, p, box, solid):
        x, y, r, b = box
        h, w = b - y, r - x
        hits = np.full((h, w, 4), INF, "f")
        energy = np.zeros((h, w), "f")
        paint(
            p.p.ctypes.data,
            len(p.p),
            p.f.ctypes.data,
            len(p.f),
            self.cfg.ctypes.data,
            w,
            h,
            x,
            y,
            int(solid),
            hits.ctypes.data,
            energy.ctypes.data,
        )
        return hits, energy

    def layers(self, p):
        if p.index not in self.cache:
            a = self.raster(p, p.box, True)[0]
            if self.resident + a.nbytes > 160000000:
                self.cache.clear()
                self.resident = 0
            self.cache[p.index] = a
            self.resident += a.nbytes
        return self.cache[p.index]

    def overlap(self, p, q, threshold):
        box = crop(p.box, q.box)
        if not positive(box) or not p.visible or not q.visible:
            return 0, 0, None
        ids = self.id[sub(self.whole, box)]
        see = (ids == p.index) | (ids == q.index)
        if not np.any(see):
            return 0, 0, None
        a = self.layers(p)[sub(p.box, box)]
        b = self.layers(q)[sub(q.box, box)]
        overlap = np.zeros(see.shape, "f")
        for k in (0, 2):
            for j in (0, 2):
                far = np.minimum(a[:, :, k + 1], b[:, :, j + 1])
                depth = far - np.maximum(a[:, :, k], b[:, :, j])
                ok = (a[:, :, k + 1] < INF) & (b[:, :, j + 1] < INF) & see
                np.maximum(overlap, depth, out=overlap, where=ok)
        # A garment may be a single-sided surface. Count it only where
        # its ray lies inside a closed layer of the body, past the tolerance.
        for obj, cloth, body in [(p, a, b), (q, b, a)]:
            if obj.role != "cloth":
                continue
            for k in (0, 2):
                dep = np.minimum(
                    cloth[:, :, 0] - body[:, :, k], body[:, :, k + 1] - cloth[:, :, 0]
                )
                valid = see & (cloth[:, :, 1] == INF) & (body[:, :, k + 1] < INF)
                np.maximum(overlap, dep, out=overlap, where=valid)
        yy, xx = np.nonzero(overlap > threshold)
        if not len(xx):
            return 0, 0, None
        self.hit_pixels.setdefault((p.name, q.name), []).append(
            (yy + box[1], xx + box[0])
        )
        return (
            len(xx),
            float(overlap.max()),
            [int(box[0] + np.median(xx)), int(box[1] + np.median(yy))],
        )

    def present(self):
        # Diagnostic contact shading only, excluded from luminance decisions.
        shade = np.ones_like(self.z)
        for k in (2, 5, 11):
            for ax in (0, 1):
                for d in (-k, k):
                    other = np.roll(self.z, d, axis=ax)
                    rel = (self.z - other) / np.maximum(self.z, 0.01)
                    shade -= 0.029 * ((rel > k * 0.0019) & (rel < 0.118))
        return (self.bits * shade[:, :, None]).astype("u1")
