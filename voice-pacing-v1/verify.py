"""Measure final WAVs independently. Run with python verify.py from this directory."""

import csv
import json
from pathlib import Path

import numpy as np
from charts import CASES
from scipy.signal import find_peaks
from sound import ceiling_envelope, db, loudness, read


def fundamental(y, fs):
    # Estimate the first strong autocorrelation peak with local interpolation.
    z = y - np.mean(y)
    if np.mean(z * z) < 0.0006:
        return None
    first, stop = round(fs / 390), round(fs / 90)
    corr = np.correlate(z, z, "full")[len(z) - 1 : len(z) + stop]
    p = np.r_[0.0, np.cumsum(z.astype("d") ** 2)]
    scores = corr / np.maximum(
        1e-9, np.sqrt((p[-1] - p[: len(corr)]) * p[len(z) - len(corr) + 1 :][::-1])
    )
    ix = find_peaks(scores, height=0.77)[0]
    ix = ix[(ix > first) & (ix < stop)]
    if not len(ix):
        return None
    i = ix[0]
    return fs / (
        i + 0.5 * (scores[i + 1] - scores[i - 1]) / (2 * scores[i] - scores[i + 1] - scores[i - 1])
    )


def inspect(root):
    with (root / "changes.csv").open(newline="") as fp:
        rows = list(csv.DictReader(fp))
    sounds = {}
    peaks = {}
    levels = {}
    for k in ("before", "after"):
        fs, x = read(root / (k + ".wav"))
        sounds[k] = x
        peaks[k] = round(db(ceiling_envelope(x, fs).max()), 3)
        levels[k] = round(loudness(x, fs), 3)
        assert abs(levels[k] + 16) <= 1 and peaks[k] < 0
    diffs = []
    all_voiced = 0
    for row in rows:
        clips = []
        for k in ["before", "after"]:
            start, stop = [int(row[k + "_" + u]) for u in ["start", "end"]]
            clips.append(sounds[k][start:stop])
        a, b = clips
        size = round(0.022 * fs)
        for i in range(size, len(a) - size, round(0.01 * fs)):
            j = round(i * len(b) / len(a))
            if j < size or j + size > len(b):
                continue
            u = fundamental(a[i - size : i + size], fs)
            if not u:
                continue
            all_voiced += 1
            v = fundamental(b[j - size : j + size], fs)
            if v:
                diffs.append(1200 * np.log2(v / u))
    rates = [float(row["realized"]) for row in rows]
    assert min(rates) >= 0.92 and max(rates) <= 1.06
    result = dict(
        gated_lufs=levels,
        peak_dbtp=peaks,
        min_rate=min(rates),
        max_rate=max(rates),
        voiced=all_voiced,
        paired=len(diffs),
        median_cents=round(float(np.median(diffs)), 3),
        absolute_cents_p50_p95=np.percentile(np.abs(diffs), [50, 95]).round(3).tolist(),
    )
    assert abs(result["median_cents"]) < 5 and len(diffs) > all_voiced * 0.85
    return result


if __name__ == "__main__":
    report = {k: inspect(Path("examples") / k) for k in CASES}
    print(json.dumps(report, indent=2))
    Path("measurements.json").write_text(json.dumps(report, indent=2) + "\n")
