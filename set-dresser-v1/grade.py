"""Score one local anonymous ballot. No responses are stored."""

import argparse
import json

from space import ROOT


def score(choices):
    if len(choices) != 20 or not set(choices) <= set("AB"):
        raise ValueError("AかBの20文字が必要")
    answer = json.loads((ROOT / "comparison.json").read_text(encoding="utf-8"))
    return sum(answer[f"{i:02}"]["answer"] == c for i, c in enumerate(choices, 1))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("choices")
    try:
        print(f"提案を選んだ数　{score(ap.parse_args().choices.strip().upper())} / 20")
    except ValueError as e:
        ap.error(str(e))
