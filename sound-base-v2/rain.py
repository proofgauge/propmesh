"""Marked inhomogeneous rain: correlated storm level, independent impact responses."""

import numpy as np
from scipy.signal import butter, sosfilt
from dsp import FS, TWOPI, fade, rng, samples, silence, clock

SURFACES = ("roof", "ground", "puddle")


def storm(seconds, seed):
    r = rng(seed, 567)
    t = [0.0]
    g = [0.206]
    while t[-1] < seconds:
        t.append(t[-1] + r.uniform(21, 28) if len(t) == 1 else t[-1] + r.uniform(20, 60))
        g.append((1.687, 0.78, 0.206, 0.78)[(len(g) - 1) % 4])
    return np.array(t), np.array(g)


def intensity(when, knots):
    x, y = knots
    k = np.searchsorted(x, when, side="right").clip(1, len(x) - 1)
    u = (when - x[k - 1]) / (x[k] - x[k - 1])
    return y[k - 1] + 0.5 * (y[k] - y[k - 1]) * (1 - np.cos(np.pi * u))


def strikes(seconds, seed, rate, knots):
    r = rng(seed, 700)
    # Thin a homogeneous Poisson process. All surfaces see the same weather.
    start = 0.0
    while start < seconds:
        t = start + np.cumsum(r.exponential(1 / (1.7 * rate), 2048))
        start = t[-1]
        t = t[t < seconds]
        t = t[r.random(len(t)) < intensity(t, knots) / 1.7]
        if t.size:
            yield t


def hits(r, surface, n):
    """Independent drops, with varying mass, spread, spectral centre and decay."""
    t = clock(0.058)[None, :]

    def var(a, b):
        return r.uniform(a, b, (n, 1))

    size = var(0.58, 1.29)
    phase = TWOPI * t
    a = r.standard_normal((n, t.shape[1]), dtype="f")
    if surface == "roof":
        f = var(386, 1092) / size
        z = np.sin(phase * f) + 0.51 * np.sin(phase * f * 1.71) + 0.29 * np.sin(phase * var(218, 314))
        y = 0.75 * z * np.exp(-t * var(101, 220)) + 0.32 * a * np.exp(-t * 279)
    elif surface == "ground":
        y = a * np.exp(-t * var(128, 349))
        y += 0.49 * np.sin(phase * var(232, 766) / size) * np.exp(-t * 137)
        y += 0.49 * r.standard_normal(a.shape) * np.exp(-abs(t - var(0.004, 0.019)) * 380)
    else:
        f = var(496, 2365) / size
        v = np.maximum(0, t - var(0.001, 0.005))
        bubble = np.sin(TWOPI * f * (v + var(0.12, 0.55) * (v - 0.006 * (1 - np.exp(-v / 0.006)))))
        y = 0.92 * bubble * np.exp(-v * var(86, 211)) + 0.66 * a * np.exp(-t * 287)
        y += 0.27 * np.sin(phase * var(2169, 4182)) * np.exp(-abs(t - var(0.006, 0.018)) * 497)
    return fade(y.T, 0.00031, 0.006).T * size**1.8


def shower(seconds, seed, rate=42.0, surface="ground", events=None):
    if surface not in SURFACES or not 0 <= rate <= 280 or not 0 < seconds <= 3600:
        raise ValueError("invalid rain")
    out = silence(seconds)
    if not rate:
        return out
    knots = storm(seconds, seed)
    r = rng(seed, 714)
    for times in strikes(seconds, seed, rate, knots):
        for start in range(0, len(times), 192):
            q = times[start : start + 192]
            pos = np.rint(q * FS).astype(int)
            gains = r.uniform(0.005, 0.033, len(q))
            pan = r.uniform(-0.96, 0.96, len(q))
            amp = TWOPI * (pan + 1) / 8
            z = hits(r, surface, len(q))
            for ch, g in enumerate((np.cos(amp), np.sin(amp))):
                for i, p in enumerate(pos):
                    n = min(len(out) - p, z.shape[1])
                    if n > 0:
                        out[p : p + n, ch] += z[i, :n] * (g[i] * gains[i])
            if events is not None:
                events.extend(zip(q, [surface] * len(q), gains, pan))
    low, hi, air, boost = {
        "roof": (137, 4905, 0.012, 1.0),
        "puddle": (286, 8352, 0.0134, 1.14),
        "ground": (126, 9487, 0.0153, 1.36),
    }[surface]
    sos = butter(2, [low, hi], btype="band", fs=FS, output="sos")
    top = butter(2, [73, hi * 0.39], btype="band", fs=FS, output="sos")
    # Carry both diffuse bands across block boundaries, including the stereo filter state.
    for ch in range(2):
        h0 = np.zeros((2, 2))
        h1 = h0.copy()
        h2 = h0.copy()
        for i in range(0, len(out), FS * 6):
            j = min(i + FS * 6, len(out))
            weight = intensity(np.arange(i, j) / FS, knots) ** 0.809
            broad, h0 = sosfilt(sos, r.standard_normal(j - i), zi=h0)
            base, h1 = sosfilt(top, r.standard_normal(j - i), zi=h1)
            taps, h2 = sosfilt(sos, out[i:j, ch], zi=h2)
            z = taps * boost + (broad + 0.732 * base) * air * weight * min(1.75, (rate / 42.0) ** 0.57)
            out[i:j, ch] = 0.51 * np.tanh(z / 0.51)
    return fade(out, 0.061, 0.152)
