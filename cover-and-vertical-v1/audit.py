"""Verify in-memory measurements again alongside delivered pixels, after compression."""

import itertools
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
from layout import FONT, caption, lettering, lum
from PIL import Image
from render import guard


def assess(img, text, layout):
    h, w = img.shape[:2]
    m, a = lettering((w, h), text, layout, FONT.replace("Serif", "Sans") if w == 160 else FONT)
    fg = lum(img[m > 250])
    bg = lum(img[(m == 0) & (a > 0.852)])
    if len(fg) < 5 or not len(bg):
        raise ValueError("Missing ink")
    # Compare the darker tenth of the opaque ink with the brighter tenth of its surround.
    cr = (np.quantile(fg, 0.1) + 0.05) / (np.quantile(bg, 0.9) + 0.05)
    assert cr > 4.5, cr
    return round(float(cr), 3)


def inspect(root):
    report = []
    examples = json.loads(Path("examples.json").read_text())
    for index, src in enumerate(examples, 1):
        text = "".join(src["person"]["words"])
        folder = root / str(index)
        rows = json.loads((folder / "cameras.json").read_text())
        small = []
        full = []
        coords = []
        assert len(rows) == 8
        for n, r in enumerate(rows, 1):
            guard(r, False)
            assert r["small_ratio"] > 4.5
            for ext, size, ls in [("png", (160, 90), small), ("jpg", (1600, 900), full)]:
                with Image.open(folder / f"{n}.{ext}") as im:
                    assert im.size == size
                    ls.append(assess(np.asarray(im), caption(src["person"], size[0]), r["layout"]))
            coords.append(np.asarray(r["body"]))
        # Projected body boxes change with the framing. A palette swap cannot pass.
        span = min(float(np.linalg.norm(a - b)) for a, b in itertools.combinations(coords, 2))
        assert span > 0.02, span
        path = root / f"{index}.mp4"
        movie = json.loads((root / f"{index}.json").read_text())
        p = json.loads(
            subprocess.check_output(
                ["ffprobe", "-loglevel", "error", "-show_streams", "-of", "json", str(path)]
            )
        )
        (s,) = p["streams"]
        assert (
            s["codec_type"] == "video"
            and s["width"] == 540
            and s["height"] == 960
            and s["avg_frame_rate"] == "24/1"
            and float(s["duration"]) == 6
        )
        assert len(movie) == 144 and set(r["shot"] for r in movie) == set(range(1, 6))
        vertical = []
        jumps = []
        cuts = []
        centers = []
        bottom = 0
        prev = None
        with subprocess.Popen(
            [
                "ffmpeg",
                "-loglevel",
                "error",
                "-xerror",
                "-threads",
                "2",
                "-i",
                str(path),
                "-pix_fmt",
                "rgb24",
                "-f",
                "rawvideo",
                "-",
            ],
            stdout=subprocess.PIPE,
        ) as stream:
            for j, r in enumerate(movie):
                guard(r)
                assert j == r["frame"]
                im = np.frombuffer(stream.stdout.read(540 * 960 * 3), "u1").reshape(960, 540, 3)
                vertical.append(assess(im, text, "portrait"))
                centers.extend([(r[k][0] + r[k][2]) / 2 for k in ["body", "head"]])
                bottom = max(bottom, r["whole"][3])
                y = float(im.mean())
                if prev is not None:
                    (cuts if r["shot"] != movie[j - 1]["shot"] else jumps).append(
                        abs(prev - y) / 255
                    )
                prev = y
            assert not stream.stdout.read()
        assert stream.returncode == 0 and max(jumps) < 0.05 and len(cuts) == 4
        report.append(
            dict(
                scene=index,
                shots=5,
                frames=len(movie),
                center=[min(centers), max(centers)],
                bottom=bottom,
                minimum_box_change=round(span, 4),
                source_ratio=min(
                    min(r["ratio"] for r in rows + movie), min(r["small_ratio"] for r in rows)
                ),
                full=min(full),
                small=min(small),
                video=min(vertical),
                max_step=round(max(jumps), 5),
                max_cut=round(max(cuts), 5),
            )
        )
        print(report[-1], flush=True)
    Path("checks.json").write_text(json.dumps(report, indent=1) + "\n")


if __name__ == "__main__":
    inspect(Path(sys.argv[1]))
