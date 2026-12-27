"""Lossless display units and a separate, disposable English reading key."""

import re, json, unicodedata
from dataclasses import dataclass
from pathlib import Path

SMALL = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
TENS = "_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()


def cardinal(n):
    if n < 20:
        return SMALL[n]
    if n < 100:
        return TENS[n // 10] + (" " + SMALL[n % 10] if n % 10 else "")
    for size, label in [(10**9, "billion"), (10**6, "million"), (1000, "thousand"), (100, "hundred")]:
        if n >= size:
            return cardinal(n // size) + " " + label + (" " + cardinal(n % size) if n % size else "")


def numbers(m):
    x = m[0].replace(",", "")
    if len(x) > 10 or x.startswith("0") and len(x) > 1:
        return " ".join(SMALL[int(d)] for d in x)
    return cardinal(int(x))


def reading(raw):
    s = unicodedata.normalize("NFKD", raw.casefold().replace("’", "'")).encode("ascii", "ignore").decode()
    s = re.sub(r"(?<=\d)\.(?=\d)", " point ", s)
    s = re.sub(r"(?<=\d)[-](?=\d)", " to ", s)
    s = re.sub(r"\d+(?:,\d{3})*", numbers, s)
    s = s.replace("&", " and ").replace("%", " percent ")
    return re.findall(r"[a-z]+(?:'[a-z]+)*", s)


@dataclass
class Token:
    raw: str
    left: int
    right: int
    spoken: list
    unit: int
    start: int = -1
    end: int = -1
    source: str = ""
    lock: bool = False


@dataclass
class Unit:
    text: str
    kind: str
    tokens: list
    start: int = 0
    end: int = 0


BOOK = r"(?:[1-3] )?(?:Genesis|Exodus|Leviticus|Numbers|Deuteronomy|Joshua|Judges|Ruth|Samuel|Kings|Chronicles|Ezra|Nehemiah|Esther|Job|Psalms?|Proverbs|Ecclesiastes|Song of (?:Solomon|Songs)|Isaiah|Jeremiah|Lamentations|Ezekiel|Daniel|Hosea|Joel|Amos|Obadiah|Jonah|Micah|Nahum|Habakkuk|Zephaniah|Haggai|Zechariah|Malachi|Matthew|Mark|Luke|John|Acts|Romans|Corinthians|Galatians|Ephesians|Philippians|Colossians|Thessalonians|Timothy|Titus|Philemon|Hebrews|James|Peter|Jude|Revelation)"
VERSE = r"\d{1,3}\s*:\s*\d{1,3}(?:\s*[-–—,]\s*(?:\d+:)?\d{1,3})*"
REF = re.compile(r"\b(?:" + BOOK + r"|(?:[1-3] )?[A-Z][a-z]+\.?)\s+" + VERSE, re.I)
PROTECT = [
    REF,
    re.compile(
        r"\b(?:[A-Z][a-z]+(?:[-’\x27][A-Za-z]+)?)(?:\s+(?:(?:of|the|of the|de|van|von)\s+)?[A-Z][a-z]+(?:[-’\x27][A-Za-z]+)?)+"
    ),
    re.compile(
        r"(?<!\w)(?:[$£€]\s*)?\d[\d,.]*(?:[ \u00a0]\d{3})*(?:\s*[-–—/:]\s*\d[\d,.]*)*(?:\s*(?:%|million|billion|thousand|BC|AD|BCE|CE|km|m|kg|ft)\b)?",
        re.I,
    ),
    re.compile(
        r"\b(?:"
        + "|".join(SMALL + TENS[2:] + ["a"])
        + r")(?: (?:hundred|thousand|million|billion|"
        + "|".join(SMALL + TENS[2:])
        + r"|and(?= (?:"
        + "|".join(SMALL + TENS[2:])
        + r")\b)))+\b",
        re.I,
    ),
]


def parse(path, names=()):
    data = Path(path).read_text(encoding="utf-8-sig")
    if Path(path).suffix == ".json":
        records = json.loads(data)
        if not isinstance(records, list):
            raise ValueError("Expected a JSON array")
    else:
        records = []
        for line in data.splitlines():
            if not line:
                continue
            # Do not split abbreviations, book references or decimals.
            for txt in re.split(
                r'(?<=[!?]) (?=[“"A-Z])|(?<!\bMr\.)(?<!\bMs\.)(?<!\bDr\.)(?<!\bSt\.)(?<!\bMrs\.)(?<!\b[A-Z]\.)(?<=\.) (?=[“"A-Z])',
                line,
            ):
                records.append(dict(text=txt))
    units = []
    patterns = PROTECT + [re.compile(r"(?<!\w)" + re.escape(n) + r"(?!\w)", re.I) for n in names if n]
    for i, r in enumerate(records):
        s = r["text"]
        kind = r.get("type", "speech")
        if not s.strip() or s != s.strip() or ("\n" in s or "\r" in s):
            raise ValueError(f"Line {i + 1} needs one unpadded display string")
        if kind not in ("speech", "reference", "scripture", "sound"):
            raise ValueError("unknown type")
        tokens = [
            Token(t[0], t.start(), t.end(), reading(t[0].replace("–", "-").replace("—", "-")), i)
            for t in re.finditer(r"\S+", s)
        ]
        for a, b in zip(tokens, tokens[1:]):
            if s[a.right : b.left] != " ":
                a.lock = True
        for pattern in patterns:
            for m in pattern.finditer(s):
                first = next(j for j, t in enumerate(tokens) if t.right > m.start())
                last = max(j for j, t in enumerate(tokens) if t.left < m.end())
                for j in range(first, last):
                    tokens[j].lock = True
                if pattern is REF and re.fullmatch("[123]", tokens[first].raw):
                    tokens[first].spoken = [["first", "second", "third"][int(tokens[first].raw) - 1]]
        if "readings" in r:
            for key, value in r["readings"].items():
                tokens[int(key)].spoken = reading(value)
        u = Unit(s, kind, tokens)
        if kind == "sound":
            u.start = round(r["start"] * 1000)
            u.end = round(r["end"] * 1000)
            if u.start < 0 or u.end <= u.start:
                raise ValueError("sound time")
        elif not any(t.spoken for t in tokens):
            raise ValueError("No English words on line " + str(i + 1))
        units.append(u)
    if not units:
        raise ValueError("Empty source")
    return units
