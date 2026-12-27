"""Uncycled ambience in independent, overlapping spans of time."""

import numpy as np
from math import pi, ceil
from dsp import (
    FS,
    TWOPI,
    clock,
    noise,
    fade,
    level,
    samples,
    join,
    silence,
    drift,
    db,
    rng,
    rough_voice,
    pitch,
    curve,
    norm,
)

PLACES = ("garden", "dawn", "lake", "sea", "rain", "town", "quiet", "wind")
TILE = 24
OVERLAP = 2


def bed(r, n, f0, f1, slow, fast):
    movement = np.clip(
        0.81 + 0.24 * drift(r, n, slow) + 0.091 * drift(r, n, fast), 0.13, 1.73
    )
    return noise(r, n, f0, f1) * movement


def air(r, n, low, high, change):
    common = bed(r, n, low, high, change, 0.227)
    return np.column_stack(
        [
            0.782 * common + 0.624 * bed(r, n, low, high, change * 1.27, 0.35)
            for _ in range(2)
        ]
    )


def crickets(r, out, d):
    for j in range(7):
        pos = r.uniform(-0.87, 0.87)
        f = r.uniform(3400, 5320)
        period = r.uniform(0.172, 0.41)
        start = r.uniform(-1, 0.925)
        while start < d:
            for _ in range(r.integers(2, 8)):
                t = clock(r.uniform(0.093, 0.196))
                env = (0.5 - 0.5 * np.cos(TWOPI * r.uniform(21, 37) * t)) ** 2.4
                q = pitch(f * (1 + 0.012 * np.sin(TWOPI * t * 19) + 0.004 * t))
                tone = env * (np.sin(q) + 0.16 * np.sin(2.017 * q))
                join(
                    out,
                    fade(tone, 0.016, 0.024),
                    start,
                    r.uniform(0.021, 0.098) / (1 + 0.32 * j),
                    pos,
                )
                start += period * r.uniform(0.94, 1.14)
            start += r.exponential(1.021)


def dawn(r, out, d):
    # Different trills, split chirps and curved descending calls. No repeating tune.
    for j in range(5):
        side = r.uniform(-0.82, 0.82)
        base = r.uniform(1733, 3931) if j else r.uniform(1140, 1673)
        now = r.uniform(-0.743, 1.67)
        while now < d:
            a = r.uniform(0.819, 1.162)
            for k in range(r.integers(2, 7)):
                length = r.uniform(0.076, 0.278)
                t = clock(length)
                x = t / length
                sweep = np.interp(x, [0, 0.17, 0.49, 0.7, 1], r.uniform(0.714, 1.53, 5))
                vibrato = 0.059 * np.sin(TWOPI * r.uniform(16, 41) * t)
                phase = pitch(base * a * (sweep + vibrato))
                y = (
                    np.sin(phase)
                    + 0.117 * np.sin(2 * phase)
                    + 0.061 * noise(r, len(t), 2640, 7230)
                )
                env = np.sin(np.pi * x) ** 1.32 * (0.71 + 0.267 * np.cos(21 * pi * t))
                join(out, y * env, now, r.uniform(0.119, 0.426) / (1 + 0.27 * j), side)
                now += length + r.uniform(0.021, 0.158)
            now += r.uniform(0.704, 4.14)


def waterline(r, out, d, deep):
    n = len(out)
    low = air(r, n, 36, 214 if deep else 311, 3.6)
    spray = air(r, n, 926, 6981 if deep else 3470, 1.11)
    surf = air(r, n, 171, 945, 3.0)
    out += 0.081 * low + 0.028 * surf + 0.006 * spray
    for j in range(2):
        t = -r.uniform(1, 4)
        while t < d:
            span = r.uniform(3.42, 7.14) if deep else r.uniform(0.819, 2.01)
            crest = r.uniform(0.132, 0.33)
            k = max(0, samples(t))
            m = max(0, min(n, samples(t + span)))
            u = (np.arange(k, m) / FS - t) / span
            a = np.interp(u, [0, 0.46 * crest, crest, 0.63, 1], [0, 0.336, 1, 0.31, 0])
            b = np.interp(u, [0, crest, 0.51, 0.847, 1], [0, 0.56, 1, 0.158, 0])
            pan = r.uniform(0.163, 0.827)
            direction = np.array([pan, 1 - pan])[:: (-1 if j else 1)]
            wind = (
                (0.283 if deep else 0.179) * surf[k:m]
                + (0.334 if deep else 0.071) * low[k:m]
            ) * a[:, None]
            wind += spray[k:m] * b[:, None] * (0.143 if deep else 0.025)
            out[k:m] += wind * direction * r.uniform(0.564, 1.247)
            for i in range(round(span * (6 if deep else 19))):
                b0 = r.uniform(91, 412) if deep else r.uniform(299, 1567)
                drop = clock(0.071)
                plop = np.sin(
                    pitch(b0 * (1 + 0.64 * (1 - np.exp(-drop * 129))))
                ) * np.exp(-drop * r.uniform(53, 119))
                plop += 0.32 * r.standard_normal(len(drop)) * np.exp(-drop * 97)
                join(
                    out,
                    fade(plop, 0.001, 0.005),
                    t + r.uniform(crest, 0.77) * span,
                    r.uniform(0.006, 0.042) if deep else r.uniform(0.041, 0.229),
                    r.uniform(-0.96, 0.96),
                )
            t += span * r.uniform(0.63, 1.014)


def rainfall(r, out, d, rate):
    n = len(out)
    out += (
        air(r, n, 366, 5308, 3.91) * 0.075
        + air(r, n, 42, 473, 2.62) * 0.031
        + air(r, n, 4200, 8521, 3.7) * 0.029
    )
    now = 0.0
    while now < d:
        now += r.exponential(1 / max(2, rate))
        length = r.uniform(0.016, 0.106)
        t = clock(length)
        f = r.uniform(346, 1509)
        q = r.uniform(0.52, 1.33) * np.exp(-t * r.uniform(113, 429))
        p = noise(r, len(t), 208, 9570, 1) * q + 0.425 * np.sin(
            pitch(f * (1 + 0.056 * t / length))
        ) * np.exp(-t * r.uniform(215, 426))
        join(
            out,
            fade(p, 0.00065, 0.0041),
            now,
            r.uniform(0.071, 0.227),
            r.uniform(-1, 1),
        )


def people(seconds=4, count=24, seed=19):
    if not isinstance(count, int) or not 0 <= count <= 300:
        raise ValueError("crowd must be 0 to 300")
    r = rng(seed)
    out = silence(seconds)
    if not count:
        return out
    for i in range(count):
        t = r.uniform(-0.34, 1.33)
        base = r.uniform(91, 247)
        pan = r.uniform(-0.96, 0.96)
        while t < seconds:
            duration = r.uniform(0.087, 0.372)
            join(
                out,
                rough_voice(r, duration, base * r.uniform(0.82, 1.18)),
                t,
                r.uniform(0.35, 1),
                pan,
            )
            t += duration + r.exponential(0.432)
    if level(out) == 0 and seconds > 0.25:
        join(out, rough_voice(r, seconds, 148), 0)
    scale = min(1.0, (count / 24) ** 0.36)
    return fade(norm(out) * (0.029 * scale), 0.032, 0.11)


def bedpiece(kind, index, seed, wind, rain, count):
    r = rng(seed, index)
    d = TILE
    n = samples(d)
    out = silence(d)
    speed = np.sqrt(wind / 5)
    if kind == "garden":
        out += (
            0.043 * air(r, n, 79, 689, 2.44)
            + 0.011 * air(r, n, 1103, 3023, 2.62) * speed
        )
        crickets(r, out, d)
    elif kind == "dawn":
        out += (
            0.047 * air(r, n, 92, 811, 2.66)
            + 0.009 * air(r, n, 1881, 7244, 3.42) * speed
        )
        dawn(r, out, d)
    elif kind in ("lake", "sea"):
        waterline(r, out, d, kind == "sea")
        out += air(r, n, 76, 587, 3.8) * speed * 0.015
    elif kind == "rain":
        if rain > 0:
            rainfall(r, out, d, rain)
        else:
            return out
    elif kind == "town":
        out += 0.038 * air(r, n, 53, 233, 4.6) + 0.011 * air(r, n, 472, 3532, 2.0)
        out += people(d, count, int(r.integers(2**31))) * 1.213
        for j in range(19):
            t = clock(r.uniform(0.41, 2.46))
            p = r.uniform(-0.774, 0.772)
            hoof = noise(r, len(t), 106, 639) * (
                0.69 + 0.284 * np.sin(43 * t)
            ) + 0.22 * noise(r, len(t), 664, 1245)
            join(out, fade(hoof, 0.103, 0.261), r.uniform(-0.2, d), 0.014, p)
    elif kind == "quiet":
        out += 0.072 * air(r, n, 51, 151, 5.64) + 0.018 * air(r, n, 192, 782, 4.63)
        out += 0.003 * air(r, n, 1194, 3461, 3.163)
        for j in range(11):
            t = clock(0.177)
            grain = np.exp(-t * 34) * (
                0.24 * noise(r, len(t), 833, 3931)
                + np.sin(TWOPI * r.uniform(561, 1291) * t)
            )
            join(out, fade(grain), r.uniform(0, d), 0.024, r.uniform(-1, 1))
    elif kind == "wind":
        if wind == 0:
            return out
        gust = np.clip(
            0.619 + 0.249 * drift(r, n, 2.47) + 0.074 * drift(r, n, 0.216), 0.07, 1.42
        )
        out += air(r, n, 45, min(189 + 31 * wind, 1980), 3.21) * 0.23 * gust[:, None]
        out += air(r, n, 436, 3441, 1.43) * (0.071 * gust[:, None] ** 2)
        for f, p in ((133, -0.57), (266, 0.426), (421, 0.781)):
            hz = f * (0.763 + 0.14 * speed + 0.54 * gust + 0.043 * drift(r, n, 0.104))
            slide = np.sin(pitch(hz)) * (0.33 + 0.28 * drift(r, n, 0.711)) * gust**2
            join(out, slide, 0, 0.177, p)
    else:
        raise ValueError("unknown place")
    gain = {
        "quiet": 0.0035,
        "garden": 0.017,
        "dawn": 0.024,
        "sea": 0.044,
        "lake": 0.027,
        "town": 0.03,
        "rain": 0.031,
        "wind": 0.031,
    }[kind]
    if kind == "wind":
        gain *= min(1.84, speed)
    if kind == "rain":
        gain *= min(1.53, np.sqrt(rain / 42))
    if kind == "town":
        gain *= 0.54 + 0.46 * min(1.25, (count / 24) ** 0.327)
    return (norm(out) * gain).astype("f")


def stream(kind, seconds=20, seed=19, wind=5.0, rain=42.0, count=24):
    if not 0 < seconds <= 3600 or not 0 <= wind <= 80 or not 0 <= rain <= 280:
        raise ValueError("invalid duration or weather")
    n = samples(seconds)
    ov = OVERLAP * FS
    span = (TILE - OVERLAP) * FS
    w = np.linspace(0, np.pi / 2, ov, endpoint=False)[:, None]
    tail = None
    idx = 0
    while n > 0:
        y = bedpiece(kind, idx, seed, wind, rain, count)
        if tail is not None:
            y[:ov] = np.cos(w) * tail + np.sin(w) * y[:ov]
        take = min(n, span)
        yield fade(y[:take], 0.071 if idx == 0 else 0, 0.151 if take == n else 0)
        tail = y[span:].copy()
        n -= take
        idx += 1


def ambience(kind, seconds=20, **kwargs):
    return np.concatenate(list(stream(kind, seconds, **kwargs)))
