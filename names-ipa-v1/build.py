"""Produce name-only prompts and a single, self-contained CSV preview from the two master tables."""

from lookup import read, ROOT
import csv
import io
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

LABELS = {
    "MATCH": "2資料一致",
    "MATCH+": "要確認・2資料一致、ほかに異説",
    "DIFFER": "要確認・2資料以上で主読みに揃わない",
    "ONE": "要確認・英語資料1件、他は推定",
    "EST": "要確認・英語資料不足、推定2件",
}
SOURCES = {
    "C": "CMUdict",
    "M": "Moby",
    "G": "Misaki US",
    "W": "Wiktionary EN",
    "U": "ipa-dict UK",
    "F": "Flite",
    "E": "eSpeak US",
    "P": "Wikipedia EN",
}


def key(r):
    return -int(r["kjv"]) - int(r["bsb"]), -int(r["kjv_extra"]), r["spelling"].casefold()


def prompts(rows):
    return "".join(r["spelling"].rstrip(".") + ".\n" for r in rows).encode()


def popular(rows):
    return sorted((r for r in rows if r["rank"]), key=lambda r: int(r["rank"]))


def preview(rows, comparison):
    names = popular(rows)
    assert len(names) == len(comparison) == 300
    table = io.StringIO()
    extra = ["result_ja", "source_a", "ipa_a", "source_b", "ipa_b", "further", "root"]
    writer = csv.DictWriter(table, list(names[0]) + extra, lineterminator="\n")
    writer.writeheader()
    for n, c in zip(names, comparison):
        for field in ("rank", "spelling", "check", "first"):
            assert n[field] == c[field], (n["spelling"], field, c[field])
        joined = {**n, **c, "result_ja": LABELS[c["check"]]}
        for field in ("source_a", "source_b"):
            code = joined[field]
            joined[field] = SOURCES[code[0]] + code[1:]
        writer.writerow(joined)
    return table.getvalue().encode("utf-8-sig")


def main():
    rows = read("names.csv")
    p = preview(rows, read("checks.csv"))
    (ROOT / "listen.txt").write_bytes(prompts(sorted(rows, key=key)))
    (ROOT / "listen300.txt").write_bytes(prompts(popular(rows)))
    out = ROOT / "preview"
    out.mkdir(exist_ok=True)
    with ZipFile(out / "names.zip", "w") as z:
        z.writestr(ZipInfo("top300.csv"), p, compress_type=ZIP_DEFLATED, compresslevel=9)
    print(len(rows), "prompts, 300 featured pronunciations")


if __name__ == "__main__":
    main()
