"""Run offline with plain Python. Validate exported data, name-finding, stress and review decisions."""

from collections import Counter
import csv, io, json, re, sys, subprocess
from zipfile import ZipFile
from build import read, ROOT, preview, popular, prompts, key
from lookup import Lexicon
from phon import describe, to_ipa, symbols


def check():
    if not __debug__:
        raise RuntimeError("Assertions are required. Run without -O.")
    records = read("names.csv")
    refs = read("checks.csv")
    lex = Lexicon(records)
    hist = {"historical", "site", "book", "council"}
    assert sum(r["kind"] in hist for r in records) >= 1500
    assert sum(bool(r["first"]) for r in records) >= 5012
    us = set("AIOWYbdfhijklmnpstuvwzæðŋɑɔəɛɜɡɪɹɾʃʊʌʒʤʧˈˌθᵊᵻʔ ")
    assert symbols == us
    for r in records + refs:
        assert None not in r and all(
            s == s.strip() and "\n" not in s and not s.startswith(("=", "+", "-", "@")) for s in r.values()
        ), r
    for r in records:
        name = r["spelling"]
        assert lex.lookup(name) == [r], r
        assert all(
            r[k]
            for k in (
                "spelling",
                "english",
                "ipa",
                "misaki",
                "stress",
                "index_source",
                "reading_source",
                "kind",
                "check",
            )
        ), r
        assert set(r["misaki"]) <= us
        assert describe(r["misaki"]) == (r["english"], r["ipa"], r["stress"]), name
        assert (
            len(set(map(bool, [r["second_ipa"], r["second_misaki"], r["context"], r["second_source"]])))
            == 1
        ), name
        if r["second_misaki"]:
            assert to_ipa(r["second_misaki"]) == r["second_ipa"] != r["ipa"] and "ˈ" in r["second_ipa"], (
                name
            )
        if r["first"]:
            codes = "".join(q for q, k in zip("KBX", ("kjv", "bsb", "kjv_extra")) if int(r[k]))
            assert codes == r["index_source"] and codes, name
        for a in r["aliases"].split("|"):
            if a:
                assert lex.lookup(a), a
    ranked = sorted(
        (r for r in records if r["first"] and r["kind"] not in ("related", "phrase")),
        key=lambda r: (-int(r["kjv"]) - int(r["bsb"]), r["spelling"].casefold()),
    )
    assert popular(records) == ranked[:300] and len(refs) == 300
    for i, (r, c) in enumerate(zip(ranked, refs), 1):
        assert all(r[k] == c[k] for k in ("spelling", "rank", "first", "check")) and int(c["rank"]) == i
        assert re.fullmatch("[GH][0-9]{4}", c["root"]), c
        assert c["source_a"][0] != c["source_b"][0] and all(c[k] for k in ("ipa_a", "ipa_b")), c
        assert not {"W", "G"} <= {c["source_a"][0], c["source_b"][0]}, c
        est = sum("?" in c["source_" + v] for v in "ab")
        same = all(c["ipa_" + v].replace("ˌ", "") == r["ipa"].replace("ˌ", "") for v in "ab")
        status = c["check"]
        assert est == {"ONE": 1, "EST": 2}.get(status, 0), c
        if not est:
            assert same == status.startswith("MATCH"), c
        if status == "MATCH+":
            assert c["further"], c
    cases = (ROOT / "cases.txt").read_text().splitlines()
    assert len(cases) == len(set(cases)) == 50
    unknown = 0
    for line in cases:
        t, *w = line.split("|")
        hits = list(lex.scan(t))
        assert w and w == [h["token"] for h in hits if h["reason"] == "unknown"], line
        assert all(t[h["start"] : h["end"]] == h["token"] for h in hits)
        unknown += len(w)
    negative = "The boy sat by the road.|We spoke to a man.|She gave us bread.|Could they come again?|We asked and heard no answer.|Who went into the house?|Take your time.|Every child was there.|Do you hear the water?|He had a job.|Mark the first word.|Now let us sing.|A letter came today.|My mother called.|After two days we returned.|Peace to all.|Read this chapter first.|They walked home.|Our friends met yesterday.|Go away.".split(
        "|"
    )
    assert len(negative) == 20
    for t in negative:
        assert not any(h["reason"] == "unknown" for h in lex.scan(t)), t
    for name in ["Job", "job", "Job’s", "Augustine", "Augustine of Hippo", "Basil", "Nun", "Worms"]:
        (first,) = lex.scan(name)
        assert (
            first["token"] == name
            and first["reason"] == "ambiguous"
            and first["candidates"][0]["second_ipa"]
        ), first
    assert lex.lookup("Zu\u0308rich") == lex.lookup("Zürich")
    assert lex.lookup("Iob")[0]["spelling"] == "Job"
    assert lex.lookup("Cæsarea") and lex.lookup("KJV")
    (hit,) = lex.scan("Sea of Galilee", True)
    assert hit["token"] == "Sea of Galilee"
    assert list(lex.scan("quessilor", strict=True))[0]["reason"] == "unknown"
    assert [h["token"] for h in lex.scan("Qélvorn!\nTa’vyr; Xe‑rah?")] == ["Qélvorn", "Ta’vyr", "Xe‑rah"]
    assert not lex.lookup("Unkaro")
    cmd = [sys.executable, str(ROOT / "lookup.py")]
    assert json.loads(subprocess.check_output(cmd + ["--word", "Job"], cwd=ROOT.parent)) == lex.lookup(
        "Job"
    )
    assert (
        json.loads(subprocess.check_output(cmd, input=b"Elzariv went to the river."))[0]["token"]
        == "Elzariv"
    )
    assert (ROOT / "listen.txt").read_bytes() == prompts(sorted(records, key=key))
    assert (ROOT / "listen300.txt").read_bytes() == prompts(ranked[:300])
    zp = ROOT / "preview" / "names.zip"
    assert zp.stat().st_size <= 25000000
    with ZipFile(zp) as z:
        assert z.namelist() == ["top300.csv"] and z.testzip() is None
        b = z.read("top300.csv")
        assert b == preview(records, refs)
        assert len(list(csv.DictReader(io.StringIO(b.decode("utf-8-sig"))))) == 300
    print(
        "Unique",
        len(records),
        "history",
        sum(r["kind"] in hist for r in records),
        "alternate",
        sum(bool(r["second_ipa"]) for r in records),
    )
    print(Counter(r["check"] for r in records))
    print(
        "Unknown tokens",
        unknown,
        "in 50 sentences, exact. 20 controls, zero unknown tokens. Preview",
        zp.stat().st_size,
        "B.",
    )


if __name__ == "__main__":
    check()
