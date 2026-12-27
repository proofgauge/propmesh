"""Original small set of pen paths for sampling surfaces. See FONT-LICENSE.md."""

import cv2
import numpy as np

# advance width, then strokes in units of one tenth of x height
PATHS = {
    "a": (12, "8,2 5,0 1,2 0,6 1,9 4,10 7,8 8,4 8,0 8,7 9,10"),
    "c": (11, "8,1 5,0 1,2 0,6 2,9.5 5,10 8,9"),
    "d": (12, "8,2 5,0 1,2 0,6 1,9 4,10 7,8 8,4 8,-5 8,4 8,9 9,10"),
    "e": (11, "0,5 5,5 8,3 6,0 2,1 0,5 1,9 5,10 8,8.5"),
    "f": (8, "7,-5 4,-5 2,-2 2,10", "0,1 6,1"),
    "g": (12, "8,2 5,0 1,2 0,6 1,9 4,10 7,8 8,4 8,0 8,9 7,14 4,16 0,15"),
    "h": (12, "0,-5 0,10 0,5 2,1 5,0 8,2 8,10"),
    "i": (5, "0,0 0,10", "0,-4 0,-3.8"),
    "l": (6, "0,-5 0,7 1,9.5 2,10"),
    "m": (18, "0,0 0,10 0,4 2,1 4,0 7,2 7,10 7,4 9,1 12,0 14,2 14,10"),
    "n": (12, "0,0 0,10 0,4 2,1 5,0 8,2 8,10"),
    "o": (
        12.5,
        "4.5,0 2,.55 .5,2.5 0,5 .45,7.6 1.8,9.4 4.1,10 6.6,9.3 8.1,7.3 8.5,4.8 8,2.1 6.65,.55 4.5,0 3,.12",
    ),
    "p": (12, "0,0 0,15 0,5 2,1 5,0 8,2 8.5,6 6,9.5 3,10 0,9"),
    "q": (12, "8,2 5,0 1,2 0,6 1,9 4,10 7,8 8,4 8,0 8,15"),
    "r": (9, "0,0 0,10 0,5 2,1 5,0 6,.5"),
    "s": (10.5, "6.5,.8 4,0 1,1 0,3 2,4.6 6,6 7,8 5,10 2,10 0,9"),
    "t": (8.5, "2,-3 2,6 2.5,9 4,10 6,9", "0,1 6,1"),
    "u": (12, "0,0 0,7 1,9 4,10 7,8 8,5 8,0 8,9 9,10"),
    "v": (12, "0,0 2,6 4,10 6,6 8,0"),
    "w": (18, "0,0 1,6 3,10 5,6 7,0 8.5,6 10,10 13,6 14,0"),
    "y": (12, "0,0 2,6 4,10", "8,0 4,11 2,15 -1,16"),
    " ": (5,),
}


def curve(path):
    pts = np.array([s.split(",") for s in path.split()], float)
    pts = np.vstack([pts[0], pts, pts[-1]])
    t = np.arange(21)[:, None] / 20
    for a, b, c, d in zip(pts, pts[1:], pts[2:], pts[3:], strict=False):
        # Limit tangents near a turn, so stems end cleanly
        def slope(v, w):
            return np.where(
                v * w > 0,
                np.sign(v) * np.minimum(abs(v + w) * 0.5, 2 * np.minimum(abs(v), abs(w))),
                0,
            )

        yield from (
            b
            + (c - b) * (3 - 2 * t) * t * t
            + slope(b - a, c - b) * t * (1 - t) ** 2
            - slope(c - b, d - c) * t * t * (1 - t)
        )


def mask(shape, phrase, x, y, height, finger=False):
    """Return alpha, word masks, letter bounding heights. All positions normalized."""
    h, w = shape[:2]
    s = h * height * 4 / 10
    left = 4 * w * x - (sum(PATHS[c][0] for c in phrase) - 4) * s / 2
    line = 4 * h * y - 5 * s
    words = []
    heights = []
    rng = np.random.default_rng(121)
    for word in phrase.split(" "):
        group = np.zeros((4 * h, 4 * w), np.uint8)
        for letter in word:
            unit = np.zeros_like(group)
            shift = rng.uniform(-0.42, 0.42) if finger else rng.uniform(-0.10, 0.10)
            for stroke in PATHS[letter][1:]:
                prev = None
                for u, v in curve(stroke):
                    xi = round(left + s * (u + (0.14 if finger else 0.045) * (6 - v)))
                    yi = round(line + s * (v + shift))
                    if prev is not None:
                        dx = xi - prev[0]
                        dy = yi - prev[1]
                        radius = (
                            (0.98 + 0.07 * np.sin(v))
                            if finger
                            else (0.53 + 0.40 * abs(dy + 0.3 * dx) / (np.hypot(dx, dy) + 0.01))
                        )
                        cv2.line(unit, prev, (xi, yi), 255, max(1, round(radius * s * 2)))
                    prev = (xi, yi)
            if any([unit[0].any(), unit[-1].any(), unit[:, 0].any(), unit[:, -1].any()]):
                raise ValueError("clipped input")
            heights.append(
                cv2.boundingRect(cv2.resize(unit, (w, h), interpolation=cv2.INTER_AREA))[3]
            )
            group = cv2.max(group, unit)
            left += PATHS[letter][0] * s
        words.append(
            cv2.resize(group, (2 * w, 2 * h), interpolation=cv2.INTER_AREA).astype("f") / 255
        )
        left += 5 * s
    return np.maximum.reduce(words), words, heights
