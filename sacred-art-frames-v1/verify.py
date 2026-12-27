"""Read exported files back. Fails on large luminance/red steps or rapid reversals."""

import csv
import json
import subprocess
import sys
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

import cv2
import numpy as np
from cartoon import draw, kinds
from film import H, W, count, fps, movies
from surface import res, tiles

cv2.setNumThreads(2)


def swings(values, threshold):
    # Hysteresis: count each reversal that clears the threshold from the last peak.
    prev = values[0].copy()
    direction = np.zeros_like(prev)
    events = []
    for val in values[1:]:
        diff = val - prev
        flip = direction * diff <= -threshold
        first = (direction == 0) & (abs(diff) >= threshold)
        events.append(flip)
        direction = np.where(flip | first, np.sign(diff), direction)
        prev = np.where(diff * direction > 0, val, prev)
    totals = np.cumsum(np.concatenate([np.zeros_like(events[:1]), events]), axis=0)
    return int((totals[fps:] - totals[:-fps]).max()), int(totals.max())


def local(area):
    # All possible 384 x 288 windows via an integral area table
    i = cv2.integral(area.astype("u1"))
    n = i[288:, 384:] + i[:-288, :-384] - i[288:, :-384] - i[:-288, 384:]
    return n.max() / (384 * 288)


def measure(p):
    streams = json.loads(
        subprocess.check_output(
            ["ffprobe", "-loglevel", "error", "-show_streams", "-of", "json", str(p)]
        )
    )["streams"]
    assert len(streams) == 1 and streams[0]["codec_type"] == "video"
    stream = streams[0]
    assert float(stream["duration"]) == 5 and stream["r_frame_rate"] == f"{fps}/1"
    assert (stream["width"], stream["height"]) == (W, H)
    levels = np.arange(256, dtype="f") / 255
    lut = np.where(levels < 0.04045, levels / 12.92, ((levels + 0.055) / 1.055) ** 2.4)
    all_lum = []
    all_red = []
    y = q = old = None
    max_step = max_red = 0
    cap = cv2.VideoCapture(str(p))
    while True:
        ok, bgr = cap.read()
        if not ok:
            break
        b, g, r = cv2.split(cv2.LUT(bgr, lut))
        lum = r * 0.2126 + g * 0.7152 + b * 0.0722
        sat = (r >= 0.8 * (r + g + b)) & (r > 0)
        red = cv2.max(r - g - b, 0.0)
        if all_lum:
            area = (cv2.absdiff(lum, y) >= 0.1) & (cv2.min(y, lum) < 0.8)
            max_step = max(max_step, local(area))
            max_red = max(max_red, local((old | sat) & (cv2.absdiff(red, q) > 20 / 320)))
        all_lum.append(res(lum, 16, 9))
        all_red.append(res(red, 16, 9))
        y, q, old = lum, red, sat
    cap.release()
    assert len(all_lum) == count
    gross = np.mean(all_lum, axis=(1, 2))
    lum_per, lum_total = swings(gross, 0.10)
    red_per, red_total = swings(np.mean(all_red, axis=(1, 2)), 20 / 320)
    patches, _ = swings(np.array(all_lum), 0.10)
    row = [
        p.stem,
        count,
        round(float(np.max(abs(np.diff(gross)))), 6),
        round(float(max_step), 6),
        round(float(max_red), 6),
        lum_total,
        red_total,
        patches,
    ]
    print(row, flush=True)
    assert max_step < 0.25 and max_red < 0.25 and not lum_total and not red_total
    assert lum_per < 3 and red_per < 3 and patches < 3
    return row


def package(folder):
    items = []
    for k in kinds:
        for mode in ("whole", "detail"):
            pic = folder / f"{k}-{mode}.jpg"
            assert cv2.imread(str(pic)).shape == (H, W, 3)
            items.append(pic)
        if k in movies:
            items.append(folder / f"{k}.mp4")
    items += list(folder.glob("*.csv"))
    items += list(Path().glob("*.md")) + [Path("LICENSE"), Path("checks.csv")]
    target = Path("preview/sacred-art-frames-v1.zip")
    target.parent.mkdir(exist_ok=True)
    with ZipFile(target, "w", compression=ZIP_DEFLATED) as f:
        for p in items:
            f.write(p, p.name)
    assert target.stat().st_size <= 25000000, target.stat().st_size
    with ZipFile(target) as f:
        assert f.testzip() is None and all(f.read(p.name) == p.read_bytes() for p in items)
    print(target.stat().st_size)


def check_art():
    for k in (*kinds, "verso"):
        pic = draw(f"drawings/{k}.svg", 1)
        assert pic.std() > 4
        if k == "mosaic":
            a, rec = tiles(pic, 1, np.random.default_rng(30))
            assert len(rec) > 40000 and rec[:, 3].std() > 0.05 and np.unique(a).size > 39000
            print(len(rec) - 1, "pieces")
    vals = np.array([0, 1] * 60, dtype="f")
    assert swings(vals, 0.1)[0] > 3
    assert swings(np.linspace(0, 1, 120), 0.1)[0] == 0
    assert local(np.ones((H, W), bool)) == 1


if __name__ == "__main__":
    folder = Path(sys.argv[1] if len(sys.argv) > 1 else "out")
    check_art()
    selected = sys.argv[2:] or movies
    rows = [measure(folder / (k + ".mp4")) for k in selected]
    if len(sys.argv) <= 2:
        with open("checks.csv", "w", newline="") as fh:
            w = csv.writer(fh, lineterminator="\n")
            w.writerow(
                [
                    "kind",
                    "frames",
                    "full_Y_step",
                    "window_step_area",
                    "window_red_step_area",
                    "full_Y_reversals",
                    "full_red_reversals",
                    "local_Y_rev_per_s",
                ]
            )
            w.writerows(rows)
        package(folder)
