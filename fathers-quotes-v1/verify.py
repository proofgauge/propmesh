"""Short English passages. Chapter and text must both match the cited edition."""

import argparse
import csv
import itertools
import re
import subprocess
import sys
import time
from collections import Counter
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
from urllib.parse import unquote

from lxml import html

HOME = Path(__file__).resolve().parent
CACHE = HOME / "work" / "cache"
WS = "https://en.wikisource.org/w/index.php?oldid="
WQ = "https://en.wikiquote.org/w/index.php?oldid="
BIB = "https://www.newadvent.org/fathers/"
TOPICS = [
    "三位一体",
    "復活",
    "受難",
    "聖書の成り立ち",
    "祈り",
    "迫害",
    "クリスマス",
    "ニカイア",
    "死と葬り",
    "ゆるし",
]
LAST = 0
OFFLINE = False
SPAN_FIELDS = ("author", "date_ce", "book", "edition", "translator", "edition_year")


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def read(name):
    with (HOME / (name + ".csv")).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def index(rows, key):
    records = {x[key]: x for x in rows}
    require(len(rows) == len(records), "duplicate " + key)
    return records


def digest(s):
    return sha256(s.encode()).hexdigest()


def norm(s):
    return " ".join(s.split())


def words(s):
    return len(re.findall(r"[^\W_]+(?:[’'\-][^\W_]+)*", s))


def page_url(rid):
    require(re.fullmatch(r"[0-9]+", rid), "bad revision")
    return WS + rid


def cachefile(url):
    return CACHE / (digest(url) + ".html")


def fetch(url):
    global LAST
    require(
        any(
            re.fullmatch(re.escape(prefix) + r"\d+" + ext, url)
            for prefix, ext in ((WS, ""), (WQ, ""), (BIB, r"\.htm"))
        ),
        "unrecognized address",
    )
    f = cachefile(url)
    if f.exists():
        return f.read_bytes()
    require(not OFFLINE, "no saved page " + url)
    time.sleep(max(0, LAST + 1.0 - time.monotonic()))
    raw = subprocess.check_output(
        [
            "curl",
            "--proto",
            "=https",
            "--max-time",
            "42",
            "--retry",
            "2",
            "--retry-delay",
            "5",
            "-fsS",
            url,
        ]
    )
    LAST = time.monotonic()
    require(
        len(raw) > 1500 and (b"mw-content-text" in raw or url.startswith(BIB)),
        "empty page " + url,
    )
    f.parent.mkdir(parents=True, exist_ok=True)
    temp = f.with_suffix(".part")
    temp.write_bytes(raw)
    temp.replace(f)
    return raw


@lru_cache(maxsize=170)
def document(url):
    d = html.fromstring(fetch(url).decode("utf-8"))
    rev = re.search(
        r'"wgRevisionId":(\d+)', d.xpath('string(//script[contains(.,"wgRevisionId")])')
    )
    require(rev and rev[1] == url.rsplit("=", 1)[1], "wrong revision " + url)
    area = d.xpath('//div[@id="mw-content-text"]')[0]
    for y in area.xpath(".//style|.//script|.//noscript"):
        y.drop_tree()
    title = (
        unquote(d.xpath('//link[@rel="canonical"]/@href')[0])
        .split("/wiki/")[-1]
        .replace("_", " ")
    )
    return title, area


@lru_cache(None)
def paragraphs(rid):
    title, area = document(page_url(rid))
    pp = [
        norm(y.text_content())
        for y in area.xpath(
            ".//p[not(ancestor::li or ancestor::table or ancestor::footer or ancestor::aside)]"
        )
        if norm(y.text_content())
    ]
    return title, pp


def volume_path(title, kind):
    if kind in ("chapter", "treatise_ch", "sermon", "section"):
        return title.rsplit("/", 1)[0]
    return title


def number(s):
    if s.isdigit():
        return int(s)
    d = {"I": 1, "V": 5, "X": 10, "L": 50, "C": 100}
    a = [d[c] for c in s] + [0]
    return sum(i if i >= j else -i for i, j in itertools.pairwise(a))


def chapter(title, pp, n, source):
    require(1 <= n <= len(pp), "paragraph out of range")
    kind = source["structure"]
    require(
        digest(volume_path(title, kind)) == source["path_sha256"],
        "wrong book or volume",
    )

    def preceding(pattern):
        for p in reversed(pp[:n]):
            m = re.match(pattern, p)
            if m:
                return number(m[1])
        raise ValueError("section heading missing")

    if kind in ("chapter", "treatise_ch"):
        chap = preceding(r"^Chapter ([IVXLC]+|\d+)\.")
        if kind == "chapter":
            require(
                title.endswith("/Chapter " + str(chap))
                or number(title.rsplit("/", 1)[1]) == chap,
                "inconsistent chapter heading",
            )
        return "ch." + str(chap)
    if kind == "section":
        sec = preceding(r"^(\d+)\.")
        require(title.endswith("/Section " + str(sec)), "wrong numbered section")
        return "§" + str(sec)
    if kind == "sermon":
        item = preceding(r"^Sermon ([IVXLC]+)\.")
        require(title.endswith("/Sermon " + str(item)), "wrong sermon")
        return str(item) + "." + str(preceding(r"^([IVXLC]+)\. "))
    require(kind == "numbered", "unknown structure")
    if source["book_id"] == "FEST":
        require(pp[0].startswith("From Letter XXXIX."), "wrong letter")
    return "§" + str(preceding(r"^…?(\d+)\."))


def cite(row, source, text=None, section=None):
    q = row["english"] if text is None else text
    ch = section if section is not None else row["chapter"]
    require(all(row[k] == source[k] for k in SPAN_FIELDS), "metadata mismatch")
    require(row["url"] == page_url(row["revision"]), "revision mismatch")
    title, pp = paragraphs(row["revision"])
    n = int(row["paragraph"])
    actual = chapter(title, pp, n, source)
    require(
        ch == actual and row["chapter"] == actual,
        "chapter mismatch, expected " + actual,
    )
    p = pp[n - 1]
    a, b = int(row["start"]), int(row["end"])
    require(
        0 <= a < b <= len(p) and digest(p) == row["paragraph_sha256"],
        "changed paragraph",
    )
    expected = p[a:b]
    if q != expected or q != row["english"]:
        i = next(
            (i for i, (x, y) in enumerate(zip(expected, q)) if x != y),
            min(len(q), len(expected)),
        )
        raise ValueError(
            "text mismatch at character "
            + str(i + 1)
            + ", source "
            + repr(expected[i : i + 12])
            + ", input "
            + repr(q[i : i + 12])
        )
    require(
        1 <= words(q) <= 40 and words(q) == int(row["words"]) and len(q.split()) <= 40,
        "word count",
    )
    require(0 < int(source["edition_year"]) < 1929, "edition date")
    return pp, n, a, b


@lru_cache(None)
def credits(addr):
    d = html.fromstring(fetch(addr))
    name = re.search(r"\((.+?)\)\s*$", d.xpath("string(//title)"))
    line = norm(
        d.xpath('string(//*[@id="source"] | //*[@id="src"] | //*[@class="source"])')
    )
    translator = re.search(r"Translated by (.+?)\. From ", line)
    year = re.search(r", (\d{4})\.\)", line)
    require(name and translator and year, "check bibliography manually " + addr)
    return name[1], translator[1], year[1]


def disputed(row):
    chapter = row["chapter"]
    require(chapter in ("Disputed", "Misattributed"), "unverified heading")
    require(row["url"] == WQ + row["revision"] + "#" + chapter, "wrong evidence link")
    _, area = document(row["url"].split("#")[0])
    items = area.xpath(".//li[not(ancestor::li)]")
    p = items[int(row["paragraph"]) - 1]
    require(p.xpath("preceding::h2[1]")[0].get("id") == chapter, "wrong listing")
    t = norm(p.text_content())
    require(
        digest(t) == row["paragraph_sha256"]
        and t[int(row["start"]) : int(row["end"])] == row["english"],
        "warning string mismatch",
    )


def catalog():
    sources = index(read("sources"), "book_id")
    rows = index(read("quotes"), "id")
    rejected = index(read("do-not-use"), "id")
    require(not rows.keys() & rejected.keys(), "overlapping ID")
    return sources, rows, rejected


def validate(negative=False):
    sources, rows, rejected = catalog()
    allrows = list(rows.values()) + list(rejected.values())
    counts = Counter(row["topic"] for row in rows.values())
    require(
        set(counts) == set(TOPICS) and all(n == 40 for n in counts.values()),
        "topic totals",
    )
    require(
        len(rejected) > 30 and len({r["english"] for r in allrows}) == len(allrows),
        "totals or duplication",
    )
    require(
        set(sources) == {r["book_id"] for r in allrows} - {"UNVERIFIED"},
        "book identifiers",
    )
    checked = 0
    for s in sources.values():
        for k in ("title_or_credit", "rights", "dating_page"):
            if s[k]:
                title, area = document(s[k])
                require(
                    len(title) > 8 and len(norm(area.text_content())) > 40,
                    "missing edition",
                )
                if k == "rights":
                    require(
                        "public domain" in norm(area.text_content()).lower(),
                        "license label missing",
                    )
        _, _, year = credits(s["bibliography"])
        require(s["edition_year"] == year, "edition bibliography " + s["book_id"])
    for r in allrows:
        try:
            if r["id"] in rejected:
                require(
                    r["topic"] == "使わない"
                    and len(r["translation_ja"]) > 5
                    and r["reason"]
                    and r["author"].endswith("?"),
                    "missing warning",
                )
                if r["book_id"] == "UNVERIFIED":
                    require(
                        r["url"] == r["evidence"] and r["edition_year"] == "—",
                        "no approved source",
                    )
                    disputed(r)
                    continue
                require(
                    r["evidence"] == sources[r["book_id"]]["title_or_credit"],
                    "missing evidence",
                )
            else:
                require(
                    r["context_ja"].count("。") == 1
                    and r["context_ja"].endswith("。")
                    and "?" not in r["author"],
                    "context or attribution",
                )
            s = sources[r["book_id"]]
            cite(r, s)
            if negative:
                q = r["english"]
                i = len(q) // 2
                cases = [
                    (r, q[:i] + "※" + q[i + 1 :], None),
                    (r, None, r["chapter"] + "0"),
                    (dict(r, start=str(int(r["start"]) + 1)), None, None),
                    (r, " " + q, None),
                ]
                for changed, text, chapter_input in cases:
                    try:
                        cite(changed, s, text, chapter_input)
                    except ValueError:
                        checked += 1
                    else:
                        raise ValueError("failed negative test")
        except Exception as e:
            raise ValueError(r["id"] + " " + str(e)) from e
    print(" / ".join(t + " " + str(counts[t]) for t in TOPICS))
    print(
        f"一致 {len(rows)}件、本文 {len({r['url'] for r in rows.values()})}ページ、最長 {max(int(r['words']) for r in rows.values())} 語"
    )
    unsourced = sum(r["book_id"] == "UNVERIFIED" for r in rejected.values())
    print(
        f"使わない {len(rejected)}件（疑作本文 {len(rejected) - unsourced}件、流布句の注意欄 {unsourced}件）"
    )
    if negative:
        print("誤字・章違い・位置違い・空白追加を検出", checked)


def denied(rows, q):
    for r in rows.values():
        if r["english"] in q or q == r["id"]:
            raise ValueError(
                "使わない " + r["id"] + " " + r["reason"] + " " + r["evidence"]
            )


def check(args):
    sources, rows, rejected = catalog()
    if args.id:
        denied(rejected, args.id)
        require(args.id in rows, "unknown id")
        chosen = [rows[args.id]]
    else:
        require(args.text is not None, "provide --text or --id")
        denied(rejected, args.text)
        chosen = [r for r in rows.values() if args.text == r["english"]]
        require(
            chosen,
            "登録文と一致しません。別の文を調べるには locate を使用してください。",
        )
    for r in chosen:
        s = sources[r["book_id"]]
        if args.book:
            require(args.book == r["book_id"], "book mismatch")
        pp, n, a, b = cite(r, s, args.text, args.chapter)
        print("一致", r["id"], r["book"], r["chapter"], r["url"])
        print(r["english"])
        print(r["context_ja"])
        if args.context:
            print(
                "\n".join(
                    pp[max(0, n - 2) : n - 1]
                    + [pp[n - 1][:a] + "【" + pp[n - 1][a:b] + "】" + pp[n - 1][b:]]
                    + pp[n : n + 1]
                )
            )


def locate(args):
    sources, rows, rejected = catalog()
    q = args.text
    require(1 <= words(q) <= 40 and len(q.split()) <= 40, "1–40 words")
    denied(rejected, q)
    require(
        args.book in sources and not sources[args.book]["author"].endswith("?"),
        "対象外の書",
    )
    s = sources[args.book]
    seen = set()
    matches = 0
    for r in rows.values():
        if r["book_id"] != args.book or r["chapter"] != args.chapter:
            continue
        page = r["revision"]
        if page in seen:
            continue
        seen.add(page)
        title, pp = paragraphs(page)
        for n, p in enumerate(pp, 1):
            if q not in p:
                continue
            try:
                ch = chapter(title, pp, n, s)
            except ValueError:
                continue
            if ch != args.chapter:
                continue
            for m in re.finditer(re.escape(q), p):
                print("該当文字列", r["url"], ch, n, m.start(), m.end(), digest(p))
                matches += 1
    require(seen, "指定の書・章は収録範囲外です。")
    require(matches, "指定の章に完全一致する箇所がありません。")
    print(
        "未審査。見出しや他者の発言の可能性があります。前後と帰属を確認してください。"
    )


def resolve(args):
    sources, rows, _ = catalog()
    key = rows[args.key]["book_id"] if args.key in rows else args.key
    require(key in sources, "unknown book or id")
    s = sources[key]
    a, t, y = credits(s["bibliography"])
    print(s["book"], s["date_ce"], s["edition"], y)
    print(
        s["author"],
        a,
        "ほか共同執筆"
        if s["author"].endswith("+")
        else "帰属に疑い"
        if s["author"].endswith("?")
        else "",
    )
    print(s["translator"], t)
    print(s["note"])
    print(s["title_or_credit"])
    print(s["bibliography"])


def expanded(_):
    """Print the two credit fields locally. Keep public rows coded."""
    sources, rows, _ = catalog()
    result = []
    for row in rows.values():
        source = sources[row["book_id"]]
        cite(row, source)
        a, t, y = credits(source["bibliography"])
        require(y == row["edition_year"], "edition mismatch")
        result.append(
            dict(
                row,
                author_credit=a
                + (" ほか共同執筆" if row["author"].endswith("+") else ""),
                translator_credit=t,
                credit_url=source["title_or_credit"],
            )
        )
    writer = csv.DictWriter(
        sys.stdout, fieldnames=result[0].keys(), lineterminator="\n"
    )
    writer.writeheader()
    writer.writerows(result)


def main():
    global OFFLINE
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--offline", action="store_true", help="use downloaded files only")
    sub = cli.add_subparsers(dest="action", required=True)
    p = sub.add_parser("all")
    p.add_argument("--test", action="store_true")
    p.set_defaults(func=lambda a: validate(a.test))
    p = sub.add_parser("check")
    for k in ["id", "text", "book", "chapter"]:
        p.add_argument("--" + k)
    p.add_argument("--context", action="store_true")
    p.set_defaults(func=check)
    p = sub.add_parser("locate")
    for k in ["book", "chapter", "text"]:
        p.add_argument("--" + k, required=True)
    p.set_defaults(func=locate)
    p = sub.add_parser("resolve")
    p.add_argument("key")
    p.set_defaults(func=resolve)
    sub.add_parser("expand").set_defaults(func=expanded)
    args = cli.parse_args()
    OFFLINE = args.offline
    args.func(args)


if __name__ == "__main__":
    try:
        main()
    except (
        ValueError,
        KeyError,
        IndexError,
        OSError,
        subprocess.SubprocessError,
        UnicodeError,
    ) as e:
        print("検証不可", str(e), file=sys.stderr)
        sys.exit(1)
