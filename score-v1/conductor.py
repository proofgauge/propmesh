"""Offline cue placement, reproducible rendering and speech mixing."""

import ctypes as ct
import json
from pathlib import Path
from math import fsum
import numpy as np
from scipy.ndimage import maximum_filter1d, uniform_filter1d, minimum_filter1d
from phrases import Scene, PALETTES, arrange
from dsp import FS, db, samples, silence, fade
from notch import duck

HERE = Path(__file__).resolve().parent
TYPES = np.dtype(
    [
        ("offset", "<i4"),
        ("gate", "<i4"),
        ("kind", "<i4"),
        ("key", "<f4"),
        ("vol", "<f4"),
        ("pan", "<f4"),
        ("attack", "<f4"),
        ("seed", "<u4"),
    ]
)


def load(path):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    scenes = [Scene(**d) for d in data["scenes"]]
    return scenes, data.get("seed", 2719)


def voice_power(voice):
    x = np.asarray(voice, "f")
    if x.ndim == 2:
        x = x.mean(axis=1)
    if x.ndim != 1 or not np.isfinite(x).all():
        raise ValueError("invalid voice buffer")
    hop = FS // 100
    return np.sqrt(np.mean(np.pad(x, (0, -len(x) % hop)).reshape(-1, hop) ** 2, 1))


def align(scenes, voice=None, quiet=None):
    """Keep total duration fixed. Move a cut only into a verified 180 ms pause."""
    stops = [fsum(s.seconds for s in scenes[: i + 1]) for i in range(len(scenes))]
    if not stops or stops[-1] > 3600:
        raise ValueError("supply between .25 s and one hour")
    result = [0.0]
    status = []
    if voice is not None:
        if abs(len(voice) - samples(stops[-1])) > 1:
            raise ValueError("voice length differs from table")
        e = voice_power(voice)
        floor = max(float(np.percentile(e, 98)) * 0.038, 1.0e-5)
        gates = maximum_filter1d(e, 19, mode="nearest") < floor
        pauses = (np.flatnonzero(gates) + 0.5) * 0.01
    else:
        pauses = None
    if quiet is not None:
        ranges = np.asarray(quiet, float)
        if (
            ranges.ndim != 2
            or ranges.shape[1] != 2
            or not np.isfinite(ranges).all()
            or np.any(ranges[:, 1] <= ranges[:, 0])
        ):
            raise ValueError("invalid pause list")
        if pauses is None:
            pauses = np.arange(0, stops[-1], 0.01)
        keep = np.zeros(len(pauses), bool)
        for a, b in ranges:
            keep |= (pauses >= a + 0.09) & (pauses <= b - 0.09)
        pauses = pauses[keep]
    for j, t in enumerate(stops[:-1]):
        at = t
        tag = "table"
        if pauses is not None:
            window = min(2.5, 0.39 * min(scenes[j].seconds, scenes[j + 1].seconds))
            near = pauses[abs(pauses - t) <= window]
            if len(near):
                at = float(near[np.argmin(abs(near - t))])
                tag = "pause"
            else:
                tag = "no pause"
        result.append(at)
        status.append((t, at, tag))
    result.append(stops[-1])
    return result, status


def perform(events, n, plain=False):
    lib = ct.CDLL(str(HERE / "libhall.so"))
    lib.perform.argtypes = [
        ct.c_void_p,
        ct.c_int,
        ct.c_void_p,
        ct.c_int,
        ct.c_float,
        ct.c_float,
        ct.c_int,
    ]
    lib.perform.restype = ct.c_int
    y = np.zeros((n, 2), "f")
    table = np.ascontiguousarray(sorted(events, key=lambda e: e[0]), dtype=TYPES)
    if lib.perform(
        y.ctypes.data,
        len(y),
        table.ctypes.data,
        len(table),
        2.86,
        0.04 if plain else 0.292,
        int(plain),
    ):
        raise ValueError("native instrument event out of range")
    return y


def levels(y):
    hop = FS // 100
    m = hop * ((len(y) + hop - 1) // hop)
    # Pad only the short final block. Keep the twenty-minute render bounded.
    e = np.empty(m // hop, "f")
    for a in range(0, len(y), 480000):
        part = y[a : a + 480000]
        p = np.pad(part, ((0, -len(part) % hop), (0, 0)))
        e[a // hop : a // hop + len(p) // hop] = np.mean(
            p.reshape(-1, 2 * hop) ** 2, axis=1
        )
    return np.sqrt(e)


def automate(y, gain):
    hop = FS // 100
    p = (np.arange(len(gain)) + 0.5) * hop
    for a in range(0, len(y), FS * 5):
        b = min(a + FS * 5, len(y))
        y[a:b] *= np.interp(np.arange(a, b), p, gain).astype("f")[:, None]


def curb(y):
    """Slope control acts only on rising 60 ms energy, preserving the fade to silence."""
    e = 20 * np.log10(
        np.maximum(0.0001, np.sqrt(np.maximum(0, uniform_filter1d(levels(y) ** 2, 6))))
    )
    # A recent trough constrains a new attack. Ignore the initial fade from silence.
    ix = np.arange(len(e))
    ramp = 0.26 * ix
    ref = np.maximum(e, -32.0) - ramp
    bound = minimum_filter1d(ref, 15, origin=7, mode="nearest") + ramp + 1.15
    trim = np.maximum(e - bound, 0)
    trim = maximum_filter1d(trim, 8, origin=1, mode="nearest")
    automate(y, 10 ** (-uniform_filter1d(maximum_filter1d(trim, 16, origin=7), 9) / 20))


def entry(y):
    """Slow the rise into a loud block. Fades use the same rule as the middle."""
    count = len(y) // (FS // 10)
    if count < 2:
        return
    e = levels(y)[: 10 * count]
    v = db(np.sqrt(np.mean(e.reshape(-1, 10) ** 2, axis=1)))
    ceiling = v.copy()
    for k in range(1, len(v)):
        ceiling[k] = min(v[k], max(-36.0, ceiling[k - 1]) + 4.25)
    gain = 10 ** ((ceiling - v) / 20)
    if gain.min() < 1:
        slow = uniform_filter1d(np.repeat(gain, 10), 3, mode="nearest")
        automate(y, slow)


def finish(y):
    e = levels(y)
    peak = maximum_filter1d(e, 23)
    target = np.percentile(peak, 69)
    if target < 1e-7:
        raise ValueError("silent score")
    gain = np.minimum(1, (target * 0.93 / np.maximum(peak, 1e-9)) ** 0.69)
    gain = uniform_filter1d(uniform_filter1d(gain, 32), 17)
    automate(y, gain)
    rms = np.sqrt(np.mean(levels(y) ** 2))
    y *= min(0.072 / max(rms, 1.0e-8), 0.62 / max(np.max(abs(y)), 1e-8))
    curb(y)
    for z, span in ((y, 0.76), (y[::-1], 1.74)):
        n = min(int(span * FS), len(y) // 3)
        z[:n] *= np.sin(np.linspace(0, np.pi * 0.5, n, dtype="f"))[:, None] ** 2
    entry(y)
    return y


def score(scenes, seed=2719, voice=None, quiet=None, plain=False):
    stops, changes = align(scenes, voice, quiet)
    events = []
    for j, s in enumerate(scenes):
        events.extend(arrange(s, stops[j], stops[j + 1], seed, j))
    n = samples(stops[-1])
    return finish(perform(events, n, plain)), changes


def accompany(music, voice):
    """Two-stage ducking. Return two distinct stems with the speech untouched."""
    if len(voice) != len(music):
        raise ValueError("equal lengths required")
    e = voice_power(voice)
    if not np.max(e) > 1e-6:
        return music.copy(), np.asarray(voice).copy()
    active = e / max(float(np.percentile(e[e > 1e-6], 80)), 1e-7)
    need = np.clip((db(active) + 36) / 24, 0, 1)
    need = maximum_filter1d(need, 31, origin=4, mode="nearest")
    need = uniform_filter1d(uniform_filter1d(need, 15), 13)
    x = duck(music, voice, 13.5)
    gain = 10 ** (-need * 9.5 / 20)
    automate(x, gain)
    return x, np.asarray(voice).copy()
