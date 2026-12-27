"""Full duration audit. Every half-second offset, uncompressed samples and 10 ms level steps."""

from concurrent.futures import ProcessPoolExecutor, as_completed
import csv
from pathlib import Path
import numpy as np
from dsp import FS, db, level
from ambient import people, ambience
from rain import storm, intensity, SURFACES
from village import schedule
from collections import Counter

OUT = Path("results")
N = 600
COUNTS = (4, 12, 40, 150)


def save(name, columns, rows, root=OUT):
    with (root / (name + ".csv")).open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(columns.split())
        for row in rows:
            w.writerow([round(float(x), 7) if isinstance(x, (float, np.floating)) else x for x in row])


def range60(events, duration):
    # Count in every [a,a+60), including limiting cases just after a start or end.
    t = np.sort([q[0] for q in events])
    p = np.r_[0, t, t - 60, duration - 60]
    p = p[(p >= 0) & (p <= duration - 60)]
    size = np.searchsorted(t, p + 60) - np.searchsorted(t, p)
    q = p[p < duration - 60]
    after = np.searchsorted(t, q + 60, "right") - np.searchsorted(t, q, "right")
    return int(min(size.min(), after.min())), int(max(size.max(), after.max()))


def inspect(y):
    seconds = len(y) // FS
    assert y.shape == (FS * seconds, 2) and np.isfinite(y).all()
    seen = set()
    repeats = 0
    # Equality uses raw bytes, never a rounded feature or a lossy digest.
    for i in range(0, len(y) - FS + 1, FS // 2):
        block = y[i : i + FS].tobytes()
        repeats += block in seen
        seen.add(block)
    del seen
    power = []
    maxima = []
    peak = 0
    for i in range(0, len(y), FS):
        a = y[i : i + FS].astype(float)
        peak = max(peak, float(abs(a).max()))
        maxima.append(np.max(np.abs(np.diff(y[max(0, i - 1) : i + FS], axis=0))))
        power.extend((a.reshape(100, -1) ** 2).mean(1))
    # Stereo power over 400 ms. Log the worst difference including the opening and tail.
    b = np.cumsum(np.r_[0, power])
    m = 10 * np.log10(np.maximum(1e-16, (b[40:] - b[:-40]) / 40))
    d = abs(np.diff(m))
    return [
        seconds,
        len(m),
        repeats,
        np.sum(d > 6),
        d.max(),
        np.argmax(d) / 100,
        max(maxima),
        peak,
        np.ptp(m[:1961]),
        np.ptp(m),
    ]


CHANGES = [dict(at=134, state="quiet"), dict(at=182, state="rise"), dict(at=222, state="talk")]


def produce(name):
    events = []
    if name == "town":
        seed = 1205
        y = ambience("town", N, seed=seed, events=events)
        lo, hi = range60(events, N)
        assert 12 <= lo <= hi <= 25
        save("lane", "start_s end_s event seed gain pan cut_Hz", events)
        save(
            "minutes",
            "minute actions mallet bucket door hoof dog call quern",
            (
                [
                    m + 1,
                    sum(e.values()),
                    *[e[k] for k in ("mallet", "bucket", "door", "hoof", "dog", "call", "quern")],
                ]
                for m in range(N // 60)
                for e in [Counter(k[2] for k in events if m * 60 <= k[0] < m * 60 + 60)]
            ),
        )
    elif name in SURFACES:
        seed = 1204
        y = ambience("rain", N, seed=seed, surface=name, events=events)
        ts = np.array([v[0] for v in events])
        a, b = storm(N, seed)
        assert 20 <= np.min(np.diff(a)) <= np.max(np.diff(a)) <= 60
        if name == "roof":
            save("storm", "time_s relative_rate", zip(a, b))
        save(
            name,
            "second intensity hits first_s last_s rms_dBFS",
            (
                [
                    i,
                    intensity(i + 0.5, (a, b)),
                    len(w),
                    w[0] if w.size else "",
                    w[-1] if w.size else "",
                    db(level(y[i * FS : (i + 1) * FS])),
                ]
                for i in range(N)
                for w in [ts[(ts >= i) & (ts < i + 1)]]
            ),
        )
    else:
        seed = 272
        count = int(name)
        y = people(N, count, seed, changes=CHANGES, events=events)
        assert {e[2] for e in events} == {"phrase", "laugh", "breath", "cough"}
        assert {e[3] for e in events} == set(range(1, count + 1))
        assert db(level(y[190 * FS : 218 * FS]) / level(y[140 * FS : 179 * FS])) > 16
        save("voices" + name, "start_s end_s event speaker reference_Hz pan distance", sorted(events))
    row = [name, seed, len(events), *inspect(y)]
    print(*row, flush=True)
    return row


HEADER = "sound seed events seconds windows repeats jumps max_jump_dB window_start_s max_sample_step peak range_first20_dB range_dB"


def audit():
    names = ("150", "40", "town", "12", "4", *SURFACES)
    with ProcessPoolExecutor(3) as pool:
        jobs = [pool.submit(produce, name) for name in names]
        rows = [j.result() for j in as_completed(jobs)]
    save("soak", HEADER, sorted(rows))
    for r in rows:
        assert r[3] == N and r[5] == r[6] == 0 and r[9] < 0.25 and r[10] < 1, r


if __name__ == "__main__":
    audit()
