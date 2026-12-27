"""Standalone local pages. All supplied strings are plain escaped text."""

import html, shutil, unicodedata
from pathlib import Path
from scan import LABEL, STATUS


def safe(text):
    return html.escape(
        "".join("□" if unicodedata.category(c) in ("Cc", "Cf", "Cs") else c for c in str(text))
    )


def clock(sec):
    n = int(sec)
    return f"{n // 60:02d}′{n % 60:02d}″"


CSS = """
@page{size:A4;margin:0}*{box-sizing:border-box}
body{background:#d7dedf;margin:0;color:#192c38;font:9pt/1.48 'Noto Sans CJK JP',sans-serif;font-variant-numeric:tabular-nums;print-color-adjust:exact;-webkit-print-color-adjust:exact}
main{width:210mm;height:296mm;position:relative;background:#fff;margin:auto;padding:12mm 12mm}
header{display:flex;justify-content:space-between;align-items:center;border-top:1.3mm solid #253c4a;padding-top:2.7mm;color:#49606c;letter-spacing:.125em;font-size:8pt}
b{font-weight:700}strong{color:#0a685f}
header b{color:#0c6f69}h1{margin:3.1mm 0 1.1mm;font:700 20pt/1.2 'Noto Serif CJK JP',sans-serif}
p{margin:1.1mm 0 3.5mm;color:#526572}
.cards{display:grid;grid-template-columns:repeat(4,1fr);gap:2mm;margin:3mm 0 4mm}
.card{padding:2.6mm 3.3mm;background:#e8f3ef;border-top:.55mm solid #218170;display:flex;align-items:baseline;gap:2mm}
.card:nth-child(2){background:#fff0e6;border-color:#b8491f}
.card:nth-child(3){background:#f8eeed;border-color:#8f3e46}
.card:nth-child(4){background:#eaf0fb;border-color:#385f97}
.card b{font:600 16pt 'DejaVu Sans'} .card span{font-size:9pt}
.grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:5mm}
.row{border-bottom:.22mm solid #d5dfe2;display:grid;align-items:center;grid-template-columns:16.8mm minmax(0,1fr) 21mm;height:9.81mm}
.row.h{height:7.3mm;background:#213846;color:white;font:500 7.8pt 'Noto Sans CJK JP'}
.row>span{display:block;padding:0 1.55mm;overflow:hidden;white-space:nowrap;text-overflow:ellipsis}
.row span:first-child{font-size:7.5pt}.row .flag{text-align:right;font-size:8pt;font-weight:600}
small{display:block;color:#677683;font-size:7.7pt;line-height:1.35}
.line{font-size:8.7pt;line-height:1.28}
.cell{display:block;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.i0{color:#0d6c60}.i1{color:#9b3b1a}.i2{color:#85394a}.i3{color:#37578c}
footer{position:absolute;bottom:9mm;left:12mm;right:12mm;border-top:.28mm solid #8ea5ad;padding-top:2.2mm;font-size:8pt;color:#45616c}
.script{display:grid;grid-template-columns:23mm 63mm 1fr;align-items:center;height:31.2mm;border-bottom:.28mm solid #ccdbdf}
.script.h{height:7.5mm;background:#213846;color:white;font-size:8pt}
.script>div{padding:0 2.5mm}
.script img{width:100%;display:block;height:21mm;object-fit:contain;background:#101d2c}
.orig{font:19pt/1.45 'DejaVu Sans','Noto Sans CJK JP',sans-serif}
.codes{font:7pt/1.4 'DejaVu Sans Mono';overflow-wrap:anywhere;color:#566570}
.check{font-size:7pt;color:#466170;padding-top:1.3mm}
"""


def detail(q):
    f = q["flags"]
    if "voice" in f and q.get("voice"):
        return "声　" + q["voice"]["text"]
    if "script" in f:
        return "台本　" + q["script"]
    if "passage" in f and "text" not in f:
        return "表　" + q["passage"]
    if q["status"] == "読めない":
        return "要再生"
    if "duration" in f:
        return f"表示 {q['shown']:g} 秒　必要 {q['needed']:g} 秒"
    if "phone" in f:
        return f"高さ {q['phone_px']:g} px"
    if "text" in f:
        v = next((v for v in q["variants"] if v["diff"]), None)
        return "画面　" + (v["text"] if v else q["read"])
    if "extra" in f:
        return q["read"]
    if q.get("voice"):
        return "声　" + q["voice"]["text"]
    if q.get("phone_px") is None:
        return q.get("read", "")
    return f"{q['shown']:g} 秒　／　{q['phone_px']:g} px"


def row(q):
    st = STATUS.index(q["status"])
    order = [
        "missing",
        "unreadable",
        "voice_unknown",
        "contrast",
        "uncertain",
        "overflow",
        "truncated",
        "text",
        "duration",
        "phone",
        "voice",
        "passage",
        "script",
    ]
    f = q["flags"]
    label = next((LABEL[x] for x in order if x in f), LABEL[f[0]] if f else "一致")
    return f"""<div class="row"><span>{safe(q["id"])}<small>{clock(q["start"])}</small></span><span class="line"><span class="cell">{safe(q["expected"] or "表外")}</span><small class="cell">{safe(detail(q))}</small></span><span class="flag i{st}">{label}</span></div>"""


def summary(report, code="01", title="映像と文字の照合", intro=None):
    shown = sorted(report["rows"], key=lambda q: q["status"] == STATUS[0])[:40]
    intro = (
        intro
        or f"映像 {report['seconds']:g} 秒　／　{report['frames']:,} フレーム　／　{report['size'][0]} × {report['size'][1]} px"
    )
    cut = (len(shown) + 1) // 2
    head = '<div class="row h"><span>番号</span><span>指定と検出内容</span><span>判定</span></div>'
    table = (
        '<div class="grid">'
        + "".join(
            "<div>" + head + "".join(row(q) for q in col) + "</div>" for col in [shown[:cut], shown[cut:]]
        )
        + "</div>"
    )
    more = len(report["rows"]) - len(shown)
    footer = (
        "要確認を優先して40件を表示。残り" + str(more) + "件と全文は results.json。"
        if more
        else "二段目は検出内容。時刻は映像の先頭から。読めない行は元の映像を確認する。"
    )
    if code == "01" and "3本" in intro:
        footer = "正しい映像3本での誤検出数を集計。時刻はそれぞれの先頭から。C06 は事前に許可した短縮。"
    if code == "02":
        footer = "表示順は左から右。字の誤りは指定した文字と実際に読めた文字を上下に並べた。"
    return shell(
        code,
        title,
        intro,
        report["counts"],
        table,
        footer
        + "<br>表示の目安は 1 秒 ＋ 0.3 秒 × 語数。高さは縦360 px で換算。音声は指定行を対象とする。",
    )


def shell(code, title, intro, counts, body, foot):
    cards = "".join(f'<div class="card"><b>{counts.get(k, 0)}</b><span>{k}</span></div>' for k in STATUS)
    return f"""<!doctype html><html lang="ja"><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src data:; style-src 'unsafe-inline'">
<title>{safe(title)}</title><style>{CSS}</style>
<main><header><b>画面校正　／　{safe(code)}</b><span>PICTURE &amp; WORDS</span></header>
<h1>{safe(title)}</h1><p>{safe(intro)}</p><div class="cards">{cards}</div>{body}<footer>{foot}</footer></main></html>"""


def proof(report, offset=0):
    names = {"grc": "ギリシャ語", "ell": "ギリシャ語", "heb": "ヘブライ語", "lat": "ラテン語"}
    entries = [q for q in report["rows"] if "manual" in q["flags"]][offset : offset + 6]
    h = '<div class="script h"><div>番号</div><div>原文と符号位置</div><div>実際の映像から切り出した形</div></div>'
    for q in entries:
        ref = q["expected"]
        codes = " ".join("U+%04X" % ord(c) for c in ref)
        img = f'<img alt="実画面" src="{q["crop"]}">' if q["crop"] else "読めない"
        h += f"""<section class="script"><div>{safe(q["id"])}<small>{clock(q["start"])}</small><small>{names[q["lang"]]}</small></div>
        <div><bdi class="orig" dir="auto">{safe(ref)}</bdi><div class="codes">{codes}</div></div>
        <div>{img}<div class="check">□ 一致　　 □ 直す　　 □ 読めない</div></div></section>"""
    return shell(
        "03 · " + str(offset // 6 + 1),
        "原文と字形を見比べる",
        "向き、字の数、アクセントと母音符を確認。ヘブライ語は右から左に読む。",
        report["counts"],
        h,
        "表示順と符号の並びは異なる場合がある。符号位置は原文の論理順。<br>自動で一致にしない。判断できなければ映像の該当時刻で確かめる。",
    )


def print_pages(pages):
    from playwright.sync_api import sync_playwright
    import re

    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=True,
            executable_path=shutil.which("chromium"),
            args=["--disable-dev-shm-usage", "--disable-gpu"],
        )
        page = browser.new_page()
        page.emulate_media(media="print")
        for path, body in pages:
            page.set_content(body)
            page.evaluate("document.fonts.ready")
            page.evaluate("Promise.all([...document.images].map(i=>i.decode()))")
            ok = page.evaluate("""()=>{let m=document.querySelector('main'),f=document.querySelector('footer');
            return m.scrollHeight<=m.clientHeight+2 && f.getBoundingClientRect().top>f.previousElementSibling.getBoundingClientRect().bottom}""")
            if not ok:
                raise ValueError("page too full")
            pdf = page.pdf(
                path=str(path),
                format="A4",
                prefer_css_page_size=True,
                print_background=True,
                display_header_footer=False,
            )
            if len(re.findall(rb"/Type\s*/Page\b", pdf)) != 1:
                raise ValueError("expected one A4 sheet")
        browser.close()
