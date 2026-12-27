"""RGB plates and normalized-time render functions. No world placements."""

import json
from pathlib import Path

from film import H, W, animator, build, kinds, lit, movies, res

folder = Path(__file__).resolve().parent / "drawings"


def plate(material="mosaic"):
    return res(lit(build(material, folder, 3), 0.57 if material == "panel" else 0.4), W, H)


def animate(material="book"):
    return animator(material, folder)


def specs():
    names = dict(
        zip(
            kinds,
            ["金地モザイク", "彩飾写本", "金地の板絵", "石の浮彫", "色ガラス", "木版画"],
            strict=True,
        )
    )
    move = dict(zip(movies, ["金の反射", "写本をめくる", "床の色光", "石を置く"], strict=True))
    english = dict(
        zip(
            kinds,
            [
                "gold mosaic",
                "illuminated manuscript",
                "gilded panel",
                "stone relief",
                "stained glass",
                "woodcut",
            ],
            strict=True,
        )
    )
    for labels, kind, fn in [(names, "prop", "plate"), (move, "act", "animate")]:
        for k, ja in labels.items():
            yield {
                "name": f"{k}_{fn}",
                "kind": kind,
                "ja": ja,
                "words": [ja, names[k], english[k], fn] if fn == "animate" else [ja, english[k]],
                "module": "parts.py",
                "call": f"{fn}('{k}')",
                "never": ["現存作の複製", "寸法を伴う空間配置"],
                "from": "cartoon.py, surface.py, film.py / MIT. Text references in 資料.md",
            }


if __name__ == "__main__":
    root = Path("cards")
    root.mkdir(exist_ok=True)
    for spec in specs():
        (root / (spec["name"] + ".part.json")).write_text(
            json.dumps(spec, ensure_ascii=False, indent=2) + "\n", encoding="utf8"
        )
