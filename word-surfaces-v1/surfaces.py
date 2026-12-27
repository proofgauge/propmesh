"""In-place optical treatments of supplied RGB scenes. No fonts, assets or text layout."""

import cv2
import numpy as np


def _mix(a, b, m):
    return a + (b - a) * m[..., None]


def _sat(v):
    return np.clip(v, 0, 1)


def _rgb(v):
    return np.rint(255 * _sat(v)).astype("uint8")


def _field(h, w, dx, dy, seed):
    src = np.random.default_rng(seed).random(
        (max(2, round(h / dy)), max(2, round(w / dx))), dtype="f"
    )
    return cv2.resize(src, (w, h), interpolation=cv2.INTER_CUBIC) - 0.5


def _ink(frame, mask, seconds, exclude):
    if not np.isfinite(seconds):
        raise ValueError("finite time required")
    if frame.ndim != 3 or frame.shape[-1] != 3 or frame.dtype != np.uint8:
        raise ValueError("expected H x W x 3 uint8 sRGB")
    h, w = frame.shape[:2]
    if (
        mask.shape != (2 * h, 2 * w)
        or not np.isfinite(mask).all()
        or mask.min() < 0
        or mask.max() > 1
    ):
        raise ValueError("expected 2H x 2W alpha in [0,1]")
    a = cv2.resize(mask.astype("f", copy=False), (w, h), interpolation=cv2.INTER_AREA)
    if exclude is not None and (
        exclude.shape != (h, w)
        or np.any((cv2.dilate(a, np.ones((5, 5), np.uint8)) > 0) & (exclude != 0))
    ):
        raise ValueError("bad exclusion shape or label too close to protected subject")
    return frame.astype("f") / 255, a, h, w


def _drops(h, w, seed):
    # Sparse caps on the outside of the swept strokes
    rng = np.random.default_rng(seed)
    out = np.zeros((h, w), np.float32)
    for i, j in zip(
        rng.integers(w, size=h * w // 600), rng.integers(h, size=h * w // 600), strict=True
    ):
        k = rng.integers(1, 4).item()
        cv2.circle(out, (int(i), int(j)), k, -0.105, -1)
        cv2.circle(out, (int(i), int(j) - 1), k - 1, 0.045, -1)
        out[j, i] = 0.14
    return out


def glass(frame, mask, seconds, *, exclude=None):
    im, a, h, w = _ink(frame, mask, seconds, exclude)
    if not a.any():
        return frame.copy()
    y, x = np.indices((h, w), dtype="f")
    yy, xx = np.where(a > 0.0)
    u = (x - xx.mean().item()) / max(w * 0.2, np.ptp(xx).item() * 0.55)
    v = (y - yy.mean().item()) / max(h * 0.24, np.ptp(yy).item() * 0.74)
    grain = _field(h, w, 1, 1, 3)
    fog = _field(h, w, 56, 65, 11) * 0.25 + _field(h, w, 13, 14, 4) * 0.09
    # Radius and density at the periphery respond to the breath.
    pulse = 0.5 - 0.5 * np.cos(2 * np.pi * seconds / 6).item()
    radius = np.sqrt(u * u + v * v)
    mist = _sat(1.92 + 0.87 * pulse - radius + fog)
    near = cv2.distanceTransform((a == 0).astype("uint8"), cv2.DIST_L2, 3)
    mist = np.maximum(mist, _sat(1.29 - near / (h * 0.109) + fog * 0.35))
    drops = _drops(h, w, 15)
    outside = _mix(
        im,
        np.array([0.76, 0.82, 0.81], dtype="f") + (fog * 0.26 + grain * 0.083 + drops)[..., None],
        mist * 0.89,
    )
    # Transmission retains the scene gradients and high frequencies inside the clear paths.
    clear = im / (
        1 + 0.002 + cv2.max(cv2.max(im[:, :, 0], im[:, :, 1]), im[:, :, 2])[..., None] * 2.62
    )
    edge = cv2.dilate(a, np.ones((3, 3), "f")) - a
    outside += (edge * (0.095 * np.sin(x * 0.36) + 0.06) - 0.032 * np.roll(edge, 1, axis=0))[
        ..., None
    ]
    tracks = np.zeros_like(a)
    cols = np.nonzero(a.max(0) > 0.55)[0]
    if len(cols):
        for q, duration, delay in ((0.31, 0.19, 0.13), (0.79, 0.115, 0.32)):
            col = int(cols[round(q * (len(cols) - 1))])
            start = int(np.nonzero(a[:, col] > 0.55)[0][-1])
            phase = min(1, max(0, (seconds / 6 - delay) / 0.66))
            length = h * duration * (3 - 2 * phase) * phase**2
            region = np.s_[start : start + int(0.23 * h) + 6, max(0, col - 5) : col + 6]
            t = y[region] - start
            dist = x[region] - col - 0.74 * np.sin(t * 0.128)
            drop = np.hypot(dist, (t - length) * 0.68)
            track = _sat(1.45 - abs(dist)) * _sat(t) * _sat(length - t)
            tracks[region] += (
                -0.26 * track
                + 0.09 * _sat(1 - abs(dist - 1.7)) * _sat(t) * _sat(length - t)
                - 0.31 * _sat(2.6 - drop)
                + 0.45 * _sat(1.6 - np.hypot(dist + 0.5, t - length + 0.7))
            )
    return _rgb(_mix(outside + tracks[..., None], clear, a))


def river(frame, mask, seconds, *, exclude=None):
    im, a, h, w = _ink(frame, mask, seconds, exclude)
    y, x = np.indices((h, w), dtype="f")
    # Distort the antialiased fringe only. The fully covered interior is invariant.
    t = seconds * 2 * np.pi / 6
    f = _field(h, w, 23, 1.8, 18)
    wave = (
        np.sin(y * 0.67 + x * 0.019 + f * 1.6 + t * 2) * 0.7 + np.sin(y * 1.16 - x * 0.03 - t) * 0.3
    )
    fringe = cv2.remap(a, x + 1.62 * wave, y + 0.38 * np.sin(x * 0.13 + t), cv2.INTER_LINEAR)
    refl = np.where(a >= 0.99, a, 0.19 * a + 0.81 * fringe)
    shimmer = _field(h, w, 11, 1, 17)
    depth = _sat((y / h - 0.45) * 3.7)
    im = (
        im * (1.0 - 0.26 * depth[..., None])
        + np.array([-0.021, 0.0, 0.016], "f") * depth[..., None]
    )
    front = (
        np.array([1.0, 0.996, 0.882], "f")
        + (f * 0.13 + shimmer * 0.07)[..., None]
        + (im - 0.30) * 0.12
    )
    side = cv2.dilate(a, np.ones((3, 9), "f")) - a
    glint = _sat((f + wave * 0.24 - 0.40) * 5) * side * 0.28
    return _rgb(_mix(im + glint[..., None], front, refl))


def _sky(frame, mask, seconds, exclude, night):
    im, a, h, w = _ink(frame, mask, seconds, exclude)
    y, x = np.indices((h, w), dtype="f")
    wind = seconds * w / 85
    field = _field(h, w, 97, 13, 7) + 0.32 * _field(h, w, 32, 5, 5) + 0.15 * _field(h, w, 9, 3, 9)
    density = cv2.remap(
        field,
        x - wind,
        y + x * 0.048 - 1.8 * np.sin(0.03 * x + seconds * 0.36),
        cv2.INTER_LINEAR,
        borderMode=cv2.BORDER_REFLECT,
    )
    veil = _sat((density + 0.32) * 1.32)
    sun = np.array([0.84, 0.932, 0.971] if night else [1, 0.907, 0.717], dtype="f")
    # Advect only the cloud sheet. The slit samples unattenuated, fixed sky.
    back = _mix(im, sun, (0.079 if night else 0.104) * veil)
    core = sun * (0.90 + im * 0.16 + field[..., None] * 0.19)
    wisps = np.zeros_like(a)
    for width, weight in ((5, 0.41), (11, 0.29), (19, 0.18), (31, 0.09), (45, 0.03)):
        wisps += weight * (cv2.dilate(a, np.ones((1, width), np.uint8)) - a)
    back = _mix(back, sun, wisps * _sat(veil - 0.25) * 0.37)
    edges = 4 * a * (1 - a)
    return _rgb(_mix(back, core, _sat(a + 0.65 * edges * _field(h, w, 6, 1.3, 1))))


def dusk(frame, mask, seconds, *, exclude=None):
    return _sky(frame, mask, seconds, exclude, False)


def night(frame, mask, seconds, *, exclude=None):
    return _sky(frame, mask, seconds, exclude, True)


def _pigment(frame, mask, seconds, exclude, material):
    im, a, h, w = _ink(frame, mask, seconds, exclude)
    y, x = np.indices((h, w), dtype="f")
    thread = _field(h, w, 1, 1, 5)
    var = _field(h, w, 21, 14, 11)
    if material in ("wool", "linen"):
        s = 5.6 if material == "wool" else 3.9
        u = (x + 4.2 * var + 0.12 * y) * np.pi / s
        v = (y + 0.06 * x + np.sin(x * 0.037) * 1.8) * np.pi / s
        relief = (
            np.sin(u) * np.sin(v) * 0.082
            + np.sin(2 * u) * 0.029
            + np.sin(2 * v) * 0.033
            + thread * 0.11
        )
    elif material == "wall":
        relief = thread * 0.082 + 0.08 * var + 0.053 * _field(h, w, 2, 3, 7)
    else:
        grain = 0.79 * y + 0.053 * x + 6 * np.sin(x * 0.014) + 4 * _field(h, w, 90, 21, 12)
        relief = (
            0.045 * np.sin(grain)
            + 0.019 * np.sin(grain * 2.12)
            + thread * 0.064
            + 0.15 * _field(h, w, 32, 1, 17)
        )
    light = im.mean(2)
    if material == "linen":
        ground = np.array([0.84, 0.812, 0.746], "f") + 0.67 * (im - im.mean())
        dye = np.array([0.106, 0.163, 0.169], "f")
    elif material == "wall":
        ground = im * 1.13
        dye = np.array([0.098, 0.051, 0.034], "f")
    elif material == "wood":
        ground = im * np.array([1.17, 0.86, 0.66], "f")
        dye = np.array([0.948, 0.844, 0.682], "f")
    else:
        ground = im
        dye = np.array([0.955, 0.819, 0.604], "f")
    paint = dye + (light[..., None] - light.mean()) * 0.45
    coverage = _sat(a + 0.50 * thread * a * (1 - a))
    if material == "wool":
        # Diffuse light glances across the nap. Absorbent paint stays still.
        ground = (
            ground
            + (0.033 * np.sin(x * 0.015 + seconds * 2 * np.pi / 6) * (1 + 4 * relief))[..., None]
        )
    return _rgb(_mix(ground, paint, coverage) + relief[..., None])


def linen(frame, mask, seconds, *, exclude=None):
    return _pigment(frame, mask, seconds, exclude, "linen")


def wool(frame, mask, seconds, *, exclude=None):
    return _pigment(frame, mask, seconds, exclude, "wool")


def wall(frame, mask, seconds, *, exclude=None):
    return _pigment(frame, mask, seconds, exclude, "wall")


def wood(frame, mask, seconds, *, exclude=None):
    return _pigment(frame, mask, seconds, exclude, "wood")
