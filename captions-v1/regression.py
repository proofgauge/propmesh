"""Additional cases. No speech model is needed for these tests."""

import tempfile, itertools, os
from pathlib import Path
from script import parse, reading
from align import sequence, audit
from layout import wrap, validate, Cue, unpack, write, glyphs


def test(root):
    path = root / "lines.txt"

    def source(s, names=()):
        path.write_text(s, encoding="utf-8")
        return parse(path, names)

    def spans(s, terms, names=()):
        u = source(s, names)[0]
        for text in terms:
            start = u.text.index(text)
            end = start + len(text)
            locks = [t.lock for t in u.tokens if t.left >= start and t.right < end]
            assert locks and all(locks), (s, text, locks)
        if len(s) <= 85:
            _, p = wrap(u, 0, len(u.tokens))
            if p:
                assert all(any(t in line for line in p) for t in terms), p

    spans(
        "We read the story about Mary Magdalene and the Sea of Galilee.",
        ["Mary Magdalene", "Sea of Galilee"],
    )
    spans(
        "The reference is 1 John 4:8 and the next one is Song of Songs 2:1–3.",
        ["1 John 4:8", "Song of Songs 2:1–3"],
    )
    spans("They carried 1 200 kg on the road for 23 – 25 km.", ["1 200 kg", "23 – 25 km"])
    spans("Count two hundred and thirty five stones.", ["two hundred and thirty five"])
    spans(
        "This phrase includes an unusual place in the middle.", ["an unusual place"], ["an unusual place"]
    )
    assert reading("1,245.8") == ["one", "thousand", "two", "hundred", "forty", "five", "point", "eight"]
    assert len(source("Mr. Green went home. Wait!\nA quiet room.")) == 3
    assert reading("John’s") == ["john's"]
    xml = source("A & B < C.")[0]
    xml.start = 100
    xml.end = 1600
    for t in xml.tokens:
        t.start = 100
        t.end = 1600
    for fmt in ["srt", "vtt"]:
        p = root / ("caption." + fmt)
        write([Cue(3661001, 3662299, [xml.text], 0, 0, len(xml.tokens))], p)
        assert unpack(p) == [(3661001, 3662299, [xml.text])]
    units = source("A short test.\nNext line.")
    for j, u in enumerate(units):
        for i, t in enumerate(u.tokens):
            t.start = 2000 * j + i * 200
            t.end = t.start + 198
        u.start = u.tokens[0].start
        u.end = u.tokens[-1].end

    def check(code, cues):
        assert code in {e["code"] for e in validate(units, cues, 5000)[0]}, code

    def two(a, b):
        return [Cue(0, a, [units[0].text], 0, 0, 3), Cue(b, b + 1200, [units[1].text], 1, 0, 2)]

    assert not validate(units, two(1500, 2000), 5000)[0]
    check("short_gap", two(1970, 2000))
    check("overlap", two(2111, 2000))
    check("too_long", two(6800, 7000))
    check("too_short", two(606, 2000))
    check("fast", two(612, 2000))
    check("uncovered_speech", two(100, 2000))
    for code, lines in [
        ("width", ["a" * 43]),
        ("lines", ["one", "two", "three"]),
        ("unreadable", ["bad\u200b"]),
        ("text_changed", ["Edited."]),
    ]:
        a = two(1500, 2000)
        a[0].lines = lines
        check(code, a)
    bad = source("A mystery " + chr(0x10FFFF) + ".")
    assert glyphs(bad, os.getenv("CAPTION_FONT", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"))
    for n, m in itertools.product(range(6), repeat=2):
        a = list("alpha")[:n]
        b = list("alpss")[:m]
        ops = sequence(a, b)
        assert [i for i, j in ops if i is not None] == list(range(n))
        assert [j for i, j in ops if j is not None] == list(range(m))
    units = source("Bring the red book.")

    def block(s):
        data = [dict(word=w, start=100 + 300 * i, end=395 + 300 * i) for i, w in enumerate(s.split())]
        return dict(open=data, guided=data, start=100, end=data[-1]["end"])

    errs, notes = audit(units, [block("bring the blue book")], [], 2100)
    assert any(e["code"] == "word_mismatch" and "red / blue" in e["detail"] for e in errs)
    assert units[0].text == "Bring the red book."
    units = source("A lost line.")
    errs, _ = audit(units, [], [], 3000)
    assert any(t["code"] == "script_only" for t in errs)
    units = source("Wait before leaving.")
    errs, _ = audit(units, [block("wait before leaving"), block("take another road")], [], 3000)
    assert any(t["code"] == "audio_only" for t in errs)
    print(
        "PASS: protected spans, two formats, time limits, glyphs, 36 alignment shapes and speech differences"
    )


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O")
    with tempfile.TemporaryDirectory() as root:
        test(Path(root))
