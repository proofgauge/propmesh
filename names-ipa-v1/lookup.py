"""Read-only pronunciation lookup and review queue. Uses Python standard library only."""

import argparse
import csv
import json
import re
import sys
import unicodedata as ud
from pathlib import Path
from collections import defaultdict

ROOT = Path(__file__).resolve().parent
# Tokens keep internal apostrophes, combining marks, and hyphens. Preserve offsets in the input.
word = r"[^\W\d_][\u0300-\u036f]*(?:[^\W\d_][\u0300-\u036f]*)*"
TOKEN = re.compile(word + r"(?:[-‑‐'’]" + word + r")*")
DASH = str.maketrans({"’": "'", "‑": "-", "‐": "-"})
COMMON = set(
    """a about according after again all also an and another answer any anyone apostle are area arrived as ask asked at away back before behold belongs besides between beware bishop book both bridge bring brother but by call called came can chapter child children church city come coming could council covered daughter day did disciples do does down dr during each early east elder enter even evening every everyone everything family far father finally find first follow for friend from give go gospel had has have he hear heard hello here his home house how i if in into is it it's its keep king king's kingdom lady land last late later let letter listen little look lord man many march meet men met morning mother mount mr mrs my name names near nearby never new next no nobody north now of old once one order our out over peace people person place please pope praise prince prophet psalm put queen question read remember returned river road ruler saint saw say says see send several she sing sir sister some someone something sometimes son south speak spoke st still stone street suddenly take teacher tell temple text that the their them then there these they third this those through time to today told tomorrow tonight took town two under up us village visit visited walked walking was we well went were west what when where which while who whom whose why will with woman women wonderful word words world would write writer written wrote year yes yesterday you your""".split()
)
NEUTRAL = {"on", "so", "no", "am", "put", "be", "mark", "ram", "sin", "lot", "bear", "may", "will", "job"}


def norm(s):
    return ud.normalize("NFC", s).translate(DASH).casefold().strip()


def keys(s):
    return tuple(norm(t.group()) for t in TOKEN.finditer(s))


def bare(s):
    return "".join(c for c in ud.normalize("NFD", s.replace("æ", "ae")) if not ud.combining(c))


def folded(t):
    return tuple(bare(s) for s in t)


def read(name):
    with (ROOT / name).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


class Lexicon:
    def __init__(self, rows=None):
        self.rows = read("names.csv") if rows is None else rows
        self.index = {}
        self.aliases = defaultdict(list)
        self.width = 1
        for r in self.rows:
            t = keys(r["spelling"])
            if not t or t in self.index:
                raise ValueError("Ambiguous spelling " + r["spelling"])
            self.index[t] = r
            for txt in [r["spelling"], *r["aliases"].split("|")]:
                if not txt:
                    continue
                a = keys(txt)
                self.width = max(self.width, len(a))
                for b in set([a, folded(a)]):
                    if r not in self.aliases[b]:
                        self.aliases[b].append(r)

    def get(self, k):
        if k in self.index:
            return [self.index[k]]
        return self.aliases.get(k) or self.aliases.get(folded(k), [])

    def lookup(self, phrase):
        return self.get(keys(phrase))

    def scan(self, text, include_known=False, strict=False):
        tokens = list(TOKEN.finditer(text))
        i = 0
        while i < len(tokens):
            t = tokens[i]
            raw = t.group()
            s = norm(raw)
            namecase = any(c.isupper() for c in raw)
            k = i
            hits = []
            key = []
            end = i + 1
            while k < len(tokens) and k < i + self.width:
                if k > i and not re.fullmatch(
                    r"[ \t\u00a0]+", text[tokens[k - 1].end() : tokens[k].start()]
                ):
                    break
                key.append(norm(tokens[k].group()))
                test = self.get(tuple(key))
                if not test and key[-1].endswith("'s"):
                    test = self.get(tuple(key[:-1] + [key[-1][:-2]]))
                if test and (k > i or namecase or strict or s in ("job", "augustine")):
                    hits, end = test, k + 1
                k += 1
            i = end
            segment = text[t.start() : tokens[end - 1].end()]
            if not hits:
                if (not namecase and not strict) or s in COMMON or s.isdigit():
                    continue
                reason = "unknown"
            elif len(hits) > 1:
                reason = "ambiguous"
            else:
                row = hits[0]
                # A lower-case common noun is never silently replaced by a biblical name.
                if row["second_ipa"] or s in NEUTRAL and len(segment.split()) == 1:
                    reason = "ambiguous"
                elif norm(row["spelling"]) != norm(segment).removesuffix("'s") and norm(
                    row["spelling"]
                ) != norm(segment):
                    reason = "alias"
                elif row["check"] in ("ONE", "EST", "DIFFER", "MATCH+", "RULE", "CHOICE"):
                    reason = "review"
                else:
                    reason = "known"
            if include_known or reason != "known":
                yield dict(
                    reason=reason,
                    token=segment,
                    start=t.start(),
                    end=tokens[end - 1].end(),
                    candidates=[
                        {
                            k: r[k]
                            for k in (
                                "spelling",
                                "ipa",
                                "misaki",
                                "second_ipa",
                                "second_misaki",
                                "context",
                                "check",
                            )
                        }
                        for r in hits
                    ],
                )


def main():
    ap = argparse.ArgumentParser(description="Look up a name or list spelling and reading issues.")
    select = ap.add_mutually_exclusive_group()
    select.add_argument("--word")
    select.add_argument("--text")
    select.add_argument("--file", type=Path)
    ap.add_argument("--all", action="store_true", help="Include exact known names.")
    ap.add_argument("--strict", action="store_true", help="Include lower-case tokens except stop words.")
    ns = ap.parse_args()
    lex = Lexicon()
    if ns.word is not None:
        items = lex.lookup(ns.word)
    else:
        text = (
            ns.text
            if ns.text is not None
            else ns.file.read_text(encoding="utf-8-sig")
            if ns.file
            else sys.stdin.read()
        )
        items = list(lex.scan(text, ns.all, ns.strict))
    print(json.dumps(items, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
