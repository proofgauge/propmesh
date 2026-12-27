"""Generate the review films, without an editor or a source photograph."""

from pathlib import Path
import time, subprocess, sys
from motions import SETTINGS, FPS, COUNT, angles, pestle
from shapes import image
from setpieces import frame
from PIL import Image


def silent(i, w=1056):
    name = SETTINGS[i]
    dst = Path("work")
    dst.mkdir(exist_ok=True)
    start = time.perf_counter()
    proc = subprocess.Popen(
        [
            "ffmpeg",
            "-nostdin",
            "-loglevel",
            "error",
            "-y",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "-s",
            f"{w}x{w * 9 // 16}",
            "-r",
            str(FPS),
            "-i",
            "pipe:0",
            "-an",
            "-c:v",
            "libx264",
            "-threads",
            "3",
            "-crf",
            "16",
            "-pix_fmt",
            "yuv420p",
            "-preset",
            "fast",
            "-movflags",
            "+faststart",
            str(dst / (name + "-silent.mp4")),
        ],
        stdin=subprocess.PIPE,
    )
    last = None
    try:
        for k in range(COUNT):
            pose = tuple(pestle(k / FPS)) if i == 1 else angles(k / FPS) if i == 2 else k
            if last != pose:
                im = image(frame(i, k), i, w, 2)
                raw = im.tobytes()
            if (
                k
                in (
                    (1, 24, 40, 63, 105, 152),
                    (17, 44, 73, 103, 116, 149),
                    (10, 48, 66, 94, 109, 156),
                    (21, 36, 66, 71, 112, 126),
                )[i]
            ):
                Image.fromarray(im).save(dst / f"{name}{k:03}.png")
            proc.stdin.write(raw)
            last = pose
            if not k % 24:
                print(name, k, round(time.perf_counter() - start, 1), flush=True)
    finally:
        proc.stdin.close()
        rc = proc.wait()
    if rc:
        raise RuntimeError("video encoder")
    print(name, "seconds", round(time.perf_counter() - start, 2), flush=True)


if __name__ == "__main__":
    for name in sys.argv[1:] or SETTINGS:
        silent(SETTINGS.index(name))
