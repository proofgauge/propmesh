"""Export every tile at full resolution, verify depths, and measure boundary steps."""

import csv
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from materials import bake, names


def step(u, axis):
    if axis:
        u = np.swapaxes(u, 0, 1)
    # Compare a seam against one-pixel steps, with the same unit and orientation.
    border = np.abs(u[0] - u[-1]).mean()
    typical = np.abs(u[1:] - u[:-1]).mean(axis=tuple(range(1, u.ndim)))
    return round(float(border / max(1.0e-7, typical.mean())), 4)


def run(root):
    root = Path(root)
    root.mkdir(parents=True, exist_ok=True)
    with (root / "tiles.csv").open("w", newline="") as out:
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow(["name", "pixels", "color_x", "color_y", "height_x", "height_y", "seconds"])
        for k in names():
            start = time.perf_counter()
            dest = bake(k, root / k, age=0.6, wet=0, dust=0.3, soot=0.1, seed=4)
            duration = time.perf_counter() - start
            steps = []
            for name in ("color", "height", "normal", "roughness", "metallic"):
                with Image.open(dest / (name + ".png")) as pic:
                    pic.load()
                    if pic.size != (2048, 2048):
                        raise ValueError((k, name, pic.size))
                    pixels = np.asarray(pic)
                    if name in ("color", "height"):
                        if name == "height" and pixels.dtype.itemsize != 2:
                            raise ValueError("Not 16 bit")
                        x = pixels.astype("f")
                        if np.ptp(x) <= 1:
                            raise ValueError("constant map " + k)
                        steps.extend([step(x, 1), step(x, 0)])
            writer.writerow([k, 2048, *steps, round(duration, 3)])
            out.flush()


if __name__ == "__main__":
    run(sys.argv[1])
