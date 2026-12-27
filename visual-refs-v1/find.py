"""Search the two UTF-8 tables with the standard library only."""

import argparse
import csv
import json
import re
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PERIODS = [
    "族長",
    "出エジプト",
    "王の時代",
    "バビロンとペルシア",
    "1世紀",
    "2〜4世紀",
    "7世紀",
    "中世",
    "宗教改革",
    "宣教の時代",
]
COUNTS = {"服": 20, "道具": 30, "建物": 20, "字や印": 10}
ALIAS = {
    "族長時代": "族長",
    "出エジプト時代": "出エジプト",
    "王国時代": "王の時代",
    "王国": "王の時代",
    "捕囚": "バビロンとペルシア",
    "1c": "1世紀",
    "2c": "2〜4世紀",
    "2世紀": "2〜4世紀",
    "3世紀": "2〜4世紀",
    "4世紀": "2〜4世紀",
    "7c": "7世紀",
    "中世西欧": "中世",
    "宗教改革期": "宗教改革",
    "宣教時代": "宣教の時代",
    "衣装": "服",
    "衣服": "服",
    "小道具": "道具",
    "建築": "建物",
    "文字": "字や印",
    "印章類": "字や印",
    "食事": "食卓",
    "ランプ": "灯",
    "食器": "食卓",
    "インクつぼ": "インク",
    "書き物": "書記",
    "サンダル": "サンダル",
    "くつ": "靴",
    "スプーン": "匙",
    "テーブル": "卓",
    "水さし": "水差し",
    "イス": "椅子",
    "いす": "椅子",
    "れんが": "煉瓦",
    "つぼ": "壺",
    "しっくい": "漆喰",
    "ガラス窓": "窓",
    "十字架": "十字",
    "第一世紀": "1世紀",
    "一世紀": "1世紀",
    "七世紀": "7世紀",
    "東ローマ": "ビザンティン",
    "ビザンツ": "ビザンティン",
}


def norm(s):
    return (
        unicodedata.normalize("NFKC", s)
        .lower()
        .replace("～", "〜")
        .replace("~", "〜")
        .replace("2-4世紀", "2〜4世紀")
    )


def load(pitfalls=False):
    with (ROOT / ("pitfalls.csv" if pitfalls else "references.csv")).open(
        encoding="utf-8-sig", newline=""
    ) as f:
        return list(csv.DictReader(f))


def tokenize(s):
    z = norm(s)
    for t in PERIODS:
        if z.startswith(t + "の"):
            z = t + " " + z[len(t) + 1 :]
    return [ALIAS.get(k, k) for k in re.split("[、,　\\s]+", z.strip()) if k]


def search(query="", pitfalls=False, period="", group="", rows=None):
    if rows is None:
        rows = load(pitfalls)
    tokens = tokenize(query)
    out = []
    for row in rows:
        if period and period != row["時代"]:
            continue
        if group and group != row["分類"]:
            continue
        title = norm(row.get("物の名前", row.get("避けたい描写", "")))
        text = norm(" ".join(row.values()))
        score = 0
        for term in tokens:
            if term in PERIODS:
                if row["時代"] != term:
                    break
            elif term in COUNTS:
                if row["分類"] != term:
                    break
            elif term not in text:
                break
            else:
                score += (
                    4
                    if title == term
                    else 2
                    if term in title
                    else 1
                    if term in row.get("検索語", "")
                    else 0
                )
        else:
            out.append((score, row))
    return [row for _, row in sorted(out, key=lambda hit: -hit[0])]


def cli():
    parser = argparse.ArgumentParser(
        description="場面の言葉を空白で区切るとすべてを含む資料を表示します"
    )
    parser.add_argument("words", nargs="*")
    parser.add_argument("--pitfalls", action="store_true", help="時代違いの注意表を検索")
    parser.add_argument("--period", choices=PERIODS)
    parser.add_argument("--group", choices=list(COUNTS))
    parser.add_argument("--json", action="store_true", help="全列のJSON配列")
    parser.add_argument("-n", "--limit", type=int, help="件数を制限、指定なしは全件")
    opts = parser.parse_args()
    if opts.limit is not None and opts.limit < 1:
        parser.error("件数は1以上")
    rows = search(" ".join(opts.words), opts.pitfalls, opts.period, opts.group)
    hits = rows[: opts.limit]
    if opts.json:
        print(json.dumps(hits, ensure_ascii=False, indent=2))
        return
    print(f"{len(rows)}件中 {len(hits)}件を表示")
    for r in hits:
        if opts.pitfalls:
            print(
                f"\n{r['時代']}　{r['避けたい描写']}\n{r['確認のしかた']}　比較用に「{r['比較用の見本']}」"
            )
        else:
            print(
                f"\n{r['時代']}　{r['分類']}　{r['物の名前']}（{r['資料の種類']}）\n{r['場所']}　{r['年']}　{r['素材']}　{r['寸法']}"
            )
            print("写真の色", r["色"], r["色名"], r["仮配色の候補"])
            print(r["描く時の見所"])
            print(r["所蔵"], r["所蔵番号"], r["利用表示"], r["利用条件"])
        print(r["ページ"])


if __name__ == "__main__":
    cli()
