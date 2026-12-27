"""Light air from a linear RGB image and radial depth. Cameras use a 36 mm sensor."""

import ctypes as C, json
from pathlib import Path
from functools import lru_cache
import numpy as np

ROOT = Path(__file__).resolve().parent


def unit(v):
    v = np.asarray(v, float)
    norm = np.linalg.norm(v)
    if norm < 1.0e-9:
        raise ValueError("zero direction")
    return v / norm


@lru_cache
def engine():
    api = C.CDLL(str(ROOT / "work/air.so"))
    for fun in (api.trace, api.apply_air, api.grains, api.shine):
        fun.restype = None
    return api


def ptr(v):
    assert v.flags["C_CONTIGUOUS"]
    return C.c_void_p(v.ctypes.data)


def camera(cfg):
    o = np.array(cfg["eye"])
    f = unit(np.subtract(cfg["look"], o))
    right = unit(np.cross(f, cfg.get("up", [0, 0, 1])))
    return np.array([o, f, right, np.cross(right, f)], dtype="f")


def opening(points, sun):
    p = np.array(points, float)
    c = p.mean(0)
    if len(p) < 3:
        raise ValueError("at least three corners")
    a = np.roll(p, -1, axis=0)
    v = np.cross(p - c, a - c).sum(0)
    area = 0.5 * np.linalg.norm(v)
    norm = unit(v)
    if norm @ sun < 0:
        norm = -norm
    if norm @ sun < 0.001 or np.max(abs((p - c) @ norm)) > 0.0001:
        raise ValueError("opening must be flat and face sunlight")
    planes = [[*-norm, norm @ c]]
    for i, j in zip(p, a):
        n = unit(np.cross(j - i, sun))
        if n @ (c - i) < 0:
            n = -n
        if np.min((p - i) @ n) < -0.00001:
            raise ValueError("split concave opening into convex panes")
        planes.append([*n, -n @ i])
    return np.array(planes), area


def volume(cfg):
    lo, hi = np.array(cfg["bounds"], float).reshape(2, 3)
    bounds = []
    for j, e in enumerate(np.eye(3)):
        bounds.extend([[*e, -lo[j]], [*-e, hi[j]]])
    if min(hi - lo) <= 0:
        raise ValueError("empty room")
    groups = []
    area = 0.0
    for p in cfg.get("apertures", []):
        result, size = opening(p, unit(cfg["sun"]))
        groups.append(result)
        area += size
    return np.array(bounds), groups, area


def balance(bounds, area):
    lo, hi = np.array(bounds).reshape(2, 3)
    # Suppress long bright paths in large spaces and through broad windows.
    return (1 + np.linalg.norm(hi - lo) * 0.033 + area * 0.101) ** -1


def matte(labels):
    # Linear index pass. 1 = head, 2 = writing; include a small protected margin.
    # A solid rectangular falloff can also be supplied for overlaid captions.
    g = np.ones(labels.shape, "f")
    for code, minimum in [(1, 0.11), (2, 0.038)]:
        y, x = np.nonzero(labels == code)
        if not len(x):
            continue
        pad = 0.026 * labels.shape[1]

        def axis(n, values):
            u = np.arange(n)
            d = np.maximum(values.min() - u, u - values.max())
            a = np.clip((d - 1) / pad, 0.0, 1.0)
            return a * a * (3 - 2 * a)

        g = np.minimum(
            g,
            minimum
            + (1 - minimum) * np.maximum(axis(len(g), y)[:, None], axis(g.shape[1], x)),
        )
    return np.ascontiguousarray(g, dtype="f")


def plane_distance(p, planes):
    return p @ planes[:, :3].T + planes[:, 3]


def ease(a):
    t = np.clip(a, 0.0, 1.0)
    return t * t * (3 - 2 * t)


def eddy(p, t, actors):
    # Offsets are bounded and differentiable. An actor entry has a reference
    # position, velocity, and the time at which the position was measured.
    drift = np.zeros_like(p)
    for a in actors:
        v = np.array(a["velocity"])
        c = np.array(a["point"]) + (t - a["time"]) * v
        d = p - c
        span = np.array([0.59, 0.59, 0.78])
        pressure = np.exp(-np.square(d / span).sum(axis=1))
        q = pressure[:, None] * np.tanh(np.linalg.norm(v) * 2)
        drift += q * (np.cross([0.0, 0.0, 1.0], d) * 0.194 + 0.054 * v)
    return drift


class Air:
    def __init__(self, cfg, z, ids=None, *, spacing=0, shadow=None):
        self.cfg = cfg
        self.z = np.ascontiguousarray(z, dtype="f")
        self.h, self.w = self.z.shape
        if not np.all(self.z > 0) or not np.isfinite(self.z).all():
            raise ValueError("use positive finite far depth for the sky")
        self.cam = camera(cfg)
        self.lens = float(cfg["lens"])
        if self.lens <= 0 or spacing < 0:
            raise ValueError("lens/spacing")
        self.guard = np.ones_like(self.z) if ids is None else matte(np.asarray(ids))
        if self.guard.shape != self.z.shape:
            raise ValueError("index pass dimensions")
        self.box, self.panes, self.area = volume(cfg)
        self.scale = balance(cfg["bounds"], self.area)
        self.lamps = np.array(
            [[*v["point"], v["radius"], *v["color"]] for v in cfg.get("lamps", [])],
            dtype="f",
        ).reshape(-1, 7)
        if np.any(self.lamps[:, 3] <= 0):
            raise ValueError("lamp radius")
        pp = np.vstack([self.box] + self.panes).astype("f")
        count = np.array(list(map(len, self.panes)), dtype="i")
        frame, dep = (
            shadow if shadow is not None else (np.zeros((4, 3)), np.empty((0, 0)))
        )
        self.axes = np.ascontiguousarray(frame, dtype="f")
        self.dep = np.ascontiguousarray(dep, dtype="f")
        if self.axes.shape != (4, 3) or self.dep.shape != (len(dep), len(dep)):
            raise ValueError("sun map shape")
        self.maps = np.empty((self.h, self.w, 7), "f")
        engine().trace(
            self.w,
            self.h,
            ptr(self.cam),
            C.c_float(self.lens),
            ptr(self.z),
            ptr(pp),
            len(count),
            ptr(count),
            len(self.lamps),
            ptr(self.lamps),
            int(cfg.get("mist", False)),
            C.c_float(spacing),
            len(self.dep),
            ptr(self.axes),
            ptr(self.dep),
            ptr(self.maps),
        )
        lo, hi = np.reshape(cfg["bounds"], (2, 3))
        r = np.random.default_rng(cfg["seed"])
        n = min(18000, int(24 * np.prod(hi - lo)))
        spawn = [r.uniform(lo, hi, (n, 3))]
        for a in self.lamps:
            spawn.append(a[:3] + r.normal(size=(int(487 * a[3]), 3)) * a[3] * 0.546)
        self.spawn = np.vstack(spawn)
        n = len(self.spawn)
        self.phase = r.uniform(0, 2 * np.pi, (n, 3))
        self.freq = r.uniform(0.291, 0.897, (n, 3))
        self.radius = 0.00125 + 0.00405 * r.random(n) ** 3
        self.power = 0.23 + 0.82 * r.random(n) ** 2

    def positions(self, t, actors=()):
        p = self.spawn + np.sin(self.phase + self.freq * t) * [0.047, 0.054, 0.039]
        p += np.sin(self.phase[:, [1, 2, 0]] + self.freq[:, [1, 2, 0]] * 0.441 * t) * [
            0.106,
            0.041,
            0.097,
        ]
        if len(self.lamps):
            p[:, 2] += 0.082 * np.sin(t * 0.481 + self.phase[:, 1])
        if actors:
            p += eddy(p, t, actors)
        return p

    def energy(self, p):
        q = np.zeros(len(p))
        for group in self.panes:
            q += ease(plane_distance(p, group).min(axis=1) / 0.099)
        if len(self.dep):
            pts = np.ascontiguousarray(p, dtype="f")
            values = np.empty(len(pts), "f")
            engine().shine(
                len(pts),
                ptr(pts),
                len(self.dep),
                ptr(self.axes),
                ptr(self.dep),
                ptr(values),
            )
            q *= values
        tint = q[:, None] * [1.0, 0.841, 0.592]
        for v in self.lamps:
            d = np.linalg.norm(p - v[:3], axis=1) / v[3]
            tint += v[4:] * ((ease((1.22 - d) / 0.682))[:, None])
        return tint * ease(plane_distance(p, self.box).min(axis=1) / 0.094)[:, None]

    def project(self, p):
        o, f, r, u = self.cam
        d = p - o
        z = d @ f
        m = (self.lens * self.w / 36) / np.maximum(0.001, z)
        return self.w * 0.5 + (d @ r) * m, self.h * 0.5 - (d @ u) * m, z, m

    def particles(self, t, actors=(), tint=None):
        p = self.positions(t, actors)
        x, y, z, m = self.project(p)
        if tint is None:
            tint = self.energy(p)
        good = (
            (tint.max(axis=1) > 0)
            & (z > 0.32)
            & (x > -4)
            & (x < self.w + 4)
            & (y > -4)
            & (y < self.h + 4)
        )
        # Average diameter stays below three display pixels at 720p.
        radius = 1.07 + np.minimum(0.99 * self.w / 1280, self.radius * m)
        energy = (
            self.power
            * (0.046 + 0.075 * self.radius / 0.0053)
            * ease((z - 0.32) / 0.614)
        )
        data = np.column_stack(
            (x, y, np.linalg.norm(p - self.cam[0], axis=1), radius, energy, tint)
        )
        return np.ascontiguousarray(data[good], dtype="f")

    def frame(self, rgb, t=0.0, strength=0.74, actors=(), *, dust=True, tint=None):
        if not 0 <= strength <= 1:
            raise ValueError("strength must lie in 0..1")
        rgb = np.ascontiguousarray(rgb, dtype="f")
        if rgb.shape != (*self.z.shape, 3):
            raise ValueError("RGB dimensions")
        if strength == 0:
            return rgb.copy()
        out = np.empty_like(rgb)
        gain = strength * self.scale
        pulse = 1 + 0.071 * np.sin(t * 2.51) + 0.043 * np.sin(t * 1.735 + 0.71)
        engine().apply_air(
            self.w,
            self.h,
            ptr(self.maps),
            ptr(rgb),
            ptr(self.guard),
            C.c_float(gain),
            C.c_float(
                0.212 * (1 + 0.045 * np.sin(0.894 * t) if tint is not None else 1.0)
            ),
            C.c_float(t),
            C.c_float(pulse),
            ptr(out),
        )
        if dust:
            particles = self.particles(t, actors, tint)
            particles[:, 4] *= gain
            engine().grains(
                self.w,
                self.h,
                ptr(self.z),
                ptr(self.guard),
                len(particles),
                ptr(particles),
                ptr(out),
            )
        return out


def recipe(name):
    return json.loads((ROOT / "recipes" / (name + ".json")).read_text())


def load(name, folder="beauty", spacing=0):
    shadow = None
    path = ROOT / "work" / folder / (name + "-sun.npz")
    if path.exists():
        with np.load(path) as m:
            shadow = (m["frame"], m["depth"])
    with np.load(ROOT / "work" / folder / (name + ".npz")) as g:
        return Air(
            recipe(name), g["z"], g["ids"], spacing=spacing, shadow=shadow
        ), np.ascontiguousarray(g["rgb"])

    # The stream below is a separate API for sequences with advance notice
    # of both actor paths and lighting. Only a small lookahead is required.


def envelope(air, start, fps, count, actors=()):
    """Limit point transmittance before and after occlusion, never light a dark point."""
    delay = max(1, round(0.25 * fps))
    q = 1.0 / delay
    times = np.arange(-delay, count + delay) / fps + start
    weights = np.array([air.energy(air.positions(t, actors)) for t in times], dtype="f")
    for j in range(1, len(weights)):
        np.minimum(weights[j], weights[j - 1] + q, out=weights[j])
    for j in range(len(weights) - 2, -1, -1):
        np.minimum(weights[j], weights[j + 1] + q, out=weights[j])
    return weights[delay : delay + count]
