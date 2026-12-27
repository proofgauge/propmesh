"""Five second pairs at 12 Hz. No temporal filter or auto exposure."""

import subprocess, csv, sys
from study import *

OUT = ROOT / "out"
STEPS = [0, 12, 24, 36, 48, 59]


def csvfile(path, rows):
    with path.open("w") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def encode(name, quality=14):
    file = WORK / (name + ".rgb")
    assert file.stat().st_size == N * H * W * 2 * 3
    path = OUT / (name + ".mp4")
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-y",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "-video_size",
            f"{W * 2}x{H}",
            "-framerate",
            str(FPS),
            "-i",
            str(file),
            "-an",
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-preset",
            "medium",
            "-crf",
            str(quality),
            "-threads",
            "3",
            "-g",
            "60",
            "-movflags",
            "+faststart",
            str(path),
        ],
        check=True,
    )
    print(name, path.stat().st_size, "bytes", flush=True)


def produce(name):
    scene = View(name)
    print(name, "setup and cloud seconds", scene.startup, scene.cloud_time, flush=True)
    tag = scene.tags
    x, y, z = scene.xyz.transpose(2, 0, 1)
    tests = {}
    if name == "dawn":
        # Adjacent, independently visible pieces of the same tree and its foot.
        tests = {
            "treetop": (tag == 4) & (z > 3.89),
            "trunk": (tag == 5) & (z < 1.37) & (z > 0.54),
            "roots": (tag == 3) & (abs(y - 4.75) < 0.4) & (abs(x + 2.12) < 1.4),
            "far": (tag == 3) & (abs(y - 10.96) < 0.137),
            "near": (tag == 3) & (abs(y + 0.32) < 0.128),
        }
    elif name == "moon":
        source = params(name, 0)[:3]
        moon = scene.locate(scene.camera[0] + DIST * source)
        j, i = np.indices(tag.shape)
        q = np.hypot(i - moon[0], j - moon[1])
        tests = {
            "rim": (tag == 0) & (q > 11) & (q < 34),
            "disk": (tag == 0) & (q < 5),
            "town": tag == 8,
            "sea": tag == 7,
            "range_1": (tag > 0) & (scene.metrics[:, :, 0] < 83),
            "range_2": (tag > 0)
            & (scene.metrics[:, :, 0] > 140)
            & (scene.metrics[:, :, 0] < 159),
            "range_3": (tag > 0)
            & (scene.metrics[:, :, 0] > 201)
            & (scene.metrics[:, :, 0] < 242),
        }
    elif name == "dusk":
        tests = {
            "sky": tag == 0,
            "pavement": (tag == 1) & (z < 0.02) & (abs(x) < 1.61) & (y < 4.3),
            "city": tag == 8,
            "shade": (tag == 1) & (x > 3.5),
            "pillars": (tag == 1) & (z > 1.14) & (z < 2.7),
        }
    print(name, {k: int(t.sum()) for k, t in tests.items()}, flush=True)
    assert min(t.sum() for t in tests.values()) > 12
    np.savez(
        WORK / (name + "-field.npz"),
        xyz=scene.xyz,
        tag=tag,
        metrics=scene.metrics,
        **tests,
    )
    stat = []
    prev = None
    with (WORK / (name + ".rgb")).open("wb") as f:
        for i in range(N):
            before = scene.render(i, True)
            after = scene.render(i)
            assert np.isfinite(scene.rgb).all()
            rgb = np.concatenate([before, after], axis=1)
            f.write(rgb.tobytes())
            if i in STEPS:
                Image.fromarray(rgb).save(
                    OUT / f"{name}-{i:02}.jpg", quality=93, subsampling=0
                )
            row = dict(frame=i, time=i / FPS, backtracks=0, half=0, low=0, high=0)
            a = scene.mask
            if prev is not None and name != "dusk":
                row["backtracks"] = int((a < prev - 1.0e-6).sum())
            prev = a.copy()
            if name == "dawn":
                # Fit the transfer to actual visible samples in metres.
                coord = scene.metrics[:, :, 0]
                for k, t in [("half", 0.5), ("low", 0.1), ("high", 0.9)]:
                    valid = (np.abs(a - t) < 0.015) & (tag > 0)
                    row[k] = float(np.median(coord[valid])) if valid.any() else None
            if name == "moon":
                gap = sat((params(name, i)[20] - scene.sky[:, :, 9] + 53) / 116)
                row["opening_pixels"] = int(((tag == 0) & (gap >= 0.5)).sum())
                row["ground_pixels"] = int(((tag > 0) & (a >= 0.5)).sum())
                row["rim_factor"] = float(
                    sat(
                        (params(name, i)[20] - scene.sky[tests["rim"], 9] + 163) / 111
                    ).mean()
                )
                row["disk_factor"] = float(gap[tests["disk"]].mean())
            if name == "dusk":
                d = params(name, i)[:3]
                row.update(
                    altitude=np.rad2deg(np.arcsin(d[2])),
                    azimuth=FORWARD + np.rad2deg(np.arctan2(d[0], d[1])),
                    shade_ratio=params(name, i)[8] / params(name, i)[6],
                )
            for k, m in tests.items():
                row[k + "_exposed"] = float(a[m].mean())
                row[k + "_Y"] = float(after[m].mean(0) @ Y)
            stat.append(row)
    csvfile(NUM / (name + "-light.csv"), stat)
    encode(name)


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    for n in sys.argv[1:] or TRACKS:
        produce(n)
