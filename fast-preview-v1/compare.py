"""Compare independent Blender projections and controlled full masks."""

import json
from pathlib import Path

import numpy as np
from engine import Library, Scene, camera
from PIL import Image, ImageDraw, ImageFont

HERE = Path("out/references")


def pixel_error(a, b):
    if a.sum() < 12 or b.sum() < 12:
        raise ValueError("Empty calibration target")
    if np.array_equal(a, b):
        return 0

    def cover(x, y):
        around = np.pad(x, 1)
        h, w = x.shape
        reach = x | around[1:-1, 0:w] | around[1:-1, 2:] | around[:h, 1:-1] | around[2:, 1:-1]
        return not (y & ~reach).any()

    return 1 if cover(a, b) and cover(b, a) else 2


def masks(rgb):
    color = (rgb.max(axis=2) - rgb.min(axis=2)) > 19
    return [(rgb.argmax(-1) == j) & color for j in range(3)] + [(~color) & (rgb.max(axis=2) < 120)]


def project(c, points):
    eye, f, r, u, param = camera(c, 640)
    p = points[:, :3] - eye
    return np.stack([320 + (p @ r) * param[0] / (p @ f), 180 - (p @ u) * param[0] / (p @ f)], -1)


def pair(name, a, b):
    d = Path("comparison")
    d.mkdir(exist_ok=True)
    plate = Image.new("RGB", (1292, 408), "#191c1e")
    plate.paste(Image.fromarray(a), (0, 40))
    plate.paste(Image.fromarray(b), (652, 40))
    draw = ImageDraw.Draw(plate)
    font = ImageFont.load_default(size=17)
    draw.text((13, 10), f"{name}    /    CPU PREVIEW", fill="#efbf82", font=font)
    draw.text((664, 10), "BLENDER    /    CYCLES CPU", fill="#dae1e7", font=font)
    plate.save(d / (name + ".jpg"), quality=94, subsampling=0)


def compare(name, s, lib, check):
    b = np.asarray(Image.open(HERE / (name + ".png")).convert("RGB"))
    points = np.asarray(json.loads((HERE / (name + ".json")).read_text()))
    uv = project(s["camera"], points)
    err = np.linalg.norm(uv - points[:, 3:], axis=1)
    with Scene(lib, s["items"]) as q:
        im = q.draw(s["camera"], s["light"])
    a = im.rgb
    pair(name, a, b)
    row = dict(
        id=name,
        projections=len(points),
        max_camera_error=float(err.max()),
        median_abs_channel_error=float(np.median(np.abs(a.astype(int) - b.astype(int)))),
    )
    if check:
        pick = [im.object == k for k in range(2, 5)] + [(im.object == 1) & (im.sun < 0.5)]
        seen = masks(b)
        row.update(
            border_px=[pixel_error(i, j) for i, j in zip(pick, seen, strict=True)],
            mask_xor=[int((i != j).sum()) for i, j in zip(pick, seen, strict=True)],
        )

        def brightness(image, regions):
            return [
                round(float(np.median(image[area] @ [0.2126, 0.7152, 0.0722])), 3)
                for area in regions[:3]
            ]

        row.update(preview_luma=brightness(a, pick), blender_luma=brightness(b, seen))
    print(row, flush=True)
    return row


def run(group):
    lib = Library("example" if group == "calibration" else "fixtures")
    rows = [
        compare(name, settings, lib, group == "calibration")
        for name, settings in json.loads(Path(group + ".json").read_text()).items()
    ]
    Path("comparison/" + group + ".json").write_text(json.dumps(rows, indent=1) + "\n")
    for row in rows:
        assert row["max_camera_error"] <= 1 and row["projections"] > 0
        if group == "calibration":
            assert max(row["border_px"]) <= 1, row
            assert np.array_equal(
                np.argsort(row["preview_luma"]), np.argsort(row["blender_luma"])
            ), row


if __name__ == "__main__":
    import sys

    for group in sys.argv[1:] or ["calibration", "setups"]:
        run(group)
