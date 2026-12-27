"""Procedural synthesis primitives. Time is in seconds, frequencies in Hz."""

from math import ceil, pi
from fractions import Fraction
import numpy as np
from scipy.signal import butter, sosfilt, lfilter, iirpeak

FS = 48000
TWOPI = 2 * pi


def samples(seconds):
    return round(FS * seconds)


def clock(seconds):
    return np.arange(samples(seconds)) / FS


def silence(seconds):
    return np.zeros((samples(seconds), 2), np.float32)


def rng(seed, index=0):
    return np.random.Generator(np.random.PCG64(np.random.SeedSequence([seed, index])))


def frame_sample(frame, fps):
    rate = Fraction(str(fps))
    if rate <= 0 or frame < 0 or int(frame) != frame:
        raise ValueError("invalid frame or rate")
    return round(int(frame) * FS / rate)


def db(a):
    return 20 * np.log10(np.maximum(1e-12, a))


def level(y):
    return float(np.sqrt(np.mean(np.asarray(y, dtype=float) ** 2)))


def norm(y):
    return y / max(level(y), 1e-9)


def fade(y, left=0.004, right=0.01):
    out = y.copy()
    for z, d in [(out, left), (out[::-1], right)]:
        n = min(len(z), samples(d))
        if n > 1:
            z[:n] *= (
                np.sin(np.linspace(0, pi / 2, n)).reshape((-1,) + (1,) * (z.ndim - 1))
                ** 2
            )
    return out


def join(out, x, sec, amp=1, pan=0):
    k = samples(sec)
    if k >= len(out) or k + len(x) <= 0:
        return
    length = min(len(x) + min(k, 0), len(out) - max(k, 0))
    y = x[max(0, -k) : max(0, -k) + length]
    z = out[max(k, 0) : max(k, 0) + length]
    if z.ndim == 1:
        z += y * amp
    elif y.ndim == 1:
        phi = (1 + np.clip(pan, -1, 1)) * pi / 4
        z[:, 0] += y * (amp * np.cos(phi))
        z[:, 1] += y * (amp * np.sin(phi))
    else:
        z += amp * y


def noise(r, n, low, high, order=2):
    high = min(high, FS * 0.485)
    low = max(low, 16)
    if high <= low:
        raise ValueError("invalid filter")
    sos = butter(order, [low, high], btype="band", fs=FS, output="sos")
    raw = r.standard_normal(n + 1024, dtype=np.float32)
    return norm(sosfilt(sos, raw)[1024:]).astype("f")


def pitch(hz):
    return TWOPI * np.cumsum(hz) / FS


def curve(n, a, b):
    return np.interp(np.arange(n) / FS, a, b)


def drift(r, n, period):
    m = max(3, ceil(n / (FS * period)) + 1)
    y = r.standard_normal(m)
    index = np.linspace(0, m - 1, n, endpoint=False)
    k = index.astype(int)
    u = index - k
    return (y[k] + (y[k + 1] - y[k]) * u * u * (3 - 2 * u)).astype("f")


def ring(y, hz, bw):
    b, a = iirpeak(hz, max(0.52, hz / bw), fs=FS)
    return lfilter(b, a, y)


def click(r, duration, band, decay, attack=0.00064):
    t = clock(duration)
    return fade(
        noise(r, len(t), *band) * np.exp(-t / decay), attack, min(0.009, duration * 0.1)
    )


def impact(r, f0, ratios, decay, hardness=1.0, length=1.0, spread=0.004, amount=0.38):
    t = clock(length)
    a = np.zeros_like(t)
    for j, ratio in enumerate(ratios):
        f = f0 * ratio * r.uniform(1 - spread, 1 + spread)
        if f > 16600:
            continue
        tail = decay * r.uniform(0.87, 1.14) / (1 + 0.42 * j)
        env = np.exp(-t / tail)
        a += (
            np.sin(TWOPI * f * t + r.uniform(0, TWOPI))
            * env
            * hardness ** min(3, j)
            / (1 + 0.54 * j)
        )
    hit = click(r, min(0.097, length), (190, min(15600, f0 * 8 + 3243)), 0.006)
    a[: len(hit)] += amount * hit
    return fade(a, 0.0008, min(0.07, 0.16 * length))


def rough_voice(r, duration, base):
    # Non-lexical excitation. Only vowel regions, random syllable timing and breaths.
    t = clock(duration)
    n = len(t)
    pitch_hz = base * (
        1
        + 0.037 * drift(r, n, 0.093)
        + 0.013 * drift(r, n, 0.008)
        - 0.053 * t / duration
    )
    phase = pitch(pitch_hz) / TWOPI
    g = phase % 1
    glottis = np.sin(np.minimum(1.0, g / 0.614) * np.pi) ** 1.3
    pulse = np.diff(glottis, prepend=0)
    pulse = norm(pulse) + 0.14 * r.standard_normal(n)
    vowels = [(602, 1421, 2441), (371, 871, 2263), (467, 1932, 2517), (561, 1083, 2612)]

    def colour(f):
        return sum(
            gain * ring(pulse, hz * min(1.21, max(0.89, base / 152)), bw)
            for gain, hz, bw in zip((1, 0.49, 0.22), f, (119, 174, 239))
        )

    u = np.clip(t / duration, 0, 1)
    x = colour(vowels[r.integers(4)])
    y = colour(vowels[r.integers(4)])
    env = (0.53 + 0.47 * np.sin(TWOPI * r.uniform(1.65, 3.13) * t) ** 2) * np.sin(
        pi * u
    ) ** 0.55
    return fade(norm((1 - u) * x + u * y) * env, 0.024, 0.048)
