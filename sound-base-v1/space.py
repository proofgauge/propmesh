"""Room reflections and a speech-driven spectral side chain."""

from dataclasses import dataclass
from itertools import product
from math import sqrt, ceil
import numpy as np
from scipy.signal import oaconvolve
from scipy.ndimage import gaussian_filter1d, maximum_filter1d
from scipy.fft import rfft, irfft
from dsp import FS, clock, samples, noise, rng, fade, db, level, join

ABSORB = {"stone": 0.046, "wood": 0.147, "cloth": 0.49, "earth": 0.242, "lime": 0.09}


@dataclass(frozen=True)
class Chamber:
    size: tuple
    walls: str
    floor: str
    ceiling: str
    open_air: bool = False

    def time(self):
        a, b, c = self.size
        if not all(1 <= q <= 150 for q in self.size):
            raise ValueError("room dimensions in metres")
        if self.open_air:
            return 0.0
        sabins = 2 * (a + b) * c * ABSORB[self.walls] + a * b * (
            ABSORB[self.floor] + ABSORB[self.ceiling]
        )
        return min(5.0, 0.161 * a * b * c / (sabins + 0.0045 * a * b * c))


ROOMS = {
    "outside": Chamber((37.0, 49.0, 10.0), "earth", "earth", "earth", True),
    "small": Chamber((3.63, 4.6, 2.56), "lime", "wood", "cloth"),
    "hall": Chamber((9.0, 13.0, 6.5), "stone", "stone", "wood"),
}


def response(room, seed=19):
    """Relative to the direct sound. Direct arrival stays at sample zero."""
    if isinstance(room, str):
        room = ROOMS[room]
    decay = room.time()
    dims = np.array(room.size, float)
    r = rng(seed)
    mouth = dims * np.array([0.283, 0.318, 0.394])
    ears = dims * np.array([0.634, 0.593, 0.409])
    if room.open_air:
        mouth[2] = 1.32
        ears[2] = 1.541
    direct = np.linalg.norm(mouth - ears)
    ir = np.zeros((samples(max(0.25, 1.16 * decay + 0.104)), 2), "f")
    ir[0] = 1.0
    for axis, d in enumerate(dims):
        for top in (0, 1):
            if room.open_air and (axis != 2 or top):
                continue
            virtual = mouth.copy()
            virtual[axis] = 2 * top * d - mouth[axis]
            v = virtual - ears
            dist = np.linalg.norm(v)
            material = room.walls if axis != 2 else room.ceiling if top else room.floor
            amp = 0.321 * sqrt(1 - ABSORB[material]) * min(1, direct / dist)
            if room.open_air:
                amp *= 0.48
            for ch, sign in enumerate([-1, 1]):
                dt = (dist - direct - sign * 0.071 * v[0] / dist) / 343.0
                k = max(1, samples(dt))
                if k < len(ir):
                    ir[k, ch] += amp * (1 + sign * 0.27 * v[0] / dist)
    if decay:
        onset = 0.011 + 0.003 * np.sqrt(dims[0] * dims[1])
        t = clock(decay * 1.013)
        for ch in range(2):
            late = noise(r, len(t), 89, 3197) * np.exp(-6.907755 * t / decay)
            late += 0.451 * noise(r, len(t), 3197, 9900) * np.exp(-10.18 * t / decay)
            late = fade(late, 0.014, 0.055)
            late *= min(0.59, 0.28 * sqrt(decay)) / max(np.linalg.norm(late), 1e-9)
            join(ir[:, ch], late, onset)
    return ir


def reflect(x, room="outside", seed=19, tail=False):
    ir = response(room, seed)
    full = np.stack(
        [oaconvolve(x[:, ch], ir[:, ch], mode="full") for ch in range(2)], 1
    )
    return full if tail else full[: len(x)]


def duck(background, voice, amount=13.0, details=False):
    """Same-length stereo, 2048-sample STFT. Never filters the voice itself."""
    if not 0 <= amount <= 24:
        raise ValueError("attenuation in dB")
    speech = np.asarray(voice, "f")
    if speech.ndim == 2:
        speech = speech.mean(1)
    if speech.ndim != 1 or background.shape != (len(speech), 2):
        raise ValueError("speech length mismatch")
    if not np.isfinite(speech).all():
        raise ValueError("bad speech samples")
    n = 2048
    hop = 512
    pad = n
    window = np.sqrt(np.hanning(n + 1)[:-1]).astype("f")
    margin = n + (-len(speech)) % hop
    v = np.pad(speech, (pad, margin))
    b = np.pad(background, ((pad, margin), (0, 0))).astype("f")

    def blocks(a):
        return np.lib.stride_tricks.sliding_window_view(a, n, axis=0)[::hop]

    # Keep a compact set of spectral profiles. Smooth more broadly toward the high end.
    rms = level(speech)
    if rms < 1e-7 or amount == 0:
        res = background.copy()
        return (res, None) if details else res
    output = np.zeros_like(b)
    for start in range(0, len(blocks(v)), 180):
        stop = min(len(blocks(v)), start + 180)
        lo = max(0, start - 48)
        hi = min(len(blocks(v)), stop + 48)
        bins = np.abs(rfft(blocks(v)[lo:hi] * window, axis=-1)) ** 2
        centres = np.fft.rfftfreq(n, 1 / FS)
        weight = np.clip(centres / 3700, 0, 1)
        profile = (1 - weight) * gaussian_filter1d(
            bins, 3, axis=1
        ) + weight * gaussian_filter1d(bins, 13, axis=1)
        floor = profile.max(1, keepdims=True) * 0.007 + 1e-14
        mask = profile / (profile + floor)
        energy = np.sqrt(bins.sum(1) * 4 / (n * n))
        active = np.clip((db(energy / max(1e-9, rms)) + 38) / 28, 0, 1)
        need = (0.085 + 0.915 * mask) * active[:, None]
        # Peak hold for a syllable plus a short, symmetric smoothing window.
        need = maximum_filter1d(need, 15, axis=0, origin=4, mode="nearest")
        need = gaussian_filter1d(need, 3.51, axis=0)
        need = need[start - lo : stop - lo]
        gain = 10 ** (-amount * need / 20)
        spec = rfft(blocks(b)[start:stop] * window, axis=-1)
        framed = irfft(spec * gain[:, None, :], n=n, axis=-1) * window * 0.5
        for j, q in enumerate(framed):
            i = (start + j) * hop
            output[i : i + n] += q.T
    result = output[pad : pad + len(speech)]
    if details:
        return result, round(float(db(level(result) / max(level(background), 1e-9))), 3)
    return result
