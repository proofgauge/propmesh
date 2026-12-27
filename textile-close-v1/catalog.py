"""All physical distances in this table are millimetres except where a unit is given."""

import math
from pathlib import Path
from dataclasses import dataclass, asdict

ROOT = Path(__file__).resolve().parent
WEAVES = {"plain": 1.11, "twill": 1.068, "tapestry": 1.04, "satin": 1.039}
FIBERS = {
    "linen": (0.644, 0.19, 0.064),
    "wool": (0.813, 0.54, 0.172),
    "goat": (0.741, 0.39, 0.116),
    "silk": (0.318, 0.43, 0.027),
}
DYES = {
    "raw": "cdb18a",
    "indigo": "234864",
    "madder": "99362b",
    "walnut": "78513b",
    "shell": "662544",
    "substitute": "624259",
    "undyed": "dec89b",
}
# name, Japanese label, period, interlacement, fibre, dye, wear, diameter, seed, reference, macro focus (mm)
TABLE = [
    ("flax", "細い亜麻と印糸", "1世紀", "plain", "linen", "undyed", 0.34, 0.32, 43, 575584, (1011, 512)),
    ("mend", "継ぎをあてた布袋", "7世紀", "plain", "linen", "walnut", 0.91, 0.71, 58, 446617, (1014, 587)),
    (
        "tent",
        "山羊毛の天幕の帯",
        "1世紀の想定",
        "plain",
        "goat",
        "walnut",
        0.57,
        1.29,
        49,
        681642,
        (1032, 494),
    ),
    (
        "square",
        "藍色の方形飾り",
        "4〜5世紀",
        "tapestry",
        "linen",
        "undyed",
        0.31,
        0.55,
        7,
        443300,
        (1024, 523),
    ),
    ("vine", "巻きつると実", "4世紀", "tapestry", "wool", "raw", 0.48, 0.81, 11, 443546, (1053, 529)),
    (
        "round",
        "赤い縁の円形飾り",
        "6〜7世紀",
        "tapestry",
        "wool",
        "indigo",
        0.24,
        0.72,
        5,
        445765,
        (1058, 544),
    ),
    ("rug", "すり減った太い毛糸", "中世", "twill", "wool", "walnut", 0.86, 1.53, 6, 448044, (1035, 482)),
    ("ogive", "絹の尖頭模様", "中世", "satin", "silk", "indigo", 0.11, 0.261, 12, 450735, (1014, 533)),
    ("flower", "貝紫と小花の帯", "中世", "satin", "silk", "shell", 0.19, 0.235, 26, 450734, (1004, 515)),
    ("fruit", "あかねのざくろ", "16世紀", "twill", "wool", "madder", 0.26, 0.428, 72, 468431, (1042, 544)),
    (
        "knot",
        "代用紫と金茶の組み紐",
        "中世",
        "twill",
        "silk",
        "substitute",
        0.56,
        0.443,
        83,
        463250,
        (992, 488),
    ),
    (
        "lace",
        "網地の生成りの刺しゅう",
        "16世紀",
        "plain",
        "linen",
        "undyed",
        0.17,
        0.529,
        66,
        215014,
        (992, 488),
    ),
]
KEYS = [t[0] for t in TABLE]


@dataclass
class Cloth:
    name: str
    ja: str
    era: str
    weave: str
    fiber: str
    dye: str
    age: float
    mm: float
    seed: int
    museum: int
    focus: tuple

    @property
    def pitch(self):
        return self.mm * WEAVES[self.weave] * (1.92 if self.name == "lace" else 1.0)

    def data(self):
        if not (0.12 <= self.mm <= 4 and 0 <= self.age <= 1 and self.seed >= 0):
            raise ValueError("diameter .12 to 4 mm, age 0 to 1, nonnegative seed")
        return dict(**asdict(self), pitch=self.pitch, fiber_model=FIBERS[self.fiber])


def make(name="fruit", **override):
    d = Cloth(*TABLE[KEYS.index(name)])
    for k, v in override.items():
        if k not in {"weave", "fiber", "dye", "mm", "age", "seed"}:
            raise KeyError(k)
        if v is not None:
            setattr(d, k, v)
    d.data()
    return d
