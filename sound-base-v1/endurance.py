"""Run all eight ten-minute streams. No intermediate recording is required."""

import csv
import subprocess
import numpy as np
from concurrent.futures import ProcessPoolExecutor
from ambient import PLACES, stream
from dsp import FS, samples
from meter import BASE, RAW, METER, binary, read_summary


def soak(item):
    i, kind = item
    seed = 291 + i
    proc = subprocess.Popen(
        BASE + RAW + METER,
        stdin=subprocess.PIPE,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
    )
    seen = set()
    vectors = []
    clips = 0
    largest = 0.0
    n = 0
    previous = None
    seam = 0.0
    try:
        for tile in stream(kind, 600, seed=seed):
            proc.stdin.write(binary(tile))
            n += len(tile)
            clips += int(np.sum(np.abs(tile) >= 1))
            if previous is not None:
                seam = max(seam, np.max(abs(tile[0] - previous)))
            previous = tile[-1].copy()
            largest = max(largest, np.max(np.abs(np.diff(tile, axis=0))))
            # 1-second, stereo windows. Keep the whole byte sequence for exact equality.
            for span in tile.reshape(-1, FS, 2):
                seen.add(span.tobytes())
                v = span.reshape(4000, 12, 2).mean(1).mean(1)
                v -= v.mean()
                vectors.append(v / max(np.linalg.norm(v), 1e-10))
        proc.stdin.close()
        m = read_summary(proc.stderr.read())
        assert proc.wait() == 0
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait()
    a = np.stack(vectors)
    corr = np.max(abs(a @ a.T - np.eye(len(a))))
    assert n == 600 * FS and len(seen) == 600 and clips == 0
    assert corr < 0.98 and m[2] <= -1 and seam <= largest
    return [
        kind,
        seed,
        n / FS,
        len(seen),
        round(float(corr), 5),
        round(float(seam), 7),
        round(float(largest), 7),
        *m,
        clips,
    ]


if __name__ == "__main__":
    with (
        ProcessPoolExecutor(3) as pool,
        open("ten_minutes.csv", "w", encoding="utf-8", newline="") as fp,
    ):
        w = csv.writer(fp, lineterminator="\n")
        w.writerow(
            "place seed seconds unique_seconds max_abs_corr max_join_delta max_internal_delta I_LUFS LRA_LU dBTP clipped_samples".split()
        )
        for row in pool.map(soak, enumerate(PLACES)):
            print(*row, flush=True)
            w.writerow(row)
            fp.flush()
