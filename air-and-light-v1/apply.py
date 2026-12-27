"""Offline RGB + radial depth + optional semantic index filter."""

import argparse
from pathlib import Path
import json
import numpy as np
from PIL import Image
from air import Air
from look import tone


def main():
    p = argparse.ArgumentParser()
    p.add_argument("settings", type=Path)
    p.add_argument("passes", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--sunmap", type=Path)
    p.add_argument("--strength", type=float, default=0.74)
    p.add_argument("--time", type=float, default=3.0)
    args = p.parse_args()
    cfg = json.loads(args.settings.read_text())
    shadow = None
    if args.sunmap:
        with np.load(args.sunmap) as data:
            shadow = (data["frame"], data["depth"])
    with np.load(args.passes) as data:
        fx = Air(cfg, data["z"], data.get("ids"), shadow=shadow)
        output = fx.frame(
            data["rgb"], args.time, args.strength, actors=cfg.get("actors", [])
        )
    if args.output.suffix == ".npy":
        np.save(args.output, output)
    else:
        Image.fromarray(tone(output)).save(args.output)


if __name__ == "__main__":
    main()
