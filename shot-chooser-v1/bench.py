"""Recreate held-out comparisons, the continuity test and seven controlled mood variants."""

import argparse
import hashlib
import json
import secrets
from pathlib import Path

from choose import choose, write
from composition import MOODS, breaks, safe
from optics import Stage
from PIL import Image

SEQUENCE = [
    "力",
    "力",
    "力",
    "近い",
    "近い",
    "ひとり",
    "しずか",
    "しずか",
    "しずか",
    "こわい",
    "こわい",
    "こわい",
    "遠い",
    "遠い",
    "遠い",
    "希望",
    "希望",
    "希望",
    "近い",
    "力",
]


def verify(row, report):
    picks = report["choices"]
    assert len(picks) == 6
    assert len({tuple(p["camera"]["eye"]) for p in picks}) == 6
    assert {p["camera"]["light"] for p in picks} == {"left", "right", "back"}
    assert report["seconds"] <= 20
    for p in picks:
        c = p["camera"]
        assert safe(row, c)
        assert c["motion"] == "locked"
        assert not breaks(c, row.get("previous", []))
        assert p["score"]["attention"] > 0
        assert 0 < c["head_xy"][0] < 1 and 0 < c["head_xy"][1] < 1
    return picks[0]["camera"]


def lock(assets):
    def sha(f):
        return hashlib.sha256(Path(f).read_bytes()).hexdigest()

    assert sha("manual.json") == Path("manual.sha256").read_text().split()[0]
    for name, digest in json.loads(Path("inputs.json").read_text()).items():
        assert sha(assets / name) == digest, name


def compare(rows, assets, out):
    answers = list("A" * 5 + "B" * 5)
    secrets.SystemRandom().shuffle(answers)
    blind = out / "pairs"
    blind.mkdir(exist_ok=True, parents=True)
    index = []
    for r, key in zip(rows, answers, strict=True):
        work = out / "choices" / r["id"]
        report = choose(r, assets, work)
        verify(r, report)
        with Stage(r, assets) as stage:
            ref, ids, d = stage.render([r["manual"]], 448, 2)[0]
            assert (ids == stage.lead).sum() > 90
        order = [Image.open(work / "1.png"), Image.fromarray(ref)]
        if key == "B":
            order.reverse()
        for letter, pic in zip("AB", order, strict=True):
            pic.save(blind / (r["id"] + letter + ".png"))
        index.append(dict(id=r["id"], mood=r["mood"], chosen=key, seconds=report["seconds"]))
        print(
            "pair",
            r["id"],
            report["seconds"],
            [c["score"]["measured"][0] for c in report["choices"]],
            flush=True,
        )
    write(out / "key.json", index)


def sequence(row, assets, out):
    seq = []
    for j, mood in enumerate(SEQUENCE):
        record = dict(row, mood=mood, previous=[p["camera"] for p in seq[-2:]])
        work = out / "sequence" / f"{j + 1:02}"
        result = choose(record, assets, work)
        chosen = verify(record, result)
        xs = chosen["positions"]
        assert len(xs) == 2 and abs(xs["a"] - xs["b"]) > 0.1
        seq.append(dict(step=j + 1, mood=mood, camera=chosen, seconds=result["seconds"]))
        print("cut", j + 1, result["seconds"], flush=True)
    assert len({c["camera"]["positions"]["a"] > c["camera"]["positions"]["b"] for c in seq}) == 1
    write(out / "sequence.json", seq)


def moods(row, assets, out):
    summary = {}
    for j, mood in enumerate(MOODS):
        record = dict(row, mood=mood)
        result = choose(record, assets, out / "feel" / str(j + 1))
        summary[mood] = dict(camera=verify(record, result), seconds=result["seconds"])
        print("intent", mood, result["seconds"], flush=True)
    assert len({tuple(q["camera"]["eye"]) for q in summary.values()}) == len(MOODS)
    write(out / "moods.json", summary)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--assets", type=Path, default=Path("fixtures"))
    parser.add_argument("--out", type=Path, default=Path("out"))
    parser.add_argument("--only", choices=["compare", "sequence", "moods"])
    args = parser.parse_args()
    lock(args.assets)
    rows = json.loads(Path("manual.json").read_text(encoding="utf8"))
    if args.only in [None, "compare"]:
        compare(rows, args.assets, args.out)
    if args.only in [None, "sequence"]:
        sequence(rows[-1], args.assets, args.out)
    if args.only in [None, "moods"]:
        moods(rows[-1], args.assets, args.out)
