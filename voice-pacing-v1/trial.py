"""Make ten short, disjoint, locally playable A/B comparisons with concealed sides."""

import csv
import json
from pathlib import Path

from charts import CASES


def selections():
    result = []
    for key in CASES:
        root = Path("examples") / key
        with (root / "changes.csv").open(encoding="utf8", newline="") as f:
            rows = list(csv.DictReader(f))
        fs = json.loads((root / "summary.json").read_text())["rate_hz"]
        group = [(0, 1), (2, 3), (4, 5), (6, 7)] if key == "shore" else [(0, 2), (3, 4), (5, 7)]
        for i, j in group:
            pair = []
            for k in ["before", "after"]:
                start = int(rows[i][k + "_start"]) / fs
                end = int(rows[j][k + "_end"]) / fs
                pair.append(
                    [
                        str(root / (k + ".wav")).replace(chr(92), "/"),
                        round(max(0, start - 0.066), 4),
                        round(end + 0.067, 4),
                    ]
                )
            result.append(pair)
    return result


if __name__ == "__main__":
    Path("listen.html").write_text(
        (Path("trial.html.in").read_text()).replace("DATA_HERE", json.dumps(selections())),
        encoding="utf8",
    )
