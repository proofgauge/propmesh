"""Rebuild ten reference sheets. Requires the editions downloaded by verify.py."""

from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

import qrcode
import zxingcpp
from PIL import Image, ImageDraw, ImageFont

import verify

PICKS = [
    "tri-18",
    "res-12",
    "pas-17",
    "canon-30",
    "pray-05",
    "mart-04",
    "nat-03",
    "nic-13",
    "death-10",
    "mercy-33",
]
OUT = verify.HOME / "preview"
W, H = 1680, 1070
EN = Path("/usr/share/fonts/truetype/liberation")
JP = Path("/usr/share/fonts/opentype/noto")
ink = "#162e33"
note = "#356165"
red = "#953e27"
brass = "#af8855"
paper = "#fbf8ef"


def face(key, px):
    p = {
        "ser": EN / "LiberationSerif-Regular.ttf",
        "it": EN / "LiberationSerif-Italic.ttf",
        "label": EN / "LiberationMono-Regular.ttf",
        "title": JP / "NotoSerifCJK-Bold.ttc",
        "ja": JP / "NotoSansCJK-Regular.ttc",
        "bold": JP / "NotoSansCJK-Bold.ttc",
    }[key]
    return ImageFont.truetype(str(p), px, index=0)


def wrap(s, ft, width, ja=False):
    out = []
    line = ""
    for item in s if ja else s.split(" "):
        test = line + ("" if ja or not line else " ") + item
        if ft.getlength(test) > width:
            if item in "、。）」":
                line += item
                item = ""
            out.append(line)
            line = item
        else:
            line = test
    if line:
        out.append(line)
    return out


def draw_sheet(i, r):
    im = Image.new("RGB", (W, H), paper)
    d = ImageDraw.Draw(im)

    def label(x, y, s, key, px, fill=ink, right=False):
        ft = face(key, px)
        anchor = "rs" if right else "ls"
        a, b, c, e = d.textbbox((x, y), s, font=ft, anchor=anchor)
        verify.require(min(a, b) >= 0 and c < W and e < H, "overflow " + s)
        d.text((x, y), s, font=ft, anchor=anchor, fill=fill)

    def rule(y):
        d.line((90, y, W - 90, y), fill=brass, width=2)

    d.rectangle((0, 0, 24, H), fill=ink)
    label(90, 93, "古い教会の文献から", "bold", 28, note)
    label(W - 90, 93, f"ENGLISH TEXT    /    {i:02d}   of   10", "label", 26, red, True)
    rule(127)
    label(90, 235, r["topic"], "title", 75)
    label(
        W - 90,
        222,
        r["id"].upper() + f"    {int(r['words']):02d} WORDS",
        "label",
        26,
        note,
        True,
    )
    pause = {
        "tri-18": ["Father,", "the Son"],
        "canon-30": ["salvation,"],
        "mart-04": ["in us,", "houses of prayer"],
        "nic-13": ["took place,", "the words"],
        "death-10": ["funeral,", "obsequies,"],
        "mercy-33": ["things,", "your words,"],
    }
    s = r["english"]
    for word in pause.get(r["id"], []):
        s = s.replace(word + " ", word + "\n", 1)
    lines = s.splitlines()
    for size in range(66, 46, -1):
        if max(face("ser", size).getlength(l) for l in lines) <= 1360:
            break
    else:
        lines = wrap(r["english"], face("ser", 60), 1310)
        size = 60
    verify.require(
        " ".join(lines) == r["english"] and len(lines) <= 3, "check line breaks"
    )
    label(87, 407 + (2 - len(lines)) * 41, "“", "ser", 147, red)
    for j, line in enumerate(lines):
        label(180, 401 + (2 - len(lines)) * 41 + j * 82, line, "ser", size)
    d.rectangle((94, 598, 100, 703), fill=red)
    label(138, 616, "前後の文脈", "bold", 25, red)
    lines = wrap(r["context_ja"], face("ja", 35), 1405, True)
    verify.require(len(lines) <= 2, "long context")
    for j, line in enumerate(lines):
        label(135, 679 + 48 * j, line, "ja", 35)
    rule(781)
    label(94, 855, r["book"] + "    /    " + r["chapter"], "it", 43)
    label(
        94,
        917,
        f"著者 {r['author']}    {r['date_ce']} 年      英訳 {r['translator']}    {r['edition']}    {r['edition_year']} 年版",
        "ja",
        28,
    )
    label(
        94,
        989,
        r["url"] + "    P" + str(r["paragraph"]) + "   " + r["start"] + "–" + r["end"],
        "label",
        26,
        note,
    )
    qr = qrcode.QRCode(
        box_size=5, border=4, error_correction=qrcode.constants.ERROR_CORRECT_M
    )
    qr.add_data(r["url"])
    qr.make(fit=True)
    code = qr.make_image(fill_color=ink, back_color=paper).convert("RGB")
    verify.require(code.width < 255, "qr too wide")
    im.paste(code, (W - code.width - 75, 806))
    verify.require(zxingcpp.read_barcode(im).text == r["url"], "qr mismatch")
    return im


def main():
    verify.OFFLINE = True
    verify.validate()
    rows = verify.index(verify.read("quotes"), "id")
    verify.require([rows[k]["topic"] for k in PICKS] == verify.TOPICS, "topic order")
    OUT.mkdir(exist_ok=True)
    f = OUT / "fathers-quotes-v1.zip"
    with ZipFile(f, "w", compression=ZIP_DEFLATED) as z:
        for i, k in enumerate(PICKS, 1):
            item = verify.HOME / "work" / (f"{i:02d}-" + k + ".png")
            draw_sheet(i, rows[k]).save(item, optimize=True)
            z.write(item, item.name)
    with ZipFile(f) as z:
        verify.require(
            len(z.namelist()) == 10
            and z.testzip() is None
            and f.stat().st_size < 25000000,
            "zip",
        )
    print(f.name, f.stat().st_size)


if __name__ == "__main__":
    main()
