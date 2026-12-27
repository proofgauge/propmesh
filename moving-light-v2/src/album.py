"""Compare identical time keys and linear-light swatches without external assets."""

import zipfile, re, html
from films import *

LABELS = {
    "dawn": ["草に届く朝日", "地面が一斉に明るくなる", "光の縁が奥から手前へ進む"],
    "moon": ["雲間の月", "地上だけに光が広がる", "雲の縁が光ってから月が現れる"],
    "dusk": ["午後から日没へ", "陰影だけが移る", "空、直射光、日陰も色を変える"],
}


def pair(key):
    title, before, after = LABELS[key]
    title = f'<h2 id="{key}">{title}</h2>'
    tag = f'<div class="pair"><div>左　{before}</div><div>右　{after}</div></div>'
    video = f'<video src="{key}.mp4" controls playsinline preload="none" poster="{key}-00.jpg" aria-label="{before}、{after}"></video>'
    local = []
    for i in STEPS:
        t = f"{i / FPS:.2f} 秒"
        if key == "dusk":
            t += "　" + clock(15 + (END - 15) * i / (N - 1))
        shot = f"{key}-{i:02}.jpg"
        local.append(
            f'<figure><a href="{shot}"><img loading="lazy" src="{shot}" alt="{i} コマ目の比較"></a><figcaption>{t}</figcaption></figure>'
        )
    return title + tag + video + '<div class="strip">' + "".join(local) + "</div>"


def swatch(triple):
    hexcode = "#" + "".join("%02x" % n for n in display(np.array(triple)))
    alt = ",".join(f"{x:.3f}" for x in triple)
    return f'<td style="background:{hexcode}" title="{alt}" aria-label="{alt}"></td>'


def chart():
    cols = "<th>下</th><th>中</th><th>上</th><th>直射</th><th>日陰</th>"
    head = (
        '<tr><th>地方平均時</th><th colspan="5">単一散乱の計算</th><th colspan="5">映像の色</th></tr><tr><th>時分秒</th>'
        + cols
        + cols
        + "</tr>"
    )

    def load(file):
        with file.open() as fp:
            return list(csv.reader(fp))[1:]

    rows = []
    for ref, p in zip(load(NUM / "integral.csv"), load(NUM / "evening.csv")):
        assert p[0] == ref[0]
        item = "<tr><th>" + p[0] + "</th>"
        for row in (ref, p):
            item += "".join(
                swatch(rgb) for rgb in np.array(row[3:-1], float).reshape(5, 3)
            )
        rows.append(item + "</tr>")
    assert len(rows) == len(HOURS)
    return '<div class="scroll"><table>' + head + "".join(rows) + "</table></div>"


def page():
    body = """<!doctype html><html lang="ja">
 <meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
 <title>空と影の移り変わり</title><style>
 :root{background:#131923;color:#f3eee3;font:16px/1.7 system-ui,sans-serif}
 body{max-width:1300px;margin:auto;padding:2em 4vw 7em}
 nav,header{display:flex;align-items:center;gap:1.2em;justify-content:space-between;flex-wrap:wrap}
 h1,h2{font-weight:400;letter-spacing:.12em;font-family:serif}h2{margin:2em 0 .3em;border-top:1px solid #435163;padding-top:1em}
 a{color:#ffdca2}p{color:#c5cfd7}.pair{display:flex;text-align:center;font-size:.98em;color:#d2dae6;margin:.6em 0}
 .pair div{width:50%}img,video{display:block;width:100%;height:auto}figure{margin:0}
 .strip{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(360px,100%),1fr));gap:1em;margin-top:1.5em}
 figcaption,th{font-variant-numeric:tabular-nums;font-size:.9em;font-weight:400;line-height:2.2}
 table{width:100%;border-spacing:2px;min-width:680px}td{width:8%}tr>:nth-child(7){border-left:6px solid #131923}
 .scroll{overflow-x:auto}
 </style>
 <header><h1>空と影の移り変わり</h1><nav>
 <a href="#dawn">朝の草地</a><a href="#moon">雲と月</a><a href="#dusk">夕空</a><a href="#table">色表</a></nav></header>
 <p>各5秒、毎秒12コマ。左は従来の動き方を同じ場面に適用した比較例、右は改良版。下の静止画を押すと大きく表示できます。</p>"""
    body += "".join(pair(k) for k in TRACKS)
    body += """<h2 id="table">日没までの色</h2>
 <p>左は球殻大気の計算例、右は画面用の調整。空の3段は仰角約1°、12.5°、28.7°。直射は白い面を光に向けた時、日陰は空から受ける光の目安です。色見本にポインターを置くと線形 RGB 値が出ます。</p>"""
    body += chart()
    body += '<p><a href="integral.csv">単一散乱の数値</a>　<a href="evening.csv">映像の数値</a>　<a href="speed.csv">速度</a>　<a href="sources.md">出典</a></p></html>'
    return body


def pack():
    files = {
        "index.html": page().encode("utf-8"),
        "LICENSE": (ROOT / "LICENSE").read_bytes(),
        "sources.md": (ROOT / "出典.md").read_bytes(),
    }
    for key in TRACKS:
        for item in [key + ".mp4"] + [f"{key}-{i:02}.jpg" for i in STEPS]:
            files[item] = (OUT / item).read_bytes()
            if item.endswith(".jpg"):
                with Image.open(OUT / item) as im:
                    assert im.size == (W * 2, H)
                    im.verify()
    for key in ["integral", "evening", "speed", "flashes", "rolling"]:
        files[key + ".csv"] = (NUM / (key + ".csv")).read_bytes()
    assert all(
        key in files or key.startswith("#")
        for key in re.findall(r'(?:href|src|poster)="([^"]+)"', page())
    )
    path = ROOT / "preview/moving-light-v2.zip"
    path.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(path, "w") as f:
        for k, v in sorted(files.items()):
            f.writestr(zipfile.ZipInfo(k), v, compress_type=zipfile.ZIP_DEFLATED)
    with zipfile.ZipFile(path) as f:
        assert f.testzip() is None and all(f.read(k) == v for k, v in files.items())
    assert path.stat().st_size < 25000000
    print(len(files), path.stat().st_size)


if __name__ == "__main__":
    pack()
