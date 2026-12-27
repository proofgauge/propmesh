import sys
from pathlib import Path

import numpy as np
from PIL import Image


def tone(a):
    x = np.maximum(a, 0)
    y = x * (2.51 * x + 0.03) / (x * (2.43 * x + 0.59) + 0.14)
    return np.round(np.clip(y, 0, 1) ** (1 / 2.2) * 255).astype("u1")


if __name__ == "__main__":
    for path in sys.argv[1:]:
        g = np.load(path)
        print(
            path,
            g["rgb"].shape,
            np.percentile(g["rgb"], [5, 50, 95]),
            np.unique(g["ids"], return_counts=True),
            np.percentile(g["z"], [0, 50, 99]),
        )
        Image.fromarray(tone(g["rgb"])).save(Path(path).with_suffix(".jpg"), quality=96)
