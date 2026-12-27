"""Read text on each collection page. No image URLs or bytes are requested."""

import csv
import re
import sys
import time
from pathlib import Path

import requests
from bs4 import BeautifulSoup

BASE = "https://www.metmuseum.org/art/collection/search/"
ROOT = Path(__file__).resolve().parent


def clean(s):
    return re.sub(r"\s+", " ", s).strip()


def parse(doc):
    soup = BeautifulSoup(doc, "lxml", from_encoding="utf-8")
    fields = {}
    for item in soup.select("li"):
        key = item.find("strong", recursive=False)
        if not key:
            continue
        k = clean(key.get_text(" ")).rstrip(":")
        if k in {
            "Title",
            "Object Number",
            "Date",
            "Culture",
            "Geography",
            "Medium",
            "Dimensions",
            "Period",
            "Classification",
            "Curatorial Department",
            "Object Name",
        }:
            fields[k] = clean(
                " ".join(x.get_text(" ") for x in item.find_all("span", recursive=False))
            )
    words = [
        clean(t.get_text(" "))
        for t in soup.select("button, a, span")
        if "Public Domain" in t.get_text(" ")
    ]
    fields["rights"] = "Public Domain" if "Public Domain" in words else ""
    return fields


def page(id_):
    res = requests.get(
        BASE + str(int(id_)),
        timeout=(8, 30),
        headers={"User-Agent": "CC0-Reference-Catalogue/1.0 (metadata only)"},
    )
    res.raise_for_status()
    if res.url.rstrip("/") != BASE + str(id_):
        raise ValueError("different object URL")
    return parse(res.content)


def compare(row, fields):
    exact = {
        "Object Number": row["所蔵番号"],
        "Date": row["年"],
        "Medium": row["素材原文"],
        "Dimensions": row["寸法"],
        "Culture": row["文化圏表記"],
        "rights": row["利用表示"],
        "Geography": row["所在地表記"],
    }
    got = dict(fields)
    got["Geography"] = got.get("Geography", "").split(",")[0].split(";")[0]
    return [
        k
        for k, v in exact.items()
        if got.get(k, "") != v or (k == "rights" and v != "Public Domain")
    ]


def run():
    import argparse

    parser = argparse.ArgumentParser(
        description="個別ページで所蔵番号・年代・所在地・材質・寸法・公開表示を照合"
    )
    parser.add_argument("ids", nargs="*", help="末尾の数字。省略時は全行")
    parser.add_argument(
        "--colors", action="store_true", help="公開条件を再確認後、掲載写真の測色も再現"
    )
    opt = parser.parse_args()
    allowed = set(opt.ids)
    with (ROOT / "references.csv").open(encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    if not allowed.issubset({r["ページ"].split("/")[-1] for r in rows}):
        parser.error("該当しない番号")
    n = bad = 0
    for row in rows:
        k = row["ページ"].split("/")[-1]
        if allowed and k not in allowed:
            continue
        if n:
            time.sleep(0.5)
        n += 1
        try:
            fields = page(k)
            diff = compare(row, fields)
            if not diff and opt.colors and row["色"].startswith("#"):
                from swatch import swatch

                if swatch(k, fields["Object Number"], fields["rights"]) != row["色"]:
                    diff.append("photo colors")
            print(k, ",".join(diff) if diff else "OK", flush=True)
            bad += int(bool(diff))
        except (requests.RequestException, ValueError, OSError, KeyError) as exc:
            print(k, "未確認", type(exc).__name__, flush=True)
            bad += 1
            if getattr(getattr(exc, "response", None), "status_code", 0) in (403, 429):
                break
    print(n, "件中、相違または未確認", bad)
    return int(bool(bad or n != (len(allowed) if allowed else len(rows))))


if __name__ == "__main__":
    sys.exit(run())
