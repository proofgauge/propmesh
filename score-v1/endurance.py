"""Render and measure twice. A fresh stream is written for every timed pass."""

import csv, hashlib, time, tempfile
from pathlib import Path
from scipy.io.wavfile import write
import numpy as np
from conductor import score, Scene, PALETTES
from dsp import FS
from meter import dynamics


def check():
    names = list(PALETTES)
    scenes = [Scene(30, names[i % 7], (i // 7) % 3 + 1) for i in range(40)]
    digests = []
    with open("endurance.csv", "w") as f:
        log = csv.writer(f, lineterminator="\n")
        log.writerow(
            "run seconds frames wall_s process_s peak_abs rise_dB core_min_dBFS pcm_digest".split()
        )
        for j in range(2):
            with tempfile.TemporaryDirectory() as folder:
                path = Path(folder) / "bounce.wav"
                start = time.perf_counter()
                before = time.process_time()
                wave, _ = score(scenes, 2719)
                write(path, FS, wave)
                cpu = time.process_time() - before
                elapsed = time.perf_counter() - start
                h = hashlib.sha256()
                with path.open("rb") as inp:
                    while b := inp.read(1024 * 1024):
                        h.update(b)
                rise, floor = dynamics(wave)
                peak = max(float(np.max(wave)), -float(np.min(wave)))
                row = [
                    j + 1,
                    len(wave) / FS,
                    len(wave),
                    round(elapsed, 3),
                    round(cpu, 3),
                    peak,
                    rise,
                    floor,
                    h.hexdigest(),
                ]
                print(row, flush=True)
                log.writerow(row)
                f.flush()
                assert len(wave) == FS * 1200 and peak < 1 and floor > -60
                digests.append(h.digest())
                del wave
                assert cpu <= 300 and elapsed <= 300 and rise <= 6
    assert digests[0] == digests[1]


if __name__ == "__main__":
    check()
