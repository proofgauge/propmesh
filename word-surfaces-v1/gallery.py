"""Pass a folder with named text-free RGB inputs. No background generator."""

import argparse
from pathlib import Path

import cv2
import numpy as np
import strokes
import surfaces
from PIL import Image

SPEC = {
    "glass": ("hope", 0.474, 0.49, 0.184),
    "river": ("still water", 0.55, 0.746, 0.087),
    "dusk": ("rest", 0.39, 0.318, 0.118),
    "night": ("light", 0.60, 0.464, 0.137),
    "wool": ("warm", 0.56, 0.524, 0.14),
    "linen": ("quiet", 0.553, 0.47, 0.119),
    "wall": ("peace", 0.47, 0.538, 0.117),
    "wood": ("home", 0.55, 0.5, 0.132),
}
CLIPS = ("glass", "river", "dusk", "wool")


def cases(folder):
    for name, spec in SPEC.items():
        rgb = np.asarray(
            Image.open(folder / (name + ".png"))
            .convert("RGB")
            .resize((640, 360), Image.Resampling.LANCZOS)
        )
        mask, words, heights = strokes.mask(rgb.shape, *spec, finger=name == "glass")
        avoid = folder / (name + "-exclude.png")
        skip = (
            np.asarray(Image.open(avoid).convert("L"))
            if avoid.exists()
            else np.zeros(rgb.shape[:2], "uint8")
        )
        yield name, rgb, mask, words, heights, skip


def stills(folder, output):
    output.mkdir(exist_ok=True, parents=True)
    for name, im, mask, _words, _heights, skip in cases(folder):
        func = getattr(surfaces, name)
        for sec in (1, 4):
            pic = func(im, mask, sec, exclude=skip)
            Image.fromarray(pic).save(output / f"{name}-{sec}.png")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--clips", action="store_true")
    args = parser.parse_args()
    cv2.setNumThreads(1)
    stills(args.folder, args.output)
    if args.clips:
        from measure import record

        record(args.folder, args.output)
