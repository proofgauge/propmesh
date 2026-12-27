"""Check the rest metric, camera footprint, tile seams and long-range duplication."""

from catalog import KEYS, ROOT, make
from drape import NX, NY, grid, frame
import numpy as np
from PIL import Image
import csv, json, subprocess as sp
from pathlib import Path
from thread import binding, PP, N


def table(stem, head, rows):
    with (ROOT / "results" / (stem + ".csv")).open("w", encoding="utf8", newline="") as f:
        out = csv.writer(f, lineterminator="\n")
        out.writerow(head.split())
        for row in rows:
            out.writerow([round(float(u), 8) if isinstance(u, (float, np.floating)) else u for u in row])


def quality(c, g):
    dx = np.linalg.norm(np.diff(g, axis=1), axis=-1)
    dz = np.linalg.norm(np.diff(g, axis=0), axis=-1)
    worst = max(np.max(abs(dx * NX * 0.5 - 1)), np.max(abs(dz * NY - 1)))
    assert worst < 0.002
    # Tape at the focus, using every edge of this row. The other axis goes from hem to top.
    y = round(c.focus[1] * 0.001 * NY)
    v = round(c.focus[0] * 0.0005 * NX)
    totals = []
    for span in [1000, 100]:
        target = span * 0.001
        lo = c.focus[0] * 0.001 - target * 0.5 if span == 100 else 0.5
        index = np.arange(NX) * 2 / NX
        frac = np.clip((lo + target - index) * NX * 0.5, 0, 1) - np.clip((lo - index) * NX * 0.5, 0, 1)
        actual = (dx[y] * frac).sum() * 1000
        strands = span / c.pitch
        observed = actual / strands
        apparent = observed * (c.mm / c.pitch)
        assert abs(apparent - c.mm) / c.mm < 0.002
        totals.extend([actual, strands, apparent])
    return [c.name, c.mm, c.pitch, 100 * worst, dz[:, v].sum() * 1000, *totals]


def repeated(pic):
    # 20 by 10 pieces of fabric, 100 x 100 mm each. Compare the central 35 samples in both axes.
    h, w = pic.shape[:2]
    pieces = []
    for j in range(10):
        for i in range(20):
            y = (h * (j + np.arange(1, 36) / 36) / 10).astype(int)
            x = (w * (i + np.arange(1, 36) / 36) / 20).astype(int)
            pieces.append(pic[y[:, None], x].ravel())
    exact = len(pieces) - len(set(p.tobytes() for p in pieces))
    a = np.array(pieces, dtype="f")
    a -= a.mean(axis=1, keepdims=True)
    a /= np.maximum(1e-8, np.linalg.norm(a, axis=1, keepdims=True))
    corr = a @ a.T
    np.fill_diagonal(corr, 0)
    # Also search for a global period of 3 cm to 1 m in either direction, using RGB differences.
    a = pic[::3, ::3].astype(float)
    periods = []
    for ax in [0, 1]:
        b = a if ax == 0 else a.transpose(1, 0, 2)
        d = np.diff(b, axis=0)
        d = d - d.mean()
        f = np.fft.rfft(d, axis=0)
        r = np.fft.irfft((abs(f) ** 2).sum((1, 2)), len(d))
        periods.append(np.max(r[21 : len(d) // 2]) / max(1e-8, r[0]))
    return [exact, corr.max(), *periods]


def files():
    rows = []
    rep = []
    surfaces = []
    for k in KEYS:
        c = make(k)
        folder = ROOT / "work/batch" / (k + ".maps")
        d = json.loads((folder / "plan.json").read_text())
        assert d["name"] == k and d["mm"] == c.mm and np.isclose(d["pitch"], c.pitch)
        g = grid(d)
        rows.append(quality(c, g))
        with Image.open(folder / "face.png") as im:
            pic = np.asarray(im)
            test = repeated(pic)
            assert test[0] == 0 and max(test[2:]) < 0.79, (k, test)
            rep.append([k, 200, *test])
        with Image.open(folder / "yarn.png") as im:
            x = np.asarray(im).astype(float)
            assert x.shape == (N * PP, N * PP, 3)
            seq = binding(c.weave)
            assert np.all(seq == np.roll(seq, N, axis=1))
            assert np.min(x[:, :, 2]) < 100 and np.max(x[:, :, 2]) > 200
            for span, px in [(2.0, 960), (1.0, 960), (0.1, 1280 if c.mm < 0.34 else 960)]:
                scale = c.pitch * 0.001 * px / span
                t = np.clip((scale - 1.86) / (4.21 - 1.86), 0, 1)
                gate = t * t * (3 - 2 * t)
                if span >= 1:
                    assert gate == 0
                else:
                    assert gate > 0
                surfaces.append([k, span, px, c.mm, c.pitch, scale, gate])
    table(
        "metric",
        "name diameter_mm pitch_mm worst_edge_error_pct height_mm width1_mm periods1 inferred_diameter1_mm width01_mm periods01 inferred_diameter01_mm",
        rows,
    )
    table(
        "unique",
        "name patches duplicated max_sample_correlation vertical_repeat_peak horizontal_repeat_peak",
        rep,
    )
    table("visibility", "name width_m pixels diameter_mm pitch_mm px_per_pitch upper_gain", surfaces)
    # Known copied halves must not pass.
    test = repeated(np.tile(np.arange(256 * 256 * 3, dtype="i").reshape(256, 256, 3), (1, 2, 1)))
    assert test[0] >= 100
    print(
        "metric and uniqueness",
        len(rows),
        "worst %",
        max(a[3] for a in rows),
        "repeat",
        max(max(a[4:]) for a in rep),
    )


def movie(k="rug"):
    folder = ROOT / "work/final/turn" / k

    def pair(stem):
        def read(name):
            with Image.open(folder / name) as f:
                return np.asarray(f)[..., :3].astype(int)

        a = read(stem + ".png")
        b = read("no-" + stem + ".png")
        delta = abs(a - b)
        return [stem, np.count_nonzero(delta), delta.max(), delta.mean(), a.mean()], a

    rows = []
    last = None
    for i in range(48):
        r, x = pair(f"{i:03}")
        delta = 0 if last is None else abs(x.mean() - last.mean()) / 255
        assert r[1] == 0 and delta < 0.03, (r, delta)
        rows.append([*r, delta])
        last = x
    assert np.ptp([r[4] for r in rows]) > 0.4
    q, _ = pair("close")
    assert q[1] > 10000 and q[3] > 1, q
    rows.append([*q, ""])
    table("motion", "frame different_channels peak_difference mean_difference mean_RGB mean_change", rows)
    sp.run(
        [
            "ffmpeg",
            "-y",
            "-v",
            "error",
            "-framerate",
            "24",
            "-i",
            str(folder / "%03d.png"),
            "-an",
            "-c:v",
            "libx264",
            "-preset",
            "slow",
            "-crf",
            "14",
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            str(ROOT / "results/folds.mp4"),
        ],
        check=True,
    )
    print("48 frames identical to the zero-detail control", q)


if __name__ == "__main__":
    import sys

    if "movie" in sys.argv:
        movie()
    else:
        files()
