"""Typeset a one-page sample from the catalogue. Only text and swatches are drawn."""

import re
from functools import lru_cache
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from find import ROOT, load
from PIL import Image, ImageDraw, ImageFont

FONT = Path("/usr/share/fonts/opentype/noto")
HEAD = "時代の見本"
ITEMS = [
    (
        "食卓",
        247464,
        "卓",
        "1世紀",
        "81.3 × 65.4 × 106",
        "天板と脚の比を見て、座る人の肘の高さを決める。",
    ),
    (
        "",
        325902,
        "煮炊きの鍋",
        "1世紀頃",
        "13.3 × 15.9 × 14.6",
        "炉に掛ける鍋の口径と底の丸みを比べる。",
    ),
    (
        "",
        246126,
        "土の皿",
        "1世紀初め",
        "高 4　径 16.7",
        "片手で運ぶときの親指と縁の重なりを見る。",
    ),
    ("", 245373, "六角形の水差し", "1世紀", "高 9.8", "型吹きガラスの面ごとに光の映り方を分ける。"),
    ("", 250593, "青銅の匙", "1世紀", "12.9", "柄を握ったとき、手からどのくらい出るかを見る。"),
    (
        "",
        241379,
        "土の油灯",
        "40〜100年頃",
        "高 2.4　長 9.4",
        "灯芯を出す口の位置から、炎が落とす影を考える。",
    ),
    (
        "装い",
        247105,
        "トガを着た像",
        "1世紀",
        "像の高さ 182.9",
        "肩から腰に落ちるひだの向きと奥行きを追う。",
    ),
    (
        "",
        547841,
        "縞の頭布を表す面",
        "1世紀半ば",
        "面の高さ 18　幅 10.2",
        "額からこめかみへ、縞の向きが変わる所を見る。",
    ),
    (
        "建築",
        248316,
        "唐草の付け柱",
        "1世紀前半",
        "350.5 × 71.1",
        "壁面に対して唐草の彫りが作る陰影を見る。",
    ),
    (
        "",
        245849,
        "白鳥の壁画片",
        "14〜68年頃",
        "断片 15.8 × 12.8",
        "羽と地色の境を見て、装飾の線の太さを比べる。",
    ),
    (
        "字と印",
        245722,
        "インク壺",
        "1世紀",
        "高 5.7　径 6.3",
        "ペンを入れる口の広さと机上の占有面積を見る。",
    ),
    (
        "",
        569664,
        "陶片に残る文字",
        "37〜41年",
        "11.5 × 10.2 × 3",
        "陶片の縁に沿って、書き出しと行間を見比べる。",
    ),
    (
        "",
        246889,
        "青銅の大型貨幣",
        "37〜38年",
        "径 3.3",
        "肖像の縁に沿う文字の大きさを指先と比べる。",
    ),
]


@lru_cache(None)
def font(sz, style):
    face = {"b": "SansCJK-Bold", "s": "SerifCJK-Regular", "r": "SansCJK-Regular"}[style]
    return ImageFont.truetype(str(FONT / f"Noto{face}.ttc"), sz, index=0)


def draw():
    papers = {int(r["ページ"].split("/")[-1]): r for r in load() if r["時代"] == "1世紀"}
    base = "#F8F6EF"
    ink = "#152D30"
    accent = "#A64127"
    muted = "#4D6060"
    w, h = 3200, 2320
    im = Image.new("RGB", (w, h), base)
    d = ImageDraw.Draw(im)
    rect = d.rectangle

    def txt(x, y, s, sz=34, face="r", color=ink, limit=0):
        f = font(sz, face)
        width = d.textlength(s, font=f)
        if limit:
            assert width <= limit, (s, width, limit)
        d.text((x, y), s, font=f, fill=color, anchor="lm")

    def rule(y, c="#B6C0B8", size=2, x=115):
        rect((x, y, w - 115, y + size - 1), c)

    rect((0, 0, w, 16), accent)
    txt(115, 93, HEAD + "　　所蔵品から", 33, "b", accent)
    txt(115, 205, "1世紀の暮らし", 104, "s")
    txt(953, 220, "食卓・装い・建築・字と印", 41, "r", muted)
    txt(2370, 105, "メトロポリタン美術館", 42, "b")
    txt(2370, 178, "Public Domain   /   Open Access   ·   CC0", 33, "r", muted)
    txt(2370, 237, "全80件から13件を抜粋　　寸法は cm", 32, "r", muted)
    rect((115, 313, w - 115, 403), ink)
    columns = [145, 340, 780, 1250, 1780, 2040, 2898]
    for x, title in zip(
        columns,
        [
            "場面",
            "資料と所蔵番号",
            "地域・文化圏／年",
            "素材／寸法",
            "写真の色",
            "描く時の見所",
            "資料ID",
        ],
        strict=True,
    ):
        txt(x, 357, title, 30, "b", base)
    for j, (grp, num, name, age, size, why) in enumerate(ITEMS):
        r = papers[num]
        y = 404 + 122 * j
        if grp and j:
            rule(y, accent, 3)
        elif j:
            rule(y, x=330)
        if grp:
            txt(145, y + 59, grp, 36, "b", accent, 180)
        for value in re.findall(r"[0-9]+(?:\.[0-9]+)?", size):
            assert value in r["寸法"]
        txt(340, y + 39, name, 36, "b", ink, 423)
        txt(340, y + 87, r["所蔵番号"], 30, "r", muted, 402)
        place = r["場所"].replace("レヴァント・ペトラ／", "ペトラ／")
        txt(780, y + 39, place, 31, "r", ink, 448)
        txt(780, y + 85, age, 31, "r", muted, 410)
        txt(1250, y + 39, r["素材"], 33, "r", ink, 493)
        txt(1250, y + 85, size, 31, "r", muted, 480)
        colors = r["色"].split()
        assert len(colors) == 3
        for a, col in enumerate(colors):
            x = 1783 + 64 * a
            rect((x, y + 32, x + 58, y + 88), col, outline="#B7B5AB", width=1)
        txt(2040, y + 60, why, 31, "r", ink, 830)
        txt(2898, y + 60, str(num), 32, "b", accent, 170)
    rule(1990, ink, 4)
    txt(115, 2067, "読み方", 35, "b", accent)
    txt(
        340,
        2067,
        "寸法と素材は所蔵品のもの。像や壁画に描かれた布の材質、建築全体の寸法を示すものではありません。",
        34,
        "r",
        ink,
        2610,
    )
    txt(
        340,
        2132,
        "色は掲載写真から採った暗部・中間・明部の目安です。撮影時の光、背景、経年変化を含みます。",
        34,
        "r",
        ink,
        2620,
    )
    rule(2197)
    txt(
        115,
        2250,
        "個別ページ　 https://www.metmuseum.org/art/collection/search/  の末尾に資料IDを付けます。",
        31,
        "r",
        muted,
    )
    txt(2645, 2250, "確認　2026-12-27", 31, "r", muted)
    return im


if __name__ == "__main__":
    out = ROOT / "preview"
    out.mkdir(exist_ok=True)
    path = out / "visual-refs-v1.zip"
    import io

    buf = io.BytesIO()
    draw().save(buf, "PNG", optimize=True)
    with ZipFile(path, "w", compression=ZIP_DEFLATED) as z:
        z.writestr("first-century.png", buf.getvalue())
    assert path.stat().st_size <= 25_000_000
    print(path.stat().st_size)
