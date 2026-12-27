"""Fixed-camera 8 s studies. Linear compositing time excludes display and I/O."""

import csv
import subprocess as sp
import sys
import time
from pathlib import Path

import numpy as np
from air import envelope, load
from look import tone
from PIL import Image

NAMES = ("desk", "dome", "morning", "supper", "letter", "predawn", "barn", "steps")
MOTION = ("supper", "steps")
W, H, FPS, COUNT = 960, 540, 24, 192
CLOCK = time.perf_counter
ROOT = Path(__file__).resolve().parent
WORK = ROOT / "work"
PLATES = WORK / "plates"
DEST = WORK / "views"


def write(name, header, lines):
    dst = WORK / (name + ".csv")
    dst.parent.mkdir(parents=True, exist_ok=True)
    with dst.open("w", newline="", encoding="utf8") as out:
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow(header.split())
        for line in lines:
            writer.writerow(
                [round(float(x), 9) if isinstance(x, (float, np.floating)) else x for x in line]
            )


def prepare(k):
    sun = PLATES / (k + "-sun.npz")
    return load(PLATES / (k + ".json"), PLATES / (k + ".npz"), sun if sun.exists() else None)


def movie(k):
    start = CLOCK()
    fx, rgb = prepare(k)
    assert rgb.shape == (H, W, 3)
    keep = fx.static_particles()
    plate = keep.prepare(rgb)
    assert plate.apply and not fx.cfg.get("actors")
    init = CLOCK() - start
    start = CLOCK()
    colors = envelope(keep, 0, FPS, COUNT)
    setup = CLOCK() - start
    # Confirm culling never changes the image for these two trajectories.
    for t in np.linspace(0.0, (COUNT - 1) / FPS, 9):
        np.testing.assert_allclose(fx.particles(t), keep.particles(t), rtol=1e-5)
    raw = WORK / (k + ".rgb")
    elapsed = []
    with raw.open("wb") as out:
        for i in range(COUNT):
            t = CLOCK()
            image = plate.frame(i / FPS, tint=colors[i])
            elapsed.append(CLOCK() - t)
            assert np.isfinite(image).all()
            assert np.array_equal(image[~plate.active], rgb[~plate.active])
            out.write(tone(image).tobytes())
    one, bake = map(float, (PLATES / (k + ".time")).read_text().split())
    cost = init + setup + sum(elapsed) + bake
    row = [
        k,
        one,
        bake,
        init,
        setup,
        sum(elapsed),
        max(elapsed),
        len(fx.spawn),
        len(keep.spawn),
        1 + cost / one,
        1 + cost / (one * COUNT),
    ]
    print("TIMING", row, flush=True)
    write(
        k + "-time",
        "case render_s shadow_s setup_s envelope_s composite_s worst_step_s all_grains candidates fixed_ratio rerender_estimate",
        [row],
    )
    sp.run(
        [
            "ffmpeg",
            "-loglevel",
            "error",
            "-nostdin",
            "-y",
            "-f",
            "rawvideo",
            "-s",
            f"{W}x{H}",
            "-pix_fmt",
            "rgb24",
            "-r",
            str(FPS),
            "-i",
            str(raw),
            "-an",
            "-codec:v",
            "libx264",
            "-crf",
            "14",
            "-threads",
            "4",
            "-preset",
            "medium",
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            "-map_metadata",
            "-1",
            str(DEST / (k + ".mp4")),
        ],
        check=True,
    )


def compare():
    records = []
    for k in NAMES:
        start = CLOCK()
        fx, rgb = prepare(k)
        plate = fx.prepare(rgb)
        out = plate.frame(2.415)
        elapsed = CLOCK() - start
        assert np.isfinite(out).all()
        assert plate.apply == (k in NAMES[3:])
        assert not np.any(plate.beam & ~fx.indoor)
        assert np.array_equal(out[~plate.active], rgb[~plate.active])
        before = tone(rgb)
        after = tone(out)
        diff = after.astype(int) - before
        peak = int(abs(diff[~plate.active]).max(initial=0))
        assert peak <= 1
        if not plate.apply:
            assert np.array_equal(before, after)
        else:
            assert diff[plate.active].std() > 0.25
        for suffix, arr in [("before", before), ("after", after)]:
            Image.fromarray(arr).save(DEST / (k + "-" + suffix + ".png"), compress_level=6)
        time_s, shadow_s = map(float, (PLATES / (k + ".time")).read_text().split())
        d = plate.stats
        records.append(
            [
                k,
                d["apply"],
                d["median"],
                d["support"],
                d["darker"],
                d["fraction"],
                d["shaft"],
                d["lamp"],
                plate.active.mean(),
                peak,
                float(diff.mean()),
                int(diff.max()),
                time_s,
                shadow_s,
                elapsed,
            ]
        )
        print(k, d, peak, int(diff.max()), flush=True)
    write(
        "comparison",
        "case apply median support darker fraction shaft lamp mask_share outside_max_255 mean_delta_255 max_delta_255 render_s shadow_s apply_s",
        records,
    )


if __name__ == "__main__":
    DEST.mkdir(parents=True, exist_ok=True)
    for name in sys.argv[1:] or ["stills", *MOTION]:
        if name == "stills":
            compare()
        elif name in MOTION:
            movie(name)
        else:
            raise ValueError("unknown sample")
