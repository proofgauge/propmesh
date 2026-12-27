"""Round-trip metering, sample-accurate trigger checks and speech-band statistics."""

import csv
import re
import subprocess
import numpy as np
from scipy.signal import correlate, stft
from meter import BASE, native, export, measure, binary
from dsp import FS, samples, db, level, frame_sample
from objects import MOVING, OBJECTS, MASS
from sound import render, track
from space import duck


def save(path, fields, items):
    with path.open("w", encoding="utf-8", newline="") as fp:
        table = csv.writer(fp, lineterminator="\n")
        table.writerow(fields.split())
        for row in items:
            table.writerow(
                [
                    round(float(q), 6) if isinstance(q, (float, np.floating)) else q
                    for q in row
                ]
            )


def max_m(path):
    p = subprocess.run(
        BASE + ["-i", str(path), "-af", "ebur128=peak=true", "-f", "null", "-"],
        capture_output=True,
        check=True,
    )
    return max(float(v) for v in re.findall(rb"\sM:\s+(-?\d+\.\d+)", p.stderr))


def arrival(y):
    z = np.mean(y.astype(float) ** 2, 1)
    # Two consecutive milliseconds, threshold 34 dB below the loudest 2 ms.
    width = samples(0.002)
    energy = np.cumsum(np.r_[0.0, z])
    envelope = energy[width:] - energy[:-width]
    if envelope.max() < 1e-12:
        raise ValueError("silent cue")
    return int(np.flatnonzero(envelope > envelope.max() * 10 ** (-3.4))[0]) + width // 2


def align(reference, test, at):
    # Align the decoded contact transient by local normalized cross-correlation.
    a = max(0, at - samples(0.011))
    b = min(len(test), at + samples(0.079))
    margin = samples(0.084)
    start = max(0, a - margin)
    end = min(len(test), b + margin)
    needle = reference[a:b].mean(1).astype(float)
    band = test[start:end].mean(1).astype(float)
    c = correlate(band, needle, mode="valid", method="fft")
    energy = np.cumsum(np.r_[0.0, band * band])
    scale = (energy[len(needle) :] - energy[: -len(needle)]) * (needle @ needle)
    score = c / np.sqrt(np.maximum(scale, 1e-12))
    k = int(np.argmax(score))
    return start + k - a, float(score[k])


def sync(scene, y, pcm, marks, file):
    k, at, stop = marks[0]
    cue = scene["cues"][0]
    rate = scene.get("fps", 24)
    start = arrival(pcm)
    diff = start - at
    sample_offset, score = align(y, pcm, at)
    ref = None
    delta = ""
    corr = ""
    hit = ""
    if k in MOVING:
        ref = (
            stop if stop is not None else at + samples(1.041 if k == "door" else 1.539)
        )
        delta, corr = align(y, pcm, ref)
        hit = cue.get("stop_frame", round(ref * rate / FS))
        err = abs(ref + delta - frame_sample(hit, rate))
        assert err <= FS / rate and corr > 0.70
    assert max(abs(diff), abs(sample_offset)) <= FS / rate and score > 0.70, (
        k,
        diff,
        score,
    )
    return [
        file,
        k,
        rate,
        cue["frame"],
        at,
        start,
        diff * 1000 / FS,
        abs(diff) * rate / FS,
        sample_offset,
        score,
        hit,
        delta,
        corr,
    ]


def bands(before, after, voice):
    # Evaluate attenuation using an independent 32 ms, 50%-overlap analysis grid.
    def power(x):
        freq, t, Z = stft(x.mean(1), FS, nperseg=1536, noverlap=768)
        return freq, abs(Z) ** 2

    f, v = power(voice)
    x = power(before)[1]
    y = power(after)[1]
    active = np.sum(v, axis=0) > np.max(np.sum(v, axis=0)) * 10 ** (-2.0)
    chosen = (v > v.max(0) * 0.025) & active
    quiet = (v < v.max(0) * 1.0e-6) & active & (f[:, None] > 3900)

    def change(m):
        return 10 * np.log10(max(1e-14, y[m].sum()) / max(1e-14, x[m].sum()))

    cut = change(chosen)
    assert cut < -4 and np.isfinite(cut)
    return [cut, change(quiet), db(level(after) / level(before))]


FIELDS = "file sound seconds seed target_LUFS I_LUFS LRA_LU true_peak_dBTP sample_peak_dBFS clipped_samples gain_dB max_M_LUFS sample_rate channels"
TIMING = "file sound fps start_frame target_sample measured_sample delta_ms abs_frames correlation_lag_samples correlation stop_frame stop_lag_samples stop_correlation"


def emit(folder, file, name, scene, target, voice=None):
    y, marks = render(scene, voice)
    path = folder / file
    x, record = export(y, path, target)
    spec = native(path)
    assert spec == "48000,2"
    max_level = max_m(path)
    assert abs(record[0] - target) <= 0.50, (file, target, record)
    assert max_level <= -13.99 and record[2] <= -1.0 and record[4] == 0
    row = [file, name, len(y) / FS, scene["seed"], target, *record, max_level, FS, 2]
    timing = sync(scene, y, x, marks, file) if name in OBJECTS else None
    return row, timing
