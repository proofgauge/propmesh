"""One linear-RGB input, one output. NPY files require only NumPy."""

import argparse
import json
from pathlib import Path

import numpy as np
from air import load


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("config")
    p.add_argument("image")
    p.add_argument("output", type=Path)
    p.add_argument("--sunmap")
    p.add_argument("--time", type=float, default=0.0)
    p.add_argument("--strength", type=float, default=0.74)
    p.add_argument("--no-dust", action="store_true")
    a = p.parse_args()
    fx, rgb = load(a.config, a.image, a.sunmap)
    ready = fx.prepare(rgb)
    result = ready.frame(a.time, a.strength, fx.cfg.get("actors", ()), dust=not a.no_dust)
    print(json.dumps(ready.stats, sort_keys=True))
    if a.output.suffix.lower() == ".npy":
        with a.output.open("wb") as f:
            np.save(f, result, allow_pickle=False)
    elif a.output.suffix.lower() == ".png":
        from look import tone
        from PIL import Image

        Image.fromarray(tone(result)).save(a.output)
    else:
        p.error("choose a .npy or .png output")


if __name__ == "__main__":
    main()
