"""Voice-guided spectral attenuation, adapted from the MIT sound-base-v1 implementation."""

from scipy.ndimage import gaussian_filter1d, maximum_filter1d
from scipy.fft import rfft, irfft
import numpy as np
from dsp import FS, db, level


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
