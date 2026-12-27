"""Render one previously selected plan. Never run during position search."""

import argparse
import json
from pathlib import Path

from model import stage
from plan import draw


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("spec", type=Path)
    ap.add_argument("result", type=Path)
    ap.add_argument("directory", type=Path)
    ap.add_argument("--rank", type=int, choices=[1, 2, 3], default=1)
    ap.add_argument("--width", type=int, choices=[640, 960, 1280, 1920], default=1280)
    args = ap.parse_args()
    spec = json.loads(args.spec.read_text(encoding="utf-8-sig"))
    answer = json.loads(args.result.read_text(encoding="utf-8"))
    if not answer.get("ok") or spec["room"] != answer["room"]:
        ap.error("同じ部屋の成功した配置を指定してください")
    choice = answer["plans"][args.rank - 1]
    if [p["id"] for p in choice["actors"]] != [p["id"] for p in spec["row"]["actors"]]:
        ap.error("人物の指定が異なります")
    output = args.directory
    output.mkdir(exist_ok=True, parents=True)
    draw(args.rank, spec, choice).save(output / "plan.png")
    frame, _ = stage(spec, choice).render(choice["camera"], args.width, 18, 2)
    frame.save(output / "camera.png")


if __name__ == "__main__":
    main()
