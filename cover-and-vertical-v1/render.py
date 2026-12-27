import json
import subprocess
from pathlib import Path

import numpy as np
from camera import example
from layout import cover, label, limits, reel, validate
from PIL import Image


def entry(frame, cut, g, cam, offset, size, rgb, ids, contrast):
    box = limits(g, cam, size)
    return dict(
        frame=frame,
        shot=cut + 1,
        offset=offset.tolist(),
        camera=cam.tolist(),
        ratio=round(float(contrast), 4),
        mean=round(float(rgb.mean()), 3),
        area=[int(np.count_nonzero(ids == k)) for k in (1, 2, 3, 4)],
        **{k: q.round(6).tolist() for k, q in box.items()},
    )


def guard(row, portrait=True):
    if row["ratio"] <= 4.5 or min(row["area"]) < 9:
        raise ValueError(row)
    for part in ("head", "hands"):
        x, y, r, b = row[part]
        if min(x, y, 1 - r, 1 - b) < 0.012:
            raise ValueError(row)
    if portrait:
        for key in ("body", "head"):
            key_left, _, r, _ = row[key]
            if not 1 / 3 < (key_left + r) / 2 < 2 / 3:
                raise ValueError(row)
        x, y, r, b = row["whole"]
        if b >= 0.75 or min(x, 1 - r) < 0.02 or y < 0.17:
            raise ValueError(row)


def movie(scene, path, size=(540, 960), fps=24):
    if size[0] * 16 != size[1] * 9:
        raise ValueError("9:16")
    meta = []
    path = Path(path)
    path.parent.mkdir(exist_ok=True, parents=True)
    with subprocess.Popen(
        [
            "ffmpeg",
            "-loglevel",
            "error",
            "-y",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "-s",
            f"{size[0]}x{size[1]}",
            "-r",
            str(fps),
            "-i",
            "-",
            "-an",
            "-vcodec",
            "libx264",
            "-preset",
            "veryfast",
            "-crf",
            "19",
            "-threads",
            "2",
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            str(path),
        ],
        stdin=subprocess.PIPE,
    ) as enc:
        for j, g, cam, offset, i in reel(scene, size, fps):
            rgb, ids = scene.image(g, cam, j / fps, size)
            im, contrast = label(scene, rgb, ids, "portrait")
            row = entry(j, i, g, cam, offset, size, rgb, ids, contrast)
            guard(row)
            meta.append(row)
            if j % 12 == 0:
                print(path, j, flush=True)
            enc.stdin.write(im.tobytes())
        enc.stdin.close()
    if enc.returncode:
        raise RuntimeError(enc.returncode)
    path.with_suffix(".json").write_text(json.dumps(meta))
    return meta


def posters(scene, path, size=(1600, 900)):
    validate(scene.person)
    path = Path(path)
    path.mkdir(exist_ok=True, parents=True)
    meta = []
    tiles = []
    for i in range(8):
        g, cam, s = cover(scene, i, size)
        rgb, ids = scene.image(g, cam, s.time, size)
        im, c = label(scene, rgb, ids, s.title)
        row = entry(s.time, i, g, cam, np.zeros(3), size, rgb, ids, c)
        row["layout"] = s.title
        guard(row, False)
        meta.append(row)
        im.save(path / f"{i + 1}.jpg", quality=94, subsampling=0)
        thumb, ratio = label(
            scene,
            np.asarray(Image.fromarray(rgb).resize((160, 90), Image.Resampling.LANCZOS)),
            np.asarray(Image.fromarray(ids).resize((160, 90), Image.Resampling.NEAREST)),
            s.title,
        )
        row["small_ratio"] = round(float(ratio), 4)
        thumb.save(path / f"{i + 1}.png")
        tiles.append(thumb)
        print(path, i + 1, c, flush=True)
    board = Image.new("RGB", (696, 222), "#101923")
    for k, img in enumerate(tiles):
        board.paste(img, (16 + 168 * (k % 4), 16 + 100 * (k // 4)))
    board.save(path / "small.png")
    (path / "cameras.json").write_text(json.dumps(meta, indent=1) + "\n")
    return meta


def build(path):
    path = Path(path)
    for k in range(3):
        scene = example(k)
        movie(scene, path / f"{k + 1}.mp4")
        posters(scene, path / f"{k + 1}")


if __name__ == "__main__":
    import sys

    build(sys.argv[1] if len(sys.argv) > 1 else "release")
