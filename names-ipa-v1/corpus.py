"""Optional independent surface audit. Compare against the two public eBible VPL text archives."""

from collections import Counter
import re
import sys
import zipfile
from lookup import read, ROOT

verse_limits = {
    "So": "2KI 17:4",
    "No": "JER 46:25;EZE 30:14;EZE 30:15;EZE 30:16;NAH 3:8",
    "On": "GEN 41:45;GEN 41:50;GEN 46:20;NUM 16:1;EZE 30:17",
    "Put": "GEN 10:6;1CH 1:8;JER 46:9;EZE 27:10;EZE 30:5;EZE 38:5;NAH 3:9",
    "Mark": "ACT 12:12;ACT 12:25;ACT 15:37;ACT 15:39;COL 4:10;2TI 4:11;PHM 1:24;1PE 5:13",
    "Bear": "JOB 9:9;JOB 38:32",
}


def verses(path):
    with zipfile.ZipFile(path) as z:
        (name,) = [s for s in z.namelist() if s.endswith("_vpl.txt")]
        for line in z.read(name).decode("utf-8-sig").splitlines():
            parts = line.split(" ", 2)
            if len(parts) == 3:
                yield parts


def examine(kjv, bsb):
    books = {b for b, _, _ in verses(bsb)}
    assert len(books) == 66
    entries = read("names.csv")
    bases = {r["spelling"].casefold(): r for r in entries if r["first"] and r["kind"] != "phrase"}
    phrases = {r["spelling"]: r for r in entries if r["kind"] == "phrase"}
    rx = re.compile(
        r"(?<![\w-])(?:"
        + "|".join(re.escape(w) for w in sorted(phrases, key=len, reverse=True))
        + r")(?![\w-])"
    )
    token = re.compile(r"[^\W\d_]+(?:[-‐‑][^\W\d_]+)*")
    stats = [Counter() for i in range(3)]
    loc = [0, 0, 0]
    unseen = Counter()
    for i, path in enumerate([kjv, bsb]):
        for book, verse, text in verses(path):
            j = i if book in books else 2
            loc[j] += 1
            for w in token.findall(text):
                if not w[:1].isupper():
                    continue
                k = w.replace("‐", "-").replace("‑", "-").casefold()
                if k not in bases:
                    unseen[w] += 1
                    continue
                ref = verse_limits.get(w)
                if ref and book + " " + verse not in ref.split(";"):
                    continue
                stats[j][k] += 1
            stats[j].update(rx.findall(text))
    excluded = set((ROOT / "excluded.txt").read_text().split())
    print("Verses K/B/X", loc, "headwords", len(bases), "phrases", len(phrases))
    print("Additional capital forms", len(unseen), "unreviewed", sorted(set(unseen) - excluded))
    mismatches = []
    for word, r in [*bases.items(), *phrases.items()]:
        counts = [int(r[k]) for k in ["kjv", "bsb", "kjv_extra"]]
        found = [s[word] for s in stats]
        if counts != found:
            mismatches.append((word, counts, found))
    assert not mismatches, mismatches[:10]
    assert not set(unseen) - excluded
    print("All headword counts match.")


if __name__ == "__main__":
    examine(*sys.argv[1:])
