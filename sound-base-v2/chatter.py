"""A non-lexical crowd. Pulse, aspiration, vocal tract and conversational turn timing."""

import numpy as np
from scipy.signal import lfilter, resample_poly
from dsp import rng, level, FS, silence, fade, norm, samples

RATE = 16000
VOWELS = np.array(
    [
        [690, 1190, 2590],
        [430, 920, 2325],
        [340, 1940, 2660],
        [515, 1640, 2490],
        [580, 1380, 2300],
        [286, 860, 2180],
        [426, 1540, 2410],
        [615, 1720, 2610],
        [312, 2100, 2940],
    ],
    float,
)


def filter_band(x, hz, width):
    rad = np.exp(-np.pi * width / RATE)
    return lfilter([1 - rad, 0, rad - 1], [1.0, -2 * rad * np.cos(2 * np.pi * hz / RATE), rad * rad], x)


def resonant(source, f):
    y = 0.0
    for g, hz, b in zip((1, 0.72, 0.325), f, (119, 186, 238)):
        y = y + g * filter_band(source, hz, b)
    return y


def shaped(x, v):
    return np.interp(x, np.linspace(0, 1, len(v)), v)


def pulse(r, pitch, air):
    phase = np.cumsum(pitch) / RATE
    ph = phase % 1
    op = r.uniform(0.33, 0.49)
    closed = r.uniform(0.65, 0.79)
    # A quick closure and a shorter glottal rest. Excitation is the derivative of volume flow.
    src = np.where(
        ph < op,
        np.sin(np.pi * ph / op),
        np.where(ph < closed, -op / (closed - op) * np.sin(np.pi * (ph - op) / (closed - op)), 0.0),
    )
    grain = r.standard_normal(len(src))
    spike = np.exp(-np.square((ph - closed + 0.035) / 0.037))
    src = 0.65 * src - 2.54 * spike
    source = (src - np.mean(src)) * (0.94 + 0.078 * grain) + air * grain * 1.32
    return source - 0.23 * np.roll(source, 1), grain


def utter(r, base, scale, kind="phrase", close=True):
    if kind == "breath":
        n = int(RATE * r.uniform(0.24, 0.54))
        u = np.arange(n) / n
        a = r.normal(size=n)
        s = norm(filter_band(a, 1120 * scale, 990) + 0.42 * filter_band(a, 2704 * scale, 1263))
        return 0.257 * s * np.sin(np.pi * u) ** 1.4
    if kind == "cough":
        n = int(RATE * r.uniform(0.31, 0.52))
        u = np.arange(n) / n
        src, hiss = pulse(r, base * (1.1 - 0.5 * u + 0.09 * r.normal(size=n)), 0.22)
        s = norm(resonant(src + 0.58 * hiss, [530 * scale, 1220 * scale, 2190 * scale]))
        return 2.1 * s * shaped(u, [0, 1, 0.68, 0.37, 0.12, 0.06, 0.23, 0.11, 0]) * (1 - np.exp(-140 * u))
    laugh = kind == "laugh"
    syllables = int(r.integers(3, 6) if laugh else r.integers(3, 9 if close else 6))
    pace = r.uniform(0.129, 0.22) if not laugh else r.uniform(0.146, 0.233)
    starts = np.cumsum([0] + [pace * r.uniform(0.47, 1.53) for j in range(syllables)])
    n = int((starts[-1] + 0.12) * RATE)
    u = np.arange(n) / n
    # Phrase contour, small resets, jitter and syllable-level pitch changes.
    trend = [
        r.uniform(0.91, 1.19),
        r.uniform(0.98, 1.185),
        r.uniform(0.85, 1.09),
        r.choice([0.71, 0.82, 0.635, 1.23]),
    ]
    f = base * shaped(u, trend) * shaped(u, r.uniform(0.89, 1.09, syllables + 3))
    f *= 1 + 0.006 * np.sin(u * r.uniform(28, 45)) + 0.014 * r.standard_normal(n)
    source, air = pulse(r, f * (1.27 if laugh else 1), r.uniform(0.085, 0.202))
    out = np.zeros(n)
    stressed = r.integers(0, syllables)
    vowel = VOWELS[r.integers(len(VOWELS))]
    for j in range(syllables):
        i = round(RATE * starts[j])
        stop = min(n, round(RATE * (starts[j + 1] + (0.008 if laugh else 0.042))))
        t = np.arange(stop - i) / (stop - i)
        old = vowel
        vowel = (VOWELS[r.integers(2)] if laugh else VOWELS[r.integers(len(VOWELS))]) * r.uniform(
            0.94, 1.07, 3
        )
        change = shaped(t, [0, 0.66, 1, 1, 1, 1, 1])
        segment = source[i:stop]
        noise = air[i:stop]
        onset = r.choice(["nasal", "soft", "stop", "air", "run"])
        if laugh:
            onset = "air"
        if onset == "nasal":
            old = np.array([266, 910, 1860])
        voice = resonant(segment, vowel * scale)
        if close or onset == "nasal":
            voice = voice * change + resonant(segment, old * scale) * (1 - change)
        lead = r.uniform(0.17, 0.36) if onset in ("air", "stop") else (0 if onset == "run" else 0.04)
        vowel_env = shaped(
            t,
            [0, 0.34, 1, 0.93, 0.89, 0.78, 0.49, 0.19, 0]
            if not laugh
            else [0, 0.36, 1, 0.82, 0.4, 0.15, 0.056, 0, 0],
        )
        if not laugh:
            end = r.uniform(0.74, 1.0) if onset != "run" else 1
            v = np.clip((t - lead) / (end - lead), 0, 1)
            vowel_env = np.sin(np.pi * v) ** (0.34 if onset == "run" else 0.72)
            vowel_env *= 1.29 - 0.62 * v
            if j == stressed:
                vowel_env *= 1.21
            elif j != 0:
                vowel_env *= r.uniform(0.61, 0.92)
        y = norm(voice) * vowel_env
        if onset in ("air", "stop"):
            consonant = filter_band(noise, r.uniform(2304, 3850), r.uniform(941, 2178))
            strength = 0.3 if onset == "air" else 0.429
            y += (
                norm(consonant)
                * np.sin(np.minimum(1, t / (lead if onset == "air" else 0.106)) * np.pi) ** 1.6
                * strength
            )
        if not laugh and r.random() < 0.34:
            y += 0.122 * norm(filter_band(noise, 2200, 1200)) * shaped(t, [0, 0, 0, 0, 0, 0.74, 0])
        out[i:stop] += y * (r.uniform(0.58, 1.0) if not laugh else 1.3 - 0.16 * j)
    return out * np.clip(13 * u, 0, 1) * np.clip(10 * (1 - u), 0, 1)


def move(count, changes, seconds):
    states = {"quiet": 0.093, "talk": 1.0, "rise": 1.59}
    times = [0.0]
    gains = [states["talk"]]
    for e in changes or []:
        q = float(e["at"])
        d = float(e.get("fade", 1.75))
        if q < times[-1] or q >= seconds or d < 0.36 or not np.isfinite(q + d) or e["state"] not in states:
            raise ValueError(
                "changes need ordered nonoverlapping times, quiet/talk/rise and a fade >= .36 s"
            )
        if q > times[-1]:
            times.append(q)
            gains.append(gains[-1])
        times.append(q + d)
        gains.append(states[e["state"]])
    return times, gains


def at(sec, times, gains):
    k = np.clip(np.searchsorted(times, sec, side="right") - 1, 0, len(times) - 1)
    if np.isscalar(k):
        if k == len(times) - 1:
            return gains[k]
        phase = (sec - times[k]) / (times[k + 1] - times[k])
        return gains[k] + (gains[k + 1] - gains[k]) * phase * phase * (3 - 2 * phase)
    times = np.asarray(times + [1.0e8])
    gains = np.asarray(gains + [gains[-1]])
    a = (sec - times[k]) / (times[k + 1] - times[k])
    return gains[k] + (gains[k + 1] - gains[k]) * a * a * (3 - 2 * a)


def lay(out, x, start, gain, pan):
    # Independent fractional placement between the two ears.
    phi = (1 + pan) * np.pi / 4
    for ch, a in enumerate([np.cos(phi), np.sin(phi)]):
        pos = round(start * RATE + (0.00053 * RATE * abs(pan) if (pan > 0) == (ch == 0) else 0))
        i = max(0, pos)
        j = min(len(out), pos + len(x))
        if j > i:
            out[i:j, ch] += x[i - pos : j - pos] * (a * gain)


def people(seconds=4, count=24, seed=19, changes=None, events=None):
    if not isinstance(count, int) or not 0 <= count <= 300 or not 0 < seconds <= 3600:
        raise ValueError("crowd count or duration")
    if not count:
        return silence(seconds)
    times, gains = move(count, changes, seconds)
    n = int(np.ceil(samples(seconds) / 3))
    body = np.zeros((n, 2), "f")
    distant = np.zeros_like(body)
    fronts = min(count, 2 if count <= 6 else 3)
    for speaker in range(count):
        r = rng(seed, 200 + speaker)
        close = speaker < fronts
        base = (
            r.uniform(100, 128)
            if speaker == 0
            else r.uniform(175, 220)
            if speaker == 1
            else r.uniform(91, 246)
        )
        scale = (base / 154) ** 0.29 * r.uniform(0.96, 1.06)
        pan = [-0.412, 0.397, 0.044][speaker] if close else r.uniform(-0.94, 0.94)
        proximity = 0.87 if close else 0.29 * r.uniform(0.56, 1.06)
        if close:
            proximity *= max(0.47, (4 / max(4, count)) ** 0.19)
        when = (
            (0.013 if speaker == 0 else 0.55 * speaker + r.uniform(0.12, 0.36))
            if close
            else r.uniform(-1.5, 2.25)
        )
        while when < seconds:
            strength = at(max(0, when), times, gains)
            mood = r.random()
            kind = (
                "breath"
                if mood < 0.105
                else "cough"
                if mood < 0.155
                else "laugh"
                if mood < 0.25
                else "phrase"
            )
            if strength < 0.31 and r.random() < 0.57:
                kind = "breath"
            hz = base * r.uniform(0.93, 1.06) * (0.9 + 0.1 * strength)
            x = utter(r, hz, scale, kind, close)
            gain = proximity * r.uniform(0.65, 1.01)
            if close:
                x = fade(1.63 * np.tanh(x / 1.63), 0.049, 0.055)
            lay(body if close else distant, x, when, gain, pan)
            end = when + len(x) / RATE
            if events is not None and end > 0:
                events.append(
                    (
                        max(when, 0),
                        min(end, seconds),
                        kind,
                        speaker + 1,
                        hz,
                        pan,
                        "near" if close else "far",
                    )
                )
            gap = r.uniform(0.21, 1.27) if close else r.exponential(2.45) + 1.05
            when = end + gap / np.clip(strength**0.58, 0.51, 1.34)
    # Slight wall return. Keep enough high band for the three nearest mouths.
    for j in range(2):
        body[:, j] = lfilter([0.63], [1, -0.37], body[:, j])
        distant[:, j] = lfilter([0.615], [1, -0.385], distant[:, j])
    y = body + distant
    for lag, g in [
        (0.024, 0.183),
        (0.043, 0.11),
        (0.061, 0.074),
        (0.086, 0.096),
        (0.116, 0.063),
        (0.175, 0.044),
    ]:
        off = round(RATE * lag)
        if off < n:
            y[off:] += y[:-off, ::-1] * g
    # Low room movement stops the spaces between speakers from becoming loopable silence.
    r = rng(seed, 119)
    for ch in range(2):
        y[:, ch] += 0.042 * norm(filter_band(r.standard_normal(n), 539, 681))
    for i in range(0, n, RATE * 5):
        j = min(n, i + RATE * 5)
        y[i:j] *= at(np.arange(i, j) / RATE, times, gains)[:, None]
    y *= 0.0501 * min(1.15, (count / 12) ** 0.263) * min(1.0, (66 / count) ** 0.32)
    y = 0.43 * np.tanh(y / 0.43)
    return fade(resample_poly(y, 3, 1, axis=0)[: samples(seconds)].astype("f"), 0.042, 0.143)
