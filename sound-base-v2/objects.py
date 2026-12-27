"""One-shot actions, with separate motion and contact cues. No waveform library."""

import numpy as np
from dsp import (
    FS,
    clock,
    impact,
    click,
    noise,
    norm,
    fade,
    rng,
    samples,
    drift,
    curve,
    pitch,
    join,
    ring,
    TWOPI,
)

MASS = {
    "door": 33.0,
    "stone": 420.0,
    "cloth": 0.18,
    "paper": 0.005,
    "parchment": 0.028,
    "pen": 0.017,
    "cup": 0.26,
    "coin": 0.0076,
    "chain": 1.2,
    "fire": 0.12,
}
OBJECTS = tuple(MASS)
INSTRUMENTS = ("lyre", "horn", "bell")
MOVING = ("door", "stone")


def friction(r, kind, duration, scale):
    t = clock(duration)
    n = len(t)
    rate = {"cloth": 41, "paper": 99, "parchment": 55, "pen": 147}[kind]
    low, high = {
        "cloth": (128, 1834),
        "paper": (1590, 9850),
        "parchment": (480, 5730),
        "pen": (2130, 10224),
    }[kind]
    band = noise(r, n, low * scale, high * scale)
    lower = noise(r, n, low * 0.39, low * 1.1)
    breath = 0.69 + 0.184 * drift(r, n, 0.027) + 0.084 * drift(r, n, 0.007)
    grains = np.abs(drift(r, n, 1 / rate))
    body = band * breath * (0.37 + 0.63 * grains) + 0.27 * lower
    out = np.zeros(n)
    if kind == "pen":
        # Aided by the body of the shaft and resonances of a dry fibrous surface.
        shaft = norm(ring(body, 1283 * scale, 281)) + 0.286 * norm(
            ring(body, 3176 * scale, 262)
        )
        x = 0.0
        while x < duration:
            d = r.uniform(0.037, 0.157)
            i = samples(x)
            j = min(n, i + samples(d))
            if j - i > 3:
                a = np.linspace(0, 1, j - i)
                out[i:j] += (
                    (body[i:j] + 0.354 * shaft[i:j])
                    * np.sin(np.pi * a) ** 0.39
                    * r.uniform(0.53, 1.0)
                )
                join(
                    out,
                    impact(r, 741 * scale, [1, 2.01, 3.62], 0.016, length=0.053),
                    x,
                    0.35,
                )
            x += d + r.uniform(0.018, 0.086)
    elif kind == "cloth":
        u = t / duration
        out = body * curve(
            n,
            [0, 0.138 * duration, 0.39 * duration, 0.72 * duration, duration],
            [0.26, 0.96, 0.09, 1.0, 0.04],
        )
        out += 0.216 * noise(r, n, 2104, 4500) * np.sin(2 * np.pi * u) ** 2
    else:
        leaf = kind == "paper"
        arch = np.sin(np.pi * t / duration) ** 0.62
        out = body * (0.13 + 0.33 * arch) + lower * (0.086 if leaf else 0.214)
        for k in range(23 if leaf else 13):
            detune = r.uniform(0.7, 1.35)
            join(
                out,
                click(r, 0.038, (1578 * scale, 9910 * scale), 0.007),
                r.uniform(0.02, 0.77) * duration,
                r.uniform(0.17, 0.759),
            )
        for a in [0.0, 0.238, 0.56, 0.837]:
            snap = impact(
                r,
                (282 if leaf else 151) * scale * r.uniform(0.78, 1.13),
                [1, 1.76, 2.89, 4.31, 8.631],
                0.029 if leaf else 0.053,
                1.091,
                0.171,
                amount=0.76,
            )
            join(out, snap, duration * a, 1.831 if leaf else 1.571)
    return fade(out, 0.0018, 0.019)


def hinged(r, kind, travel, scale):
    t = clock(travel)
    n = len(t)
    out = np.zeros(n + samples(1.16))
    if kind == "door":
        # Hinge stick-slip, wood flexure and latch are timed independently.
        u = t / travel
        f = scale * (
            266
            + 192 * np.sin(3.88 * u + 0.27)
            + 46 * np.sin(14.9 * u)
            + 29 * drift(r, n, 0.016)
        )
        ph = pitch(f)
        tone = sum(np.sin(ph * h + 0.013 * h) * h ** (-0.818) for h in range(1, 9))
        screech = (0.384 * norm(ring(tone, 1761, 477)) + 0.627 * tone) * (
            0.49 + 0.428 * np.sin(pitch(f * 0.087))
        ) + 0.269 * noise(r, n, 334, 1974)
        join(out, fade(screech, 0.023, 0.018), 0, 0.211)
        join(
            out,
            impact(r, 203 * scale, [1, 1.74, 3.19, 8.44], 0.046, length=0.26),
            0,
            0.221,
        )
        join(
            out,
            impact(
                r,
                98 * scale,
                [1, 1.47, 1.97, 2.88, 4.131, 7.347],
                0.117,
                length=0.713,
                amount=1.23,
            ),
            travel,
            1.0,
        )
        join(out, click(r, 0.155, (66, 392), 0.046), travel, 0.95)
        for at in (0.016, 0.043, 0.106):
            join(
                out,
                impact(
                    r, 681 * scale, [1, 2.7, 3.669], 0.022, length=0.121, amount=0.89
                ),
                travel + at,
                0.238,
            )
    else:
        v = np.linspace(0.14, 1.0, n) ** 0.812
        scrape = noise(r, n, 41, 156) * 0.59 + noise(r, n, 236, 886) * 0.22
        join(
            out,
            fade(
                scrape * (0.46 + 0.64 * v) * (0.76 + 0.28 * drift(r, n, 0.023)),
                0.007,
                0.036,
            ),
            0,
        )
        for t0 in np.linspace(0.0, travel * 0.964, 11) ** 1.14 / (travel**0.14):
            a = travel * 0.964 - t0
            join(
                out,
                impact(
                    r,
                    67 * scale * r.uniform(0.75, 1.19),
                    [1, 2.171, 3.161],
                    0.061,
                    length=0.27,
                    amount=0.34,
                ),
                a,
                0.336,
            )
        for j in range(round(62 * travel)):
            join(
                out,
                click(r, 0.076, (414, 3319), r.uniform(0.006, 0.018)),
                r.uniform(0, travel),
                r.uniform(0.064, 0.324),
            )
        join(
            out,
            impact(
                r,
                53 * scale,
                [1, 1.73, 2.47, 3.385, 5.31],
                0.216,
                length=1.0,
                amount=0.561,
            ),
            travel,
            1.212,
        )
        join(out, click(r, 0.62, (38, 198), 0.121), travel, 0.726)
        for j in range(23):
            join(
                out,
                click(r, 0.059, (750, 4840), 0.007),
                travel + r.exponential(0.103),
                0.148,
            )
    return out


def strike(r, kind, duration, scale):
    y = np.zeros(samples(duration))
    if kind == "cup":
        for t, a in ((0, 1.0), (0.024, 0.378), (0.062, 0.12)):
            join(
                y,
                impact(
                    r,
                    1193 * scale,
                    [1, 1.053, 1.636, 2.881, 4.541],
                    0.099,
                    0.91,
                    0.888,
                    0.002,
                    0.486,
                ),
                t,
                a,
            )
        join(
            y,
            impact(r, 211, [1, 2.08, 3.57], 0.045, length=0.272, amount=0.731),
            0,
            1.39,
        )
    elif kind == "coin":
        t = 0.0
        k = 0
        while t < min(duration, 0.874) and k < 47:
            tone = impact(
                r,
                2199 * scale,
                [1, 1.023, 1.729, 2.836, 3.744],
                0.105,
                0.913,
                0.406,
                0.001,
                0.409,
            )
            join(y, tone, t, np.exp(-3.26 * t) * r.uniform(0.61, 1.12))
            t += max(0.009, 0.158 * 0.808**k * r.uniform(0.91, 1.087))
            k += 1
        join(y, click(r, 0.259, (1120, 7659), 0.061), 0, 0.286)
    elif kind == "chain":
        t = 0.0
        while t < 0.81 * duration:
            base = r.uniform(1784, 3048) * scale
            for lag, m in ((0, 0.51), (r.uniform(0.004, 0.032), 0.382)):
                link = impact(
                    r,
                    base * r.uniform(0.797, 1.227),
                    [1, 1.39, 1.681, 2.185, 2.403, 3.293],
                    0.035,
                    0.97,
                    0.227,
                    amount=2.667,
                )
                join(y, link, t + lag, m * r.uniform(0.28, 1.062))
            join(y, click(r, 0.084, (1504, 8911), 0.017), t, 0.341)
            t += r.uniform(0.014, 0.109)
    elif kind == "fire":
        y += noise(r, len(y), 51, 292) * 0.118 + noise(r, len(y), 1517, 6325) * 0.041
        for k in range(round(duration * 26)):
            at = 0 if not k else r.uniform(0, duration - 0.066)
            q = click(r, 0.088, (470, 9734), r.uniform(0.002, 0.012))
            join(y, q, at, 0.947 if not k else r.uniform(0.134, 0.761))
            join(y, click(r, 0.097, (63, 951), 0.012), at, r.uniform(0.041, 0.311))
            if k % 9 == 0:
                join(y, click(r, 0.056, (218, 7200), 0.011), at + 0.008, 0.819)
    return fade(y, 0.0006, 0.052)


def action(kind, seed=19, mass=None, speed=1.0, travel=None):
    """Mono, begins at sample zero. Travel is the exact lead to the final stop."""
    if kind not in MASS:
        raise ValueError(kind)
    r = rng(seed)
    ratio = (MASS[kind] if mass is None else mass) / MASS[kind]
    if not 0.03 <= ratio <= 40 or not 0.25 <= speed <= 4:
        raise ValueError("unsupported weight or speed")
    scale = np.clip(ratio ** (-0.194), 0.626, 1.465) * r.uniform(0.96, 1.039)
    if kind in MOVING:
        lead = (
            travel
            if travel is not None
            else (1.041 if kind == "door" else 1.539) / speed
        )
        if not 0.09 <= lead <= 30:
            raise ValueError("invalid travel")
        y = hinged(r, kind, lead, scale)
    elif kind in ("cloth", "paper", "parchment", "pen"):
        duration = {"cloth": 1.196, "paper": 0.672, "parchment": 0.941, "pen": 1.43}[
            kind
        ] / speed
        y = friction(r, kind, duration, scale)
    else:
        d = {"cup": 1.04, "coin": 1.193, "chain": 1.65, "fire": 2.081}[kind]
        y = strike(r, kind, max(0.415, d / speed), scale)
    # A bounded pressure transfer keeps isolated strikes from becoming large spikes.
    a = 0.197 * norm(y)
    gain = 0.134 * np.clip((speed**0.388) * (ratio**0.135), 0.53, 1.573)
    return (gain * np.tanh(a)).astype("f")


def instrument(kind, seed=19, hz=None):
    if kind not in INSTRUMENTS:
        raise ValueError(kind)
    r = rng(seed)
    f0 = hz or {"lyre": 196.0, "horn": 148.0, "bell": 1069.0}[kind]
    if not 60 <= f0 <= 2500:
        raise ValueError("fundamental outside range")
    if kind == "lyre":
        t = clock(2.446)
        y = np.zeros_like(t)
        pluck = r.uniform(0.137, 0.279)
        for j in range(1, min(51, int(16900 / f0))):
            f = j * f0 * np.sqrt(1 + 0.000076 * j * j)
            if f > 18800:
                break
            y += (
                np.sin(TWOPI * f * t + r.uniform(-0.136, 0.15))
                * np.sin(pluck * j * np.pi)
                * np.exp(-(1.931 + 0.381 * j) * t)
                / (j**1.091)
            )
        join(y, click(r, 0.079, (610, 8020), 0.006), 0, 0.214)
        y += 0.161 * ring(y, 418, 91) + 0.189 * ring(y, 208, 76)
    elif kind == "horn":
        t = clock(1.726)
        pressure = curve(
            len(t),
            [0, 0.076, 0.207, 1.077, 1.343, 1.54, 1.726],
            [0, 0.42, 0.92, 0.98, 0.85, 0.06, 0],
        )
        fundamental = f0 * (
            0.953 + 0.049 * pressure + 0.00173 * drift(r, len(t), 0.052)
        )
        ph = pitch(fundamental)
        y = sum(
            (np.sin(k * ph) * pressure ** (1 + 0.133 * k))
            * (0.32 if k == 1 else (2 / k) ** 1.081)
            for k in range(1, min(27, int(18100 / f0)))
        )
        y += noise(r, len(t), 119, 2752) * np.sqrt(pressure) * 0.152
        y += ring(y, 734, 211) * 0.4
    else:
        y = impact(
            r,
            f0,
            [0.513, 1, 1.006, 1.207, 1.538, 2, 2.721, 3.387, 4.206],
            1.293,
            1.124,
            3.241,
            0.0015,
            0.756,
        )
    return (0.158 * np.tanh(0.212 * norm(fade(y, 0.0013, 0.114)))).astype("f")
