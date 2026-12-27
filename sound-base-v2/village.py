"""A distant lane made of gestures, not samples. One log entry per action."""

import numpy as np
from scipy.signal import butter, sosfilt, resample_poly
from dsp import FS, TWOPI, clock, pitch, noise, norm, level, join, silence, rng, impact, fade, samples
from chatter import RATE, utter

ACTIONS = ("mallet", "bucket", "door", "hoof", "dog", "call", "quern")


def schedule(seconds, seed):
    r = rng(seed, 711)
    q = r.uniform(0.6, 1.195)
    bag = []
    prior = None
    while q < seconds:
        if not bag:
            bag = list(r.permutation(ACTIONS))
            if bag[-1] == prior:
                bag[1], bag[-1] = bag[-1], bag[1]
        prior = str(bag.pop())
        yield float(q), prior, int(r.integers(2**31))
        q += r.uniform(2.51, 4.714)


def mallet(r):
    out = np.zeros(samples(2.64))
    f = r.uniform(204, 350)
    delta = r.uniform(0.387, 0.566)
    for j in range(r.integers(3, 5)):
        x = impact(
            r, f * r.uniform(0.97, 1.04), [1, 1.52, 2.91, 4.71, 7.61], 0.067, 0.89, 0.369, amount=0.81
        )
        join(out, x, j * delta + r.uniform(0.0, 0.062), r.uniform(0.63, 1.11))
    return out


def bucket(r):
    out = np.zeros(samples(2.71))
    join(out, impact(r, 291, [1, 2.07, 3.66, 5.1], 0.113, 0.81, 0.324), 0, 0.77)
    for onset, f in [(0.08, 183), (0.19, 122), (0.33, 221)]:
        t = clock(0.15)
        join(out, np.sin(pitch(f * (1 + 2.52 * t))) * np.exp(-t * 26), onset, 0.66)
    t = clock(2.35)
    bath = noise(r, len(t), 211, 3340)
    water = noise(r, len(t), 665, 6875)
    env = np.interp(
        t, [0, 0.08, 0.32, 0.71, 1.15, 1.29, 1.93, 2.35], [0, 0.71, 0.2, 0.28, 0.9, 0.81, 0.21, 0]
    )
    join(out, (0.14 * bath + 0.28 * water) * env, 0.108)
    for j in range(174):
        t = clock(r.uniform(0.02, 0.115))
        q = r.uniform(0.097, 2.45)
        f = r.uniform(257, 1460) * (1 if j % 4 else 1.96)
        v = np.sin(pitch(f * (1 + r.uniform(0.21, 0.85) * (1 - np.exp(-87 * t))))) * np.exp(
            -t * r.uniform(61, 133)
        )
        join(out, fade(v, 0.001, 0.006), q, r.uniform(0.083, 0.38))
    return out


def door(r):
    out = np.zeros(samples(2.03))
    f = r.uniform(271, 529)
    t = clock(1.179)
    u = t / t[-1]
    contour = np.interp(u, [0, 0.14, 0.41, 0.59, 0.79, 1], [0.64, 1, 0.86, 1.31, 0.731, 0.69])
    ph = pitch(f * contour * (1 + 0.024 * np.sin(t * 45) + 0.034 * r.normal(size=len(t))))
    x = (np.sin(ph) + 0.529 * np.sin(ph * 2) + 0.19 * np.sin(ph * 3)) * 0.12
    x += 0.053 * noise(r, len(t), 415, 3238)
    join(out, x * np.sin(np.pi * u) ** 1.33 * (0.6 + 0.29 * np.sin(184 * t) + 0.17 * np.sin(27 * t)), 0.068)
    join(out, impact(r, 643, [1, 1.68, 4.01], 0.026, length=0.13), 0, 0.43)
    join(out, impact(r, 87, [1, 1.43, 2.18, 4.21, 7.54, 10.81], 0.103, 0.89, 0.63, amount=0.63), 1.14, 1)
    join(out, impact(r, 536, [1, 1.79, 3.03], 0.061, length=0.28), 1.26, 0.41)
    return out


def hoof(r):
    out = np.zeros(samples(3.39))
    start = 0
    gap = r.uniform(0.57, 0.74)
    for n in range(4):
        for i, (pos, f) in enumerate(zip([0, 0.156, 0.499, 0.68], [207, 372, 244, 447])):
            f *= r.uniform(0.89, 1.07)
            y = impact(r, f, [1, 1.589, 2.63, 4.735], r.uniform(0.019, 0.034), 0.921, 0.193, amount=0.41)
            q = start + pos * gap + r.uniform(0, 0.023)
            join(out, y, q, [0.81, 0.47, 0.697, 0.38][i] * [0.67, 1, 0.95, 0.68][n])
            t = clock(0.122)
            join(out, fade(noise(r, len(t), 242, 1772) * np.exp(-t * 39)), q + 0.04, 0.089)
        start += gap * r.uniform(0.962, 1.05)
    return out


def dog(r):
    out = np.zeros(samples(2.22))
    p = r.uniform(242, 356)
    q = 0
    for i in range(r.integers(2, 4)):
        d = r.uniform(0.168, 0.275)
        t = clock(d)
        u = t / d
        f = (
            p
            * r.uniform(0.86, 1.13)
            * np.interp(u, [0, 0.13, 0.33, 0.61, 1], [0.54, 1.26, 1.08, 0.697, 0.43])
        )
        ph = pitch(f * (1 + 0.111 * r.normal(size=len(t))))
        w = np.sin(ph) + 0.73 * np.sin(ph * 2) + 0.38 * np.sin(ph * 3) + 0.28 * np.sin(ph * 3.986)
        w += 0.41 * noise(r, len(t), 258, 1609) + 0.32 * np.sin(ph * 0.501)
        w *= np.interp(u, [0, 0.054, 0.21, 0.57, 0.75, 1], [0, 0.92, 1, 0.61, 0.193, 0])
        join(out, w, q, r.uniform(0.72, 1.12))
        q += r.uniform(0.32, 0.68)
    return out


def call(r):
    out = np.zeros(samples(2.94))
    for k, q in enumerate([0, r.uniform(1.07, 1.421)]):
        z = utter(
            r,
            r.uniform(288, 377),
            r.uniform(1.29, 1.47),
            "laugh" if k and r.random() < 0.43 else "phrase",
            True,
        )
        join(out, resample_poly(z, FS // RATE, 1), q, 0.68 if k else 1)
    return out


def quern(r):
    d = r.uniform(2.91, 4.32)
    t = clock(d)
    n = len(t)
    ph = pitch((1 + 0.082 * np.sin(3.22 * t)) * r.uniform(1.14, 1.59))
    swing = (0.5 + 0.5 * np.cos(ph)) ** 1.62
    burr = noise(r, n, 231, 1440)
    bed = noise(r, n, 83, 388)
    rasp = noise(r, n, 840, 2822)
    x = (
        0.75 * bed * (0.14 + swing)
        + burr * (0.089 + 0.81 * swing)
        + 0.72 * rasp * (0.047 + (0.5 + 0.5 * np.cos(ph + 0.95)) ** 5)
    )
    x += 0.39 * np.sin(pitch(104 + 23 * swing)) * (swing + 0.14)
    for q in np.arange(0.14, d - 0.2, 0.367):
        join(x, impact(r, 261, [1, 1.81, 3.73], 0.019, length=0.116), q * r.uniform(0.98, 1.01), 0.51)
    return x * np.sin(np.pi * t / d) ** 0.55


GEN = dict(zip(ACTIONS, [mallet, bucket, door, hoof, dog, call, quern]))


def distant(key, seed):
    r = rng(seed)
    x = GEN[key](r)
    end = np.flatnonzero(np.abs(x) > 1e-6)
    x = x[: min(len(x), end[-1] + 1230)]
    low = r.uniform(96, 172)
    high = r.uniform(1860, 2760)
    x = sosfilt(butter(3, [low, high], btype="bandpass", fs=FS, output="sos"), x)
    x = fade(norm(x), 0.004, 0.045)
    # Relative to the strongest short section, not to the length of its pauses.
    n = round(0.12 * FS)
    ref = max(level(x[i : i + n]) for i in range(0, len(x), n // 2))
    x = np.tanh(x * (0.42 / max(ref, 1.0e-6)))
    y = silence(len(x) / FS + 0.461)
    side = r.uniform(-0.81, 0.81)
    join(y, x, 0, 1, side)
    for j in range(18):
        q = r.uniform(0.041, 0.429)
        join(y, x, q, r.uniform(0.094, 0.39) * np.exp(-6.2 * q), r.uniform(-1, 1))
    # Control short impact energy without enveloping the whole street.
    k = FS // 100
    e = np.cumsum(np.r_[0, (y.astype(float) ** 2).sum(axis=1)])
    y *= min(1.0, 0.282 / np.sqrt(((e[k:] - e[:-k]) / (2 * k)).max()))
    return y, side, high


def lane(seconds, seed, count=24, events=None):
    if not isinstance(count, int) or not 0 <= count <= 300:
        raise ValueError("town count")
    out = silence(seconds)
    r = rng(seed, 733)
    # A low, diffuse outdoor floor and a lightly populated speech band.
    for a in range(0, len(out), 8 * FS):
        b = min(len(out), a + 8 * FS)
        t = np.arange(a, b) / FS
        for ch in range(2):
            # Spatial bed synthesized separately from the gestures.
            out[a:b, ch] = r.standard_normal(b - a, dtype="f") * (
                0.76 + 0.091 * np.sin(0.63 * t + ch) + 0.084 * np.sin(0.14 * t + 2)
            )
    for ch in range(2):
        z = out[:, ch]
        air = sosfilt(butter(2, [78, 481], btype="bandpass", fs=FS, output="sos"), z)
        high = sosfilt(butter(2, [561, 1888], btype="bandpass", fs=FS, output="sos"), z)
        z[:] = norm(air) * 0.00482 + norm(high) * 0.00232
    # Scattered conversation behind the lane; never the principal event.
    if count:
        q = 0.05
        while q < seconds:
            x = utter(r, r.uniform(117, 229), r.uniform(0.91, 1.12), close=False)
            x = sosfilt(butter(2, [274, 1566], btype="bandpass", fs=RATE, output="sos"), x)
            join(out, resample_poly(x, 3, 1), q, 0.0042, r.uniform(-0.73, 0.73))
            q += r.exponential(1.3) * (24 / count) ** 0.5 + 0.18
    gains = dict(mallet=0.102, bucket=0.091, door=0.126, hoof=0.097, dog=0.101, call=0.10, quern=0.077)
    for q, key, subseed in schedule(seconds, seed):
        sound, side, high = distant(key, subseed)
        gain = gains[key] * rng(subseed, 11).uniform(0.938, 1.16)
        join(out, sound, q, gain)
        if events is not None:
            events.append((q, min(seconds, q + len(sound) / FS), key, subseed, gain, side, high))
    return fade(out, 0.055, 0.138)
