"""Compare local authorized clips. The key is written outside the listener folder."""

import argparse, csv, random
from pathlib import Path
from dsp import FS, level, samples, fade, silence
from meter import decode
from phrases import PALETTES
from scipy.io.wavfile import write
import numpy as np


def trials(reference, folder, seed):
    if folder.exists():
        raise FileExistsError(folder)
    folder.mkdir(parents=True)
    r = random.Random(seed)
    mapping = []
    for i in range(10):
        k = i % 7
        name = list(PALETTES)[k]
        a = decode(reference / (name + ".wav"))
        b = decode(Path("listening") / (str(k + 1) + "-" + name + "-1.m4a"))
        size = samples(5)
        if min(len(a), len(b)) < size:
            raise ValueError("five seconds needed")
        where = samples([0, 3, 6, 2, 7, 0, 10, 13, 18, 16][i])
        where = min(min(len(a), len(b)) - size, where)
        key = r.randrange(2)
        clips = []
        for u in ((a, b) if key else (b, a)):
            x = fade(u[where : where + size], 0.06, 0.19)
            if level(x) < 1e-6:
                raise ValueError("silent excerpt")
            clips.append(x * (0.061 / level(x)))
        y = np.vstack([clips[0], silence(0.48), clips[1]])
        y *= min(1, 0.88 / np.max(abs(y)))
        write(folder / f"{i+1:02d}.wav", FS, np.int16(y * 32767))
        mapping.append([i + 1, where / FS, "AB"[key]])
    with (folder.parent / (folder.name + "-answers.csv")).open("x") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["trial", "at_s", "candidate"])
        w.writerows(mapping)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("reference", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--seed", type=int, default=43)
    a = p.parse_args()
    trials(a.reference, a.output, a.seed)
