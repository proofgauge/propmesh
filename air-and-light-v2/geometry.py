"""Light air from a linear RGB image and radial depth. Cameras use a 36 mm sensor."""

import numpy as np


def unit(v):
    v = np.asarray(v, float)
    norm = np.linalg.norm(v)
    if norm < 1.0e-9:
        raise ValueError("zero direction")
    return v / norm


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
    for i, j in zip(p, a, strict=True):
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

        def axis(n, values, pad=pad):
            u = np.arange(n)
            d = np.maximum(values.min() - u, u - values.max())
            a = np.clip((d - 1) / pad, 0.0, 1.0)
            return a * a * (3 - 2 * a)

        g = np.minimum(
            g,
            minimum + (1 - minimum) * np.maximum(axis(len(g), y)[:, None], axis(g.shape[1], x)),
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


def clip(eye, d, group, near, far):
    """Intersect camera-ray distances with the v1 convex planes."""
    a, b = near.copy(), far.copy()
    for plane in np.asarray(group, dtype="f"):
        bias = eye @ plane[:3] + plane[3]
        slope = d @ plane[:3]
        par = abs(slope) <= 1.0e-7
        hit = np.divide(-bias, slope, out=np.zeros_like(slope), where=~par)
        np.maximum(a, hit, out=a, where=slope > 1.0e-7)
        np.minimum(b, hit, out=b, where=slope < -1.0e-7)
        if bias < 0:
            b[par] = 0
    return a, b


def visible(points, frame, depth):
    """Sun depth map, with the same four depth comparisons as v1."""
    if not depth.size:
        return 1.0
    u, v, t = ((points - frame[0]) @ frame[1:].T).T
    u = u - 0.5
    v = v - 0.5
    n = len(depth)
    mask = (u >= 0) & (v >= 0) & (u < n - 1) & (v < n - 1)
    x = np.clip(u, 0, n - 2).astype("i")
    y = np.clip(v, 0, n - 2).astype("i")
    a, b = u - x, v - y

    def sample(i, j):
        return ease(0.5 + (depth[j, i] - t) * 12.5)

    return np.where(
        mask,
        (1 - b) * ((1 - a) * sample(x, y) + a * sample(x + 1, y))
        + b * ((1 - a) * sample(x, y + 1) + a * sample(x + 1, y + 1)),
        0.0,
    ).astype("f")


def sphere(eye, ray, near, far, light):
    # Integrate only the chord inside the sphere, never the infinite line.
    offset = light[:3] - eye
    t = ray @ offset
    r = min(1.0, light[3])
    d2 = np.maximum(0.0, offset @ offset - t * t)
    chord = np.sqrt(np.maximum(0.0, r * r - d2))
    a = np.maximum(near - t, -chord)
    b = np.minimum(far - t, chord)
    scale = np.sqrt(d2 + 0.0144 * r * r)
    energy = np.maximum(0.0, np.arctan(b / scale) - np.arctan(a / scale))
    fade = ease((r * r - d2) / (0.82 * r * r))
    return (r / scale) * fade * energy * np.exp(-d2 * 2.65 / (r * r))


def trace(fx):
    h, w = fx.z.shape
    eye, front, right, up = fx.cam
    # Store lengths and RGB only. Avoid an H*W*pane-count temporary.
    path = np.zeros(h * w, "f")
    glow = np.zeros((h * w, 3), "f")
    indoor = np.zeros(h * w, bool)
    step = np.float32(36 / (fx.lens * w))
    # The projected penumbra is evaluated at fixed locations along each ray.
    # There is no random per-frame resampling or full-frame mist.
    for start in range(0, h * w, 65536):
        sl = slice(start, min(start + 65536, h * w))
        q = np.arange(sl.start, sl.stop)
        x = ((q % w + 0.5 - w * 0.5) * step).astype("f")
        y = ((h * 0.5 - q // w - 0.5) * step).astype("f")
        d = front + x[:, None] * right + y[:, None] * up
        d /= np.linalg.norm(d, axis=1)[:, None]
        z = fx.z.ravel()[sl]
        a, b = clip(eye, d, fx.box, np.full(len(q), 0.001, "f"), np.full(len(q), 1.0e6, "f"))
        indoor[sl] = (z >= a) & (z <= b + 0.055)
        np.minimum(z, b, out=b)
        for lamp in fx.lamps:
            glow[sl] += sphere(eye, d, a, b, lamp)[:, None] * lamp[4:]
        for pane in fx.panes:
            lo, hi = clip(eye, d, pane, a, b)
            k = np.flatnonzero(hi > lo)
            if len(k) == 0:
                continue
            dist = hi[k] - lo[k]
            ray = d[k]
            # Different densities in the light, fixed in world space. Partial
            # occlusion from window bars, shutters, furniture and foliage.
            n = 8 if fx.dep.size else 3
            density = np.zeros(len(k), "f")
            for s in range(n):
                t = lo[k] + dist * ((s + 0.5) / n)
                p = eye + ray * t[:, None]
                xx, yy, zz = p.T
                ridges = np.sin(1.71 * xx + 2.13 * yy - 2.33 * zz)
                motes = np.cos(5.81 * zz + 3.34 * yy + 1.17 * xx + 1.22 * ridges)
                density += visible(p, fx.axes, fx.dep) * (0.76 + 0.21 * ridges + 0.159 * motes)
            path[sl][k] += density / n * dist * np.exp(-0.048 * (lo[k] + hi[k]))
    return path.reshape(h, w), glow.reshape(h, w, 3), indoor.reshape(h, w)
