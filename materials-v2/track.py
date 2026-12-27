"""Encode exact orthographic tracks and verify every decoded frame."""

import csv, sys
import subprocess as sp
from pathlib import Path
import numpy as np
from PIL import Image

W, H = 960, 540


def track(root, number):
    prefix = root / ("track-" + str(number))
    raw = np.asarray(Image.open(prefix.with_suffix(".png")).convert("RGB"))
    with open(prefix.with_suffix(".csv")) as f:
        rows = list(csv.DictReader(f))
    starts = [int(r["column"]) for r in rows]
    assert len(starts) == 120 and max(float(r["error_px"]) for r in rows) < 0.001
    assert all(abs(j - i) == 4 for i, j in zip(starts, starts[1:]))
    out = prefix.with_suffix(".mp4")
    cmd = [
        "ffmpeg",
        "-loglevel",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-pixel_format",
        "rgb24",
        "-video_size",
        f"{W}x{H}",
        "-framerate",
        "24",
        "-i",
        "-",
        "-map_metadata",
        "-1",
        "-an",
        "-c:v",
        "libx264rgb",
        "-threads",
        "3",
        "-crf",
        "0",
        "-preset",
        "medium",
        "-g",
        "120",
        "-movflags",
        "+faststart",
        str(out),
    ]
    with sp.Popen(cmd, stdin=sp.PIPE) as encoder:
        for x in starts:
            encoder.stdin.write(raw[:, x : x + W].tobytes())
        encoder.stdin.close()
        assert encoder.wait() == 0
    cmd = [
        "ffmpeg",
        "-loglevel",
        "error",
        "-threads",
        "2",
        "-i",
        str(out),
        "-an",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-",
    ]
    mismatches = 0
    with sp.Popen(cmd, stdout=sp.PIPE) as decoder:
        for i, x in enumerate(starts):
            frame = np.frombuffer(decoder.stdout.read(W * H * 3), dtype="u1").reshape(
                H, W, 3
            )
            assert np.array_equal(frame, raw[:, x : x + W])
            if i:
                delta = x - starts[i - 1]
                before, after = (last, frame) if delta > 0 else (frame, last)
                mismatches += int(
                    np.count_nonzero(before[:, abs(delta) :] != after[:, : -abs(delta)])
                )
            last = frame
        assert not decoder.stdout.read(1) and decoder.wait() == 0
    print(out.name, out.stat().st_size, mismatches, flush=True)
    assert mismatches == 0
    return [
        number,
        len(rows),
        len(rows) - 1,
        (W - 4) * H * (len(rows) - 1),
        mismatches,
        max(float(r["error_px"]) for r in rows),
    ]


if __name__ == "__main__":
    root = Path(sys.argv[1])
    result = [track(root, int(n)) for n in sys.argv[2:] or ["0", "1"]]
    with open(root / "tracks.csv", "w") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(
            [
                "track",
                "frames",
                "transitions",
                "shared_pixels",
                "changed_channels",
                "max_projection_error_px",
            ]
        )
        w.writerows(result)
