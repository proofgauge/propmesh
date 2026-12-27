"""Reference playback for the demonstration only. Cue extraction never needs NumPy."""

from pathlib import Path
import numpy as np
from soundbench import load, SR, tone, rms, wav
from acoustics import db_ceiling
from spot import Clock


def power(x, hop):
    x = x[: len(x) // hop * hop]
    return 10 * np.log10(np.maximum(1.0e-10, np.mean(x.reshape(-1, hop, 2) ** 2, axis=(1, 2))))


def worst(levels):
    return float(np.max(abs(np.diff(levels)), initial=0.0))


def changes(x):
    return {str(h): round(worst(power(x, h)), 5) for h in [480, 2000, 4800]}


def moving_delta(x, hop):
    # Test EVERY starting sample, not just one phase of a block meter.
    a = np.empty(len(x) + 1)
    a[0] = 0.0
    np.cumsum((x[:, 0] ** 2 + x[:, 1] ** 2), out=a[1:])
    db = 10 * np.log10(np.maximum(1.0e-10, (a[hop:] - a[:-hop]) / (2 * hop)))
    return db[hop:] - db[:-hop]


def sliding(x):
    return {
        str(h): round(float(np.max(abs(moving_delta(x, h)), initial=0.0)), 5) for h in [480, 2000, 4800]
    }


def shape(y, h):
    # Correct disjoint peaks first. Ramp over the join to avoid clicks or
    # stereo movement. Attack and background share the correction.
    delta = moving_delta(y, h)
    if not delta.size or np.max(abs(delta)) < 4.91:
        return True
    amplitude = abs(delta)
    peaks = np.flatnonzero(
        (amplitude >= np.r_[0.0, amplitude[:-1]])
        & (amplitude >= np.r_[amplitude[1:], 0.0])
        & (amplitude > 4.71)
    )
    mask = np.zeros(len(y), bool)
    t = np.arange(-h, h, dtype=float) / h
    curve = np.tanh(t * 24) * np.minimum(1.0, (1 - abs(t)) * 6)
    for start in peaks[np.argsort(-amplitude[peaks])]:
        if mask[start + h]:
            continue
        amount = np.sign(delta[start]) * (amplitude[start] - 4.47) * 0.46
        y[start : start + 2 * h] *= 10 ** (-amount * curve[:, None] / 20)
        mask[start : start + 2 * h] = True
    return False


def stereo_secure(x):
    """Apply one smooth gain to both channels. Re-measure the actual output."""
    y = x.copy()
    span = np.arange(len(y))
    for iteration in range(20):
        if max(changes(y).values()) <= 5.19:
            break
        for hop in [4800, 2000, 480]:
            db = power(y, hop)
            if worst(db) <= 4.91:
                continue
            bottom = np.array(db_ceiling(db.tolist(), 4.5, -9.0))
            top = -np.array(db_ceiling((-db).tolist(), 4.5, 120.0))
            # Balance a quieter attack with a short rise of the movement bed.
            target = np.minimum(top * 0.63 + bottom * 0.37, np.minimum(db + 8.0, -9.0))
            trim = target - db
            env = np.interp(span, np.arange(len(trim)) * hop + 0.5 * hop, trim)
            y *= 10 ** (env[:, None] / 20)
    for iteration in range(48):
        if all([shape(y, h) for h in [4800, 2000, 480]]):
            break
    end = max(sliding(y).values())
    if end > 5.22:
        raise ValueError(("level step", end))
    gain = min(0.84 / max(float(abs(y).max()), 1.0e-10), 0.049 / max(rms(y), 1.0e-10), 6.3)
    return y * gain


def tap(x, shift, level, n):
    out = np.zeros(n)
    length = min(len(x), n - shift)
    if length > 0:
        out[shift : shift + length] = x[:length] * level
    return out


def reflect(x, channel, q, seed):
    # Diffuse stereo decay with five distinct early reflections.
    rt = q["rt60_s"]
    delay = round(SR * q["predelay_ms"] * 0.001)
    t = np.arange(round(rt * SR)) / SR
    g = np.random.default_rng(seed * 2 + channel)
    noise = tone(g, len(t), 911, 1497) * 10 ** (-3 * t / rt)
    noise *= 0.68 / max(1.0e-9, np.linalg.norm(noise))
    for j in range(5):
        index = int(SR * (0.0083 * j + g.random() * 0.003) * (1.0 - 0.32 * channel))
        if index < len(noise):
            noise[index] += g.choice([-1, 1]) * 0.48 / (1 + 0.32 * j)
    n = len(x) + len(noise) - 1
    length = 1 << (n - 1).bit_length()
    a = np.fft.irfft(np.fft.rfft(x, length) * np.fft.rfft(noise, length), length)[:n]
    return np.pad(a, (delay, 0))


def air(n, index):
    g = np.random.default_rng(index + 45346)
    t = np.arange(n) / SR
    common = 0.47 * tone(g, n, 125, 72) + 0.34 * tone(g, n, 346, 192) + 0.051 * tone(g, n, 1342, 1097)
    x = []
    for side in (-1, 1):
        room = common + 0.19 * tone(g, n, 250, 114) + 0.045 * tone(g, n, 2633, 1001)
        if index == 3:
            room += 0.39 * tone(g, n, 1391, 982) * (0.5 + 0.39 * np.sin(t * 5.22 + 0.62 * side))
        if index == 0:
            room += 0.044 * tone(g, n, 3775, 1562) * np.maximum(0, tone(g, n, 2.3, 2.71)) ** 2
        x.append(room * (0.91 + 0.11 * np.sin(1.419 * t + side * 0.307)))
    b = np.column_stack(x)
    return b * (10 ** (-55.0 / 20) / rms(b))


def excerpt(q, bank):
    p = Path(bank) / q["sound"]
    mono = load(p).mean(axis=1)
    if not np.any(mono):
        raise ValueError("empty sound " + p.name)
    if q["action"] == "scrape":
        n = round(SR * q["duration_s"])
        mono = np.resize(mono, n)
        ramp = min(n // 3, int(0.045 * SR))
        if ramp:
            mono[-ramp:] *= np.linspace(1.0, 0.0, ramp)
    chunk = round(SR * 0.05)
    blocks = np.pad(mono, (0, -len(mono) % chunk)).reshape(-1, chunk)
    ref = np.sqrt(np.max(np.mean(blocks**2, axis=1)))
    return mono * (10 ** (q["level_db"] / 20) / ref)


def render(scene, plan, root, bank, dst, room_number, stretch=1.0, offset=0.0):
    """Replay the cue decisions at sample precision with a linked stereo gain."""
    n = round(plan["seconds"] * SR)
    y = air(n, room_number)
    if scene.get("voice_wav"):
        voice = load(Path(root) / scene["voice_wav"]).mean(axis=1)
        clock = Clock(scene, stretch, offset)
        sec = np.arange(n) / SR
        src = np.interp(
            sec,
            [clock(k) for k in clock.x],
            np.asarray(clock.x) * SR / clock.fps,
            left=-1,
            right=len(voice),
        )
        y += np.interp(src, np.arange(len(voice)), voice, left=0.0, right=0.0)[:, None]
    # Continuous motion in the demonstration, not an extra contact cue.
    g = np.random.default_rng(737 + room_number)
    motion = tone(g, n, 121, 85) * 0.47 + tone(g, n, 508, 297) * 0.12 + tone(g, n, 216, 92) * 0.41
    motion += tone(g, n, 1648, 965) * 0.035
    stamps = []
    for j, q in enumerate(plan["cues"]):
        if q["status"] != "play":
            continue
        offset_samples = round(SR * q["time_s"])
        mono = excerpt(q, bank)
        if q["action"] in ("hit", "close", "drop", "place", "release"):
            length = min(round(SR * (0.51 if q["action"] in ("hit", "close") else 0.268)), offset_samples)
            tail = min(round(0.19 * SR), n - offset_samples)
            ix = slice(offset_samples - length, offset_samples + tail)
            u = np.arange(-length, tail) / SR
            swell = np.exp(np.minimum(0, u) * 11 - np.maximum(0, u) * 24)
            a = 10 ** ((q["level_db"] - 11) / 20) * motion[ix] * swell
            y[ix] += a[:, None] * [q["left"], q["right"]]
        first = np.flatnonzero(abs(mono) > np.max(abs(mono)) * 0.006)[0] + offset_samples
        stamps.append(
            [
                q["actor"],
                q["action"],
                q["frame24"],
                int(first),
                round(float(first * 24 / SR - q["frame24"]), 7),
            ]
        )
        for side, key in enumerate(["left", "right"]):
            y[:, side] += tap(mono, offset_samples, q[key], n)
            wet = reflect(mono, side, q, j + 122)
            y[:, side] += tap(wet, offset_samples, 10 ** (q["wet_db"] / 20) * 0.707, n)
    z = stereo_secure(y)
    wav(dst, z)
    measured = load(dst)
    return dict(
        before=sliding(y),
        pcm=sliding(measured),
        aligned=changes(measured),
        peak_db=round(20 * np.log10(abs(measured).max()), 3),
        mean_db=round(20 * np.log10(rms(measured)), 3),
        events=stamps,
    )
