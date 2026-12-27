"""Score a single anonymous forced-choice sheet locally. No identities or network IO."""

import argparse, csv
from pathlib import Path
from examples import ORDER
from objects import OBJECTS


def score(path):
    with path.open(encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    if len(rows) != 10:
        raise ValueError("expected 10 choices")
    answers = {row["file"]: row["choice"].strip().lower() for row in rows}
    if not all(a in OBJECTS for a in answers.values()):
        raise ValueError("use one of the 10 ids")
    return sum(answers[f"{i+1:02}.mp3"] == correct for i, correct in enumerate(ORDER))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("sheet", type=Path)
    result = score(p.parse_args().sheet)
    print(result, "/ 10", "above 7" if result > 7 else "7 or below")
