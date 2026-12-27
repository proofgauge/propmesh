"""Original non-musical test material. No recorded signals or network resources."""

from pathlib import Path
import wave
import numpy as np
from math import pi

SR = 48000


def wav(path, a):
    a = np.asarray(a)
    if a.ndim == 1:
        a = a[:, None]
    assert np.isfinite(a).all() and abs(a).max() < 1
    with wave.open(str(path), "wb") as w:
        w.setnchannels(a.shape[1])
        w.setframerate(SR)
        w.setsampwidth(2)
        w.writeframes(np.rint(a * 32767).astype("<i2").tobytes())


def load(path):
    with wave.open(str(path)) as w:
        if w.getsampwidth() != 2 or w.getframerate() != SR:
            raise ValueError("review audio must be 48k PCM16")
        return (
            np.frombuffer(w.readframes(w.getnframes()), "<i2").reshape(-1, w.getnchannels()).astype(float)
            / 32768.0
        )


def rms(x):
    return np.sqrt(np.mean(x * x))


def tone(g, n, hz, spread):
    freq = np.fft.rfftfreq(n, 1 / SR)
    roll = np.exp(-0.5 * ((freq - hz) / spread) ** 2)
    b = np.fft.irfft(np.fft.rfft(g.normal(size=n)) * roll, n=n)
    return b / max(rms(b), 1.0e-12)


def samples(sec):
    return np.arange(round(sec * SR)) / SR


BANK = {
    "hit__bronze__stone": ([276, 729, 889, 1478, 1737, 2942, 3879], 0.316, 0.93),
    "close__bronze__iron": ([913, 1419, 2564, 3667, 5568], 0.054, 1.13),
    "close__wood__wood": ([83, 156, 196, 233, 457, 712, 926, 1306], 0.113, 1.07),
    "place__ceramic__stone": ([555, 959, 1431, 2798, 3095], 0.119, 0.64),
    "release__ceramic__stone": ([992, 1639, 2387], 0.024, 2.94),
    "drop__ceramic__stone": ([431, 672, 1163, 1535, 2193, 3554], 0.083, 1.82),
    "drop__stone__wood": ([114, 189, 353, 635, 1259], 0.061, 1.23),
    "drop__stone__stone": ([102, 249, 501, 1132, 2679], 0.052, 1.94),
    "step__leather__stone": ([83, 165, 326, 1580], 0.052, 2.63),
    "hit__stone__wood": ([122, 275, 371, 599, 1008], 0.065, 1.25),
}


def impact(seed, freq, tau, noise, click):
    g = np.random.default_rng(seed)
    t = samples(tau * 6 + 0.12)
    x = np.zeros_like(t)
    for j, f in enumerate(freq):
        env = np.exp(-t / tau * (1 + 0.45 * j))
        x += np.sin(2 * pi * t * f + g.uniform(0, 2 * pi)) * env / (1 + j * 0.48)
    x += tone(g, len(t), 197, 139) * np.exp(-18 * t) * noise * 0.48
    x += tone(g, len(t), 2294, 1673) * np.exp(-263 * t) * noise
    x *= 1 - np.exp(-3500 * t)
    if click:
        # A wooden frame has one aftershock, the metal catch has two.
        for sec, level in click:
            shift = int(SR * sec)
            x[shift:] += level * x[:-shift].copy()
    return x * 0.78 / np.max(abs(x))


def grit():
    g = np.random.default_rng(211)
    t = samples(2.6)
    grains = np.maximum(g.uniform(size=len(t)) - 0.974, 0) * 41.0
    grains *= 0.27 + np.square(np.sin(15 * t + 0.46 * np.sin(24 * t)))
    z = tone(g, len(t), 947, 785) + 0.33 * tone(g, len(t), 2967, 1482)
    a = np.convolve(grains, np.exp(-np.arange(140) / 54) * np.sin(np.arange(140) * 0.118), "same")
    a = (a + 0.33 * z) * np.minimum(1, t * 100) * np.minimum(1, (t[-1] - t) * 57)
    return 0.74 * a / max(abs(a))


def utterance():
    # Short, nonverbal voiced breath with a changing glottal rate and resonances.
    t = samples(7.0)
    g = np.random.default_rng(2301)
    x = np.zeros_like(t)
    for start, length, low in [(4.33, 0.42, 1.0), (4.807, 0.805, 0.0)]:
        u = t - start
        active = (u >= 0) & (u < length)
        v = u[active] / length
        n = len(v)
        voiced = 121 - 19 * v + 8 * np.sin(v * 4.9) + 1.3 * g.standard_normal(n)
        phase = np.cumsum(voiced) * 2 * pi / SR
        z = np.zeros(n)
        for h in range(1, 43):
            f = voiced * h
            spectrum = 0.28 / h + 0.35 * np.exp(-0.5 * ((f - (662 - 371 * low - 213 * v)) / 91) ** 2)
            spectrum += 0.176 * np.exp(-0.5 * ((f - (1106 + 112 * low + 132 * v)) / 127) ** 2)
            spectrum += 0.042 * np.exp(-0.5 * ((f - 2493) / 202) ** 2)
            z += np.sin(h * phase + 0.15 * h) * spectrum
        z += tone(g, n, 2187, 1377) * (0.008 + 0.026 * v)
        x[active] = (z / rms(z)) * 0.071 * np.minimum(1, 9 * v) * np.minimum(1, 5 * (1 - v))
    return x


def generate(base="examples"):
    p = Path(base)
    bank = p / "bank"
    bank.mkdir(parents=True, exist_ok=True)
    for j, (name, spec) in enumerate(BANK.items()):
        clicks = (
            [(0.032, 0.51), (0.084, 0.2)]
            if "bronze__iron" in name
            else [(0.053, 0.54)]
            if name.startswith("close")
            else []
        )
        wav(bank / (name + ".wav"), impact(992 + j, *spec, clicks))
    wav(bank / "scrape__ceramic__stone.wav", grit())
    wav(p / "utterance.wav", utterance())


if __name__ == "__main__":
    generate()
