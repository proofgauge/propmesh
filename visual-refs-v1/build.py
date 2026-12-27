"""Bundle the two local CSVs with the search controls."""

import json

from find import ALIAS, COUNTS, PERIODS, ROOT, load


def build():
    data = dict(eras=PERIODS, groups=list(COUNTS), alias=ALIAS, samples=load(), notes=load(True))
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", r"\u003c")
    return (ROOT / "catalogue.in").read_text(encoding="utf-8").replace("/*CATALOGUE*/", payload)


if __name__ == "__main__":
    (ROOT / "index.html").write_text(build(), encoding="utf-8")
