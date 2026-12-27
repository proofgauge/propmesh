import re
import subprocess
import sys
import time
import unittest
from collections import Counter
from zipfile import ZipFile

from build import build
from find import COUNTS, PERIODS, ROOT, load, search


class Catalogue(unittest.TestCase):
    def test_inventory(self):
        rows = load()
        self.assertEqual(
            Counter((r["時代"], r["分類"]) for r in rows),
            {(e, g): n for e in PERIODS for g, n in COUNTS.items()},
        )
        for field in ("ページ", "所蔵番号"):
            self.assertEqual(len(set(r[field] for r in rows)), len(rows))
        for r in rows:
            self.assertEqual(len(r), 22)
            self.assertRegex(
                r["ページ"], r"^https://www\.metmuseum\.org/art/collection/search/\d+$"
            )
            self.assertEqual(r["利用表示"], "Public Domain")
            self.assertTrue(r["利用条件"].startswith("CC0"))
            for k, v in r.items():
                if k not in ("仮配色の候補", "所在地表記", "文化圏表記"):
                    self.assertTrue(v.strip(), (r["ページ"], k))
                self.assertFalse(re.match(r"^[+@=-]", v))
            if r["色"].startswith("#"):
                self.assertRegex(r["色"], r"^#[0-9A-F]{6}( #[0-9A-F]{6}){2}$")
            elif r["色名"] == "色名未採録":
                self.assertIn("仮色", r["仮配色の候補"])

    def test_pitfalls(self):
        rows = load(True)
        index = {r["ページ"]: r for r in load()}
        for era in PERIODS:
            self.assertGreater(len({r["避けたい描写"] for r in rows if r["時代"] == era}), 10)
        for row in rows:
            ref = index[row["ページ"]]
            self.assertEqual((ref["時代"], ref["物の名前"]), (row["時代"], row["比較用の見本"]))
            self.assertIn(row["分類"], COUNTS)

    def test_search(self):
        actual = search("1世紀 食卓")
        self.assertTrue(actual[0]["ページ"].endswith("/247464"))
        self.assertEqual(actual, search("１世紀の食卓"))
        self.assertEqual(actual, search("食器 第一世紀"))
        self.assertEqual(len(search("３世紀 衣装")), 20)
        self.assertTrue(search("1世紀 窓", True))
        self.assertFalse(search("1世紀 中世"))

    def test_cli(self):
        start = time.perf_counter()
        out = subprocess.check_output(
            [sys.executable, str(ROOT / "find.py"), "1世紀", "食卓"], encoding="utf-8"
        )
        self.assertIn("/247464", out)
        self.assertLess(time.perf_counter() - start, 3)

    def test_package(self):
        self.assertEqual((ROOT / "index.html").read_text(encoding="utf-8"), build())
        path = ROOT / "preview/visual-refs-v1.zip"
        self.assertLessEqual(path.stat().st_size, 25_000_000)
        with ZipFile(path) as z:
            self.assertIsNone(z.testzip())
            self.assertEqual(z.namelist(), ["first-century.png"])
            self.assertEqual(z.read(z.namelist()[0])[:8], b"\x89PNG\r\n\x1a\n")

    def test_page(self):
        from check_pages import compare, parse

        fields = {
            "Object Number": "12.0",
            "Date": "652",
            "Medium": "Glass",
            "Dimensions": "H. 4 cm",
            "Geography": "A, B",
            "Culture": "C",
        }
        row = load()[0]
        row.update(
            所蔵番号="12.0",
            年="652",
            素材原文="Glass",
            寸法="H. 4 cm",
            所在地表記="A",
            文化圏表記="C",
        )
        block = "".join(
            f"<li><strong>{k}:</strong><span>{v}</span></li>" for k, v in fields.items()
        )
        self.assertEqual(compare(row, parse(block.encode())), ["rights"])
        html = (block + "<a>Public Domain</a>").encode()
        self.assertFalse(compare(row, parse(html)))
        row["年"] = "655"
        self.assertEqual(compare(row, parse(html)), ["Date"])


if __name__ == "__main__":
    unittest.main()
