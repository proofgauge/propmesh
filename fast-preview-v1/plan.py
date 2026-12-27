"""Procedurally synthesise five vowel timing cues and two load-test timelines."""

import json
import wave
from pathlib import Path

import numpy as np


def cue(index, path):
    t = np.arange(23040) / 48000
    pitch = 124 + 10 * np.sin(7 * t) - 14 * t
    phase = np.cumsum(pitch) / 48000
    s = 0
    for k in range(1, 47):
        x = pitch * k
        formants = [
            (730, 1210, 2570),
            (265, 2280, 3100),
            (310, 1320, 2300),
            (515, 1860, 2560),
            (503, 895, 2370),
        ][index]
        strength = sum(
            f * np.exp(-(((x - a) / w) ** 2))
            for f, a, w in zip([1, 0.51, 0.22], formants, [100, 145, 260], strict=True)
        )
        s += (strength + 0.06) * np.sin(phase * k * 2 * np.pi) / k**0.76
    s = s / np.max(np.abs(s)) * np.minimum(1, t * 18) * np.minimum(1, (0.48 - t) * 5)
    with wave.open(str(path), "wb") as w:
        w.setparams((1, 2, 48000, 0, "NONE", "NONE"))
        w.writeframes((s * 8300).astype("<i2").tobytes())


def build():
    folder = Path("fixtures")
    for j in range(5):
        cue(j, folder / f"guide{j}.wav")
    setups = json.loads(Path("setups.json").read_text())
    for length, count, fps, stem in [(60, 10, 12, "minute"), (900, 200, 4, "long")]:
        if stem == "minute":
            setups["05"]["to"] = {"eye": [-1.54, -8.28, 1.32], "aim": [-0.42, -3.5, 1.04]}
            setups["06"]["to"] = {"eye": [-0.84, 0.62, 2.11], "aim": [-0.27, 9.73, 1.61]}
        else:
            setups = json.loads(Path("setups.json").read_text())
        cuts = [
            dict(at=j * length / count, setup=f"{j % 10 + 1:02}", offset=(j // 10) * 0.25)
            for j in range(count)
        ]
        voices = [dict(at=c["at"] + 0.65, file=f"guide{j % 5}.wav") for j, c in enumerate(cuts)]
        spec = dict(end=length, fps=fps, size=[640, 360], setups=setups, cuts=cuts, voices=voices)
        (folder / (stem + ".json")).write_text(json.dumps(spec, indent=1) + "\n")


if __name__ == "__main__":
    build()
