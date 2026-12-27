"""Mono PCM tools for speech. No pitch shifting, pitch model or audio service."""

import math

import numpy as np
from scipy import ndimage, signal
from scipy.io import wavfile


def read(path):
    fs, x = wavfile.read(path)
    if not 16000 <= fs <= 96000 or x.ndim != 1 or x.dtype.kind not in "if":
        raise ValueError(f"{path}: use 16–96 kHz mono signed PCM or float WAV")
    a = x.astype("f")
    if x.dtype.kind == "i":
        a /= float(2 ** (8 * x.itemsize - 1))
    if len(a) < fs * 0.075 or not np.isfinite(a).all() or abs(a).max() > 1.00001:
        raise ValueError(f"{path}: check duration, gain and samples")
    return fs, a


def db(x):
    return 20 * math.log10(max(1e-13, float(x)))


def k_weight(fs):
    """BS.1770-style pre-filter and RLB stage, with sample-rate prewarping."""
    k = math.tan(math.pi * 1681.974450955533 / fs)
    q = 0.7071752369554196
    g = 10 ** (3.999843853973347 / 20)
    b = g**0.4996667741545416
    z = 1 + k / q + k * k
    shelf = (
        np.array(
            [
                g + b * k / q + k * k,
                2 * (k * k - g),
                g - b * k / q + k * k,
                z,
                2 * (k * k - 1),
                1 - k / q + k * k,
            ]
        )
        / z
    )
    k = math.tan(math.pi * 38.13547087602444 / fs)
    q = 0.5003270373238773
    z = 1 + k / q + k * k
    return np.stack([shelf, [1.0, -2.0, 1.0, 1.0, 2 * (k * k - 1) / z, (1 - k / q + k * k) / z]])


def loudness(a, fs):
    # Average over 400 ms at 100 ms steps, including silence inside utterances.
    step = round(0.1 * fs)
    if len(a) < 4 * step:
        a = np.pad(a, (0, 4 * step - len(a)))
    state = np.zeros((2, 2))
    sos = k_weight(fs)
    blocks = []
    for i in range(0, len(a) - step + 1, 100 * step):
        y, state = signal.sosfilt(sos, a[i : i + 100 * step], zi=state)
        y = y[: len(y) // step * step].reshape(-1, step)
        blocks.append(np.mean(y * y, axis=1))
    p = np.convolve(np.concatenate(blocks), np.full(4, 0.25), mode="valid")
    p = p[p >= 10 ** ((-70 + 0.691) / 10)]
    if not len(p):
        raise ValueError("no signal over loudness gate")
    return -0.691 + 10 * math.log10(np.mean(p[p >= 0.1 * p.mean()]))


def bounds(a, fs):
    """Detect the quiet outer skirts only. Keep articulation, including internal silence."""
    cut = min(10 ** (-64 / 20), np.max(abs(a)) * 0.002)
    live = np.flatnonzero(abs(a) > cut)
    if not len(live):
        raise ValueError("silent input")
    return int(live[0]), int(live[-1] + 1)


def prepare(a, fs):
    lo, hi = bounds(a, fs)
    pad = round(0.023 * fs)
    left = max(0, lo - pad)
    right = min(len(a), hi + pad)
    trimmed = a[left:right].copy()
    n = round(0.002 * fs)
    fade = np.sin(np.linspace(0, np.pi * 0.5, n)) ** 2
    trimmed[:n] *= fade
    trimmed[-n:] *= fade[::-1]
    return trimmed, (lo - left, right - hi), (lo, len(a) - hi)


def stretch(x, fs, rate):
    """Waveform-similarity overlap/add with a smooth target and unlocked final tail.

    Copy full-rate grains. Search phase and amplitude together. Using the last
    source tail verbatim avoids cutting off the final consonant at a fixed length.
    """
    if not 0.92 <= rate <= 1.06:
        raise ValueError("speed must be within 0.92–1.06")
    if rate == 1.0 or len(x) < 0.18 * fs:
        return x.copy()
    n = len(x)
    hop = round(0.027 * fs)
    width = round(0.022 * fs)
    window = (0.5 - 0.5 * np.cos(np.linspace(0.0, np.pi, width))).astype("f")
    radius = round(0.0095 * fs)
    minimum = n - math.floor(n / 0.92)
    maximum = n - math.ceil(n / 1.06)
    # Previous offset is always allowed unless the target has drifted far.
    buf = np.empty(n - minimum, "f")
    delta = start = 0
    slots = np.arange(-radius, radius + 1)
    penalty = (slots / radius) ** 2 * 0.29
    for pos in range(hop, n - minimum, hop):
        goal = round((pos + width / 2) * (rate - 1))
        lo = max(goal - radius, minimum, delta - hop // 2)
        hi = min(goal + radius, maximum, delta + hop // 2)
        if lo > hi or pos + max(hi, delta) + width + hop // 2 >= n:
            break
        ref = x[pos + delta : pos + delta + width]
        block = x[pos + lo : pos + hi + width]
        energy = np.r_[0.0, np.cumsum(block * block, dtype=np.float64)]
        dots = np.correlate(block, ref, mode="valid")
        denom = energy[width:] - energy[:-width] + np.dot(ref, ref)
        score = (2 * dots + 1.0e-6) / (denom + 1.0e-6)
        best = lo + int(np.argmax(score - penalty[lo - goal + radius : hi - goal + radius + 1]))
        if best == delta:
            continue
        buf[start:pos] = x[start + delta : pos + delta]
        buf[pos : pos + width] = ref + (x[pos + best : pos + best + width] - ref) * window
        start = pos + width
        delta = best
    buf[start : n - delta] = x[start + delta :]
    return buf[: n - delta]


def breathe(n, fs, seed):
    """Air made from shaped noise. Independent of the voice recording."""
    rng = np.random.default_rng(seed)
    duration = min(n - round(0.135 * fs), round(fs * rng.uniform(0.249, 0.332)))
    out = np.zeros(n, "f")
    if duration < fs * 0.125:
        return out
    q = np.linspace(0, 1, duration)
    noise = rng.standard_normal(duration)
    bands = signal.butter(2, [330, 3230], fs=fs, btype="bandpass", output="sos")
    air = signal.sosfilt(bands, noise)
    air += signal.sosfilt(
        signal.butter(2, [1110, 1520], fs=fs, btype="bandpass", output="sos"), noise
    )
    air *= np.sin(np.pi * q) ** 1.45 * (0.95 - 0.41 * q)
    offset = n - duration - round(fs * 0.064)
    out[offset : offset + duration] = air / max(np.max(abs(air)), 1.0e-8)
    return out


def ceiling_envelope(a, fs):
    # Four-phase FIR interpolation in bounded chunks. Include nearby context
    # at the boundaries so peak prediction is independent of chunk length.
    step = fs * 6
    result = np.empty(len(a), dtype="f")
    for pos in range(0, len(a), step):
        start = max(0, pos - 64)
        stop = min(len(a), pos + step + 64)
        full = signal.resample_poly(a[start:stop], 4, 1, window=("kaiser", 8.0))
        offsets = pos - start
        result[pos : pos + step] = abs(full.reshape(-1, 4)[offsets : offsets + step]).max(axis=1)
    return result


def normalize(a, fs, target):
    if not -32 <= target <= -12:
        raise ValueError("target must lie between -32 and -12 LUFS")
    original = loudness(a, fs)
    gain = target - original
    ceiling = 10 ** (-1.35 / 20)
    env = ceiling_envelope(a, fs)
    peak = env.max()
    for _ in range(5):
        g = 10 ** (gain / 20)
        reduction = 0.0
        if peak * g <= ceiling:
            b = a * g
        else:
            # 5 ms of look-ahead plus smooth attack and a roughly 45 ms hold.
            margin = round(fs * 0.006)
            hold = round(fs * 0.022)
            pk = ndimage.maximum_filter1d(
                env, size=2 * (margin + hold) + 1, origin=hold, mode="nearest"
            )
            duck = np.minimum(1.0, ceiling / np.maximum(1.0e-10, pk * g))
            reduction = -db(duck.min())
            for _ in range(2):
                ndimage.uniform_filter1d(duck, size=margin, output=duck, mode="nearest")
            b = a * duck * g
        measured = loudness(b, fs)
        if abs(target - measured) < 0.075:
            break
        gain += target - measured
    if abs(measured - target) > 0.5:
        raise ValueError("unable to reach loudness cleanly, lower target")
    true_peak = db(ceiling_envelope(b, fs).max())
    if true_peak > -0.95 or np.max(abs(b)) >= 1:
        raise ValueError("no peak headroom")
    return b, dict(
        input_lufs=round(original, 3),
        lufs=round(measured, 3),
        peak_dbtp=round(true_peak, 3),
        gain_db=round(gain, 3),
        limiting_db=round(reduction, 3),
    )


def save(path, a, fs):
    if np.max(abs(a)) >= 1:
        raise ValueError("overload")
    wavfile.write(path, fs, np.rint(a * 32767).astype("<i2"))
