"""Adaptive indoor scattering for linear RGB and first-surface distance in metres."""

import json
from pathlib import Path

import numpy as np
from geometry import balance, camera, ease, eddy, matte, plane_distance, trace, visible, volume


class Air:
    def __init__(self, cfg, z, ids=None, *, shadow=None):
        self.cfg = cfg
        self.z = np.ascontiguousarray(z, dtype="f")
        self.h, self.w = self.z.shape
        if not self.z.size or not np.all(self.z > 0) or not np.isfinite(self.z).all():
            raise ValueError("use positive finite far depth for the sky")
        self.cam = camera(cfg)
        self.lens = float(cfg["lens"])
        if self.lens <= 0 or not np.isfinite(self.lens):
            raise ValueError("lens")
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
        frame, dep = shadow if shadow is not None else (np.zeros((4, 3)), np.empty((0, 0)))
        self.axes = np.ascontiguousarray(frame, dtype="f")
        self.dep = np.ascontiguousarray(dep, dtype="f")
        if self.axes.shape != (4, 3) or self.dep.shape != (len(dep), len(dep)):
            raise ValueError("sun map shape")

        if self.dep.size and (
            len(self.dep) < 2 or not np.isfinite(self.axes).all() or not np.isfinite(self.dep).all()
        ):
            raise ValueError("tiny shadow map")
        if ids is not None:
            self.guard[np.asarray(ids) != 0] = 0
        if (
            not np.isfinite(self.cam).all()
            or not np.isfinite(self.lamps).all()
            or np.any(self.lamps[:, 4:] < 0)
        ):
            raise ValueError("invalid camera or light")
        self.lamps[:, 3] = np.minimum(self.lamps[:, 3], 1.0)
        self.color = np.array(cfg.get("beam_color", [1.0, 0.781, 0.447]), "f")
        if self.color.shape != (3,) or not np.isfinite(self.color).all() or min(self.color) < 0:
            raise ValueError("beam color")
        self.path, self.glow, self.indoor = trace(self)
        lo, hi = np.reshape(cfg["bounds"], (2, 3))
        r = np.random.default_rng(cfg.get("seed", 704))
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
            q *= visible(np.asarray(p, "f"), self.axes, self.dep)
        tint = q[:, None] * self.color
        for v in self.lamps:
            d = np.linalg.norm(p - v[:3], axis=1) / v[3]
            tint += v[4:] * ease((1 - d) / 0.574)[:, None]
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
        energy = self.power * (0.046 + 0.075 * self.radius / 0.0053) * ease((z - 0.32) / 0.614)
        data = np.column_stack(
            (x, y, np.linalg.norm(p - self.cam[0], axis=1), radius, energy, tint)
        )
        return np.ascontiguousarray(data[good], dtype="f")

    def static_particles(self):
        """Conservative culling for a fixed shot without passing actors."""
        import copy

        other = copy.copy(self)
        # The trigonometric drift is no larger than 0.153, 0.095, 0.218 m
        # per axis. All normals in the pane equations have unit length.
        reach = 0.30
        take = np.zeros(len(self.spawn), bool)
        for pane in self.panes:
            take |= plane_distance(self.spawn, pane).min(1) >= -reach
        for v in self.lamps:
            take |= np.linalg.norm(self.spawn - v[:3], axis=1) <= v[3] + reach
        o, f, r, u = self.cam
        rel = self.spawn - o
        slope = 36.0 / self.lens / self.w
        z = rel @ f + reach
        take &= (z > 0.32) & (abs(rel @ r) < reach + (self.w * 0.5 + 5) * slope * z)
        take &= abs(rel @ u) < reach + (self.h * 0.5 + 5) * slope * z
        for key in ("spawn", "phase", "freq", "radius", "power"):
            setattr(other, key, getattr(self, key)[take])
        return other

    def prepare(self, rgb):
        """Decide once for a still plate. Rebuild on scene/camera changes."""
        return Plate(self, rgb)

    def frame(self, rgb, t=0.0, strength=0.74, actors=(), *, dust=True, tint=None):
        return self.prepare(rgb).frame(t, strength, actors, dust=dust, tint=tint)


class Plate:
    """Frame-independent photometry and spatial support. No global state."""

    def __init__(self, air, rgb):
        self.fx = air
        self.rgb = np.array(rgb, dtype="f", order="C", copy=True)
        if self.rgb.shape != (*air.z.shape, 3) or not np.isfinite(self.rgb).all():
            raise ValueError("expected finite H x W x 3")
        y = self.rgb @ np.array([0.2126, 0.7152, 0.0722], "f")
        med = float(np.median(y))
        support = (air.path > 1e-4) & air.indoor
        count = int(support.sum())
        dark = int(np.count_nonzero(support & (y < med)))
        ratio = dark / max(1, count)
        # Both tests use the original frame. Fraction is measured before
        # masking bright walls to avoid treating every image as dark.
        low_light = float(ease((0.088 - med) / 0.043))
        beam_gate = float(ease((ratio - 0.5) / 0.118)) * low_light
        point_gate = float(ease((0.048 - med) / 0.025))
        # A white wall or a bright object remains unchanged even if the
        # rest of the room is black. Ease at the edges, never lift blacks.
        local = ease((0.115 - y) / 0.077) * ease((y + 0.002) / 0.006) * air.guard
        self.beam = support & (local > 0) & (beam_gate > 0)
        self.lamp = (air.glow.max(2) > 0) & (local > 0) & (point_gate > 0)
        self.active = self.beam | self.lamp
        self.apply = bool(self.active.any())
        self.stats = dict(
            median=med,
            support=count,
            darker=dark,
            fraction=ratio,
            shaft=bool(self.beam.any()),
            lamp=bool(self.lamp.any()),
            apply=self.apply,
        )
        self.gain = (local * np.maximum(beam_gate * self.beam, point_gate * self.lamp)).astype("f")
        if not self.apply:
            return
        self.idx = np.flatnonzero(self.active)
        self.base = self.rgb.reshape(-1, 3)[self.idx]
        path = air.path.ravel()[self.idx]
        q = local.ravel()[self.idx, None]
        flux = (1 - np.exp(-path * 1.12)) ** 1.345
        self.sun = (
            (flux[:, None] * air.color)
            * q
            * self.beam.ravel()[self.idx, None]
            * (beam_gate * 0.407 * air.scale)
        )
        self.flame = (
            air.glow.reshape(-1, 3)[self.idx] * q * (point_gate * 0.012 * air.scale)
        ).astype("f")
        self.sun = self.sun.astype("f")
        self.phase = (
            self.idx % air.w * 8.4 / air.w + self.idx // air.w * 4.8 / air.h + path * 0.8
        ).astype("f")

    def frame(self, t=0.0, strength=0.74, actors=(), *, dust=True, tint=None):
        if not 0 <= strength <= 1 or not np.isfinite(t):
            raise ValueError("strength or time")
        out = self.rgb.copy()
        if strength == 0 or not self.apply:
            return out
        target = out.reshape(-1, 3)
        if self.stats["shaft"]:
            wave = 1 + 0.067 * np.sin(self.phase - 0.71 * float(t))
            target[self.idx] = self.base + (wave * strength)[:, None] * self.sun
        if self.stats["lamp"]:
            pulse = float(1 + 0.051 * np.sin(2.51 * t) + 0.032 * np.sin(1.735 * t + 0.71))
            base = target[self.idx] if self.stats["shaft"] else self.base
            target[self.idx] = base + (strength * pulse) * self.flame
        if dust:
            self.add_dust(out, self.fx.particles(t, actors, tint), strength)
        return out

    def add_dust(self, out, particles, strength):
        if not len(particles):
            return
        x, y, d, r, power = particles[:, :5].T
        h, w = self.fx.z.shape
        yy, xx = np.mgrid[-2:3, -2:3].reshape(2, -1, 1)
        u = xx + x.astype("i")
        v = yy + y.astype("i")
        k = (u >= 0) & (v >= 0) & (u < w) & (v < h)
        if not np.any(k):
            return
        _, j = np.nonzero(k)
        u, v = u[k], v[k]
        rr = ((u + 0.5 - x[j]) ** 2 + (v + 0.5 - y[j]) ** 2) / r[j] ** 2
        weight = np.maximum(0.0, 1.0 - rr) ** 2 * ease((self.fx.z[v, u] - d[j]) / 0.087)
        weight *= self.gain[v, u] * power[j] * (strength * self.fx.scale * 0.691)
        np.add.at(out, (v, u), weight[:, None] * particles[j, 5:])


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


def load(config, image, shadow=None):
    cfg = json.loads(Path(config).read_text(encoding="utf8"))
    depth = None
    if shadow is not None:
        with np.load(shadow, allow_pickle=False) as m:
            depth = (m["frame"], m["depth"])
    with np.load(image, allow_pickle=False) as f:
        air = Air(cfg, f["z"], f.get("ids"), shadow=depth)
        return air, np.asarray(f["rgb"], "f")
