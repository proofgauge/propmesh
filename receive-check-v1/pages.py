"""Self-contained, non-scripted A4 sheets. No input paths or answers on the blind copy."""

from html import escape
import json, base64, unicodedata

messages = {
    "LINK": "リンクまたは特殊ファイル",
    "NAME": "名前の文字や拡張子",
    "SIZE": "保存サイズ超過",
    "CHANGE": "読み取り中に変化",
    "LIMIT": "読める件数・量を超過",
    "BINARY": "実行形式の先頭データ",
    "OPAQUE": "内容を確認できない形式",
    "ARCHIVE": "圧縮ファイルの経路か形式",
    "EMPTY": "対象ファイルなし",
    "NETWORK": "外部通信の候補",
    "LAUNCH": "別プログラム起動の候補",
    "WRITE": "領域外への書き込み候補",
    "VARIABLE_WRITE": "書き込み先が未確定",
    "SYNTAX": "構文を読めない",
    "HIDDEN": "隠し文字・動的評価の候補",
    "SOURCE": "出典または許可の記載なし",
    "LICENSE": "許可が CC0 の範囲外",
    "GENERATOR": "生成元コードが見つからない",
    "MATERIAL": "素材名が空欄",
    "SOLID": "閉じた立体を確認できない",
    "SPAN": "寸法の範囲外",
    "MASS": "質量の範囲外",
    "MASS_NA": "質量を計算できない",
    "SCALE": "指定寸法と不一致",
    "SINK": "床への沈み込み",
    "FLOAT": "床からの浮き",
    "OVERLAP": "部品どうしの体積が重なる",
    "STOP": "連続して動かない区間",
    "JUMP": "点の急な移動",
    "FLASH": "明るさの急変",
    "SLIP": "接地中の足のずれ",
    "SUPPORT": "接地情報の不足",
    "LUMA": "明るさの記録なし",
    "PAIR": "画像または撮影条件の不一致",
    "UNSUPPORTED": "未対応形式",
    "FORMAT": "形式が読めない",
    "MISSING": "指定された部品がない",
    "DEP": "依存機能が利用できない",
}
shape = {"MATERIAL", "SOLID", "SPAN", "MASS", "MASS_NA", "SCALE", "SINK", "FLOAT", "OVERLAP"}
motion = {"STOP", "JUMP", "FLASH", "SLIP", "SUPPORT", "LUMA"}
source = {"SOURCE", "LICENSE", "GENERATOR"}
security = set(messages) - shape - motion - source - {"PAIR"}


def safe(v, limit=64):
    text = "".join("□" if unicodedata.category(c) in ("Cc", "Cf", "Cs") else c for c in str(v))
    return escape(text if len(text) <= limit else text[: limit - 1] + "…")


def shell(body, landscape=False):
    w, h = (297, 210) if landscape else (210, 297)
    return f"""<!doctype html><html lang="ja"><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; img-src data:">
<title>受取検査</title>
<style>
@page{{size:{w}mm {h}mm;margin:0}}
*{{box-sizing:border-box}}body{{background:#dce2e2;color:#182e34;margin:0;font:10pt/1.4 'Noto Sans CJK JP','Yu Gothic',sans-serif;font-variant-numeric:tabular-nums;print-color-adjust:exact;-webkit-print-color-adjust:exact}}
main{{background:#fff;width:{w}mm;min-height:{h - 0.5}mm;margin:auto;padding:11mm 14mm;position:relative}}
header,footer,.line,.pair,.labels{{display:flex;justify-content:space-between;align-items:center;gap:6mm}}
header{{border-top:1.6mm solid #193e42;padding:3mm 0;font-size:9pt;font-weight:600;letter-spacing:.07em}}
header span,footer,.sub{{color:#476369;font-size:8.8pt}}
h1{{font-size:23pt;font-weight:700;letter-spacing:.02em;margin:2mm 0 3mm}}
h2{{font-size:12pt;margin:6mm 0 2.5mm}}
p{{margin:2mm 0 3.5mm}}b{{font-weight:600}}
.pass,.stop{{display:inline-block;padding:1.7mm 4mm;background:#e0f0eb;color:#135647;font-weight:700}}
.stop{{background:#fae7dc;color:#943811}}
.metrics{{background:#edf2f1;display:grid;grid-template-columns:repeat(4,1fr);padding:4mm;margin:2mm 0 4mm}}
.metrics div{{padding:0 2.3mm;border-left:.45mm solid #95b1ad;font-size:8.5pt}}
strong{{display:block;font-size:15pt;letter-spacing:.01em;margin-top:1.4mm}}
table{{border-collapse:collapse;width:100%;table-layout:fixed;font-size:9pt}}
td,th{{padding:1.7mm 2.4mm;text-align:right;border-bottom:.2mm solid #cdd9d8;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}}
th{{background:#204547;color:#fff;font-weight:500}}
td:first-child,th:first-child{{text-align:left;width:27%}}td:last-child,th:last-child{{width:14%}}
tr:nth-child(odd) td{{background:#f6f8f7}}
.alert{{color:#963510;font-weight:700}}
.item{{display:flex;gap:4mm;padding:2mm 0;border-bottom:.2mm solid #d3dcda;font-size:9pt}}
.item b{{width:71mm;flex-shrink:0}}.item span{{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}}
aside{{border-left:1.1mm solid #ad582a;padding:1.6mm 3mm;font-size:9pt;line-height:1.65;background:#f8f4ef}}
footer{{position:absolute;bottom:9mm;left:14mm;right:14mm;border-top:.3mm solid #9badaa;padding-top:2mm}}
.pair{{align-items:start}}figure{{margin:0;flex:1;min-width:0}}
figcaption{{font-size:14pt;letter-spacing:.05em;margin:0 0 1mm;line-height:1.1;font-weight:700}}
img{{display:block;width:100%;height:94mm;object-fit:contain;background:#f3f3ef}}
.vote{{font-size:12pt;padding:4mm 0 3mm;font-weight:500;border-bottom:.25mm solid #b2c1be}}
.note{{height:13mm;border-bottom:.25mm solid #b2c1be;padding-top:3mm;color:#506566}}
@media print{{body{{background:#fff}}}}
</style><main>{body}</main></html>"""


def head(code, kind):
    return f"<header>部品検査　／　{kind}<span>照合番号　{safe(code)}</span></header>"


def foot(msg):
    return f"<footer>{msg}<span>1　/　1</span></footer>"


def summary(r):
    body = head(r["ticket"], "受取記録")
    if r.get("fatal"):
        return shell(
            body
            + '<h1>検査を完了できませんでした</h1><p class="stop">保留</p><p>'
            + safe(r.get("fatal"))
            + "</p><aside>時間、入力の大きさ、実行環境の順に確認してください。未検査の項目があります。</aside>"
        )
    a, b = r["current"], r["new"]
    f = b["findings"]
    ok = r["ok"]
    tags = {row[0] for row in f}
    state = '<span class="pass">通過</span>' if ok else '<span class="stop">要確認</span>'
    body += f'<div class="line"><h1>受け取りの判定</h1>{state}</div>'
    cols = [
        ("検査ファイル", f"{b['files']:,}"),
        ("素材・材質", b["assets"]),
        ("検出箇所", len(f)),
        ("処理時間", f"{r['seconds']:.2f} 秒"),
    ]
    body += (
        '<div class="metrics">'
        + "".join(f"<div>{label}<strong>{num}</strong></div>" for label, num in cols)
        + "</div>"
    )
    body += (
        "<table><thead><tr><th>測定項目</th><th>現行</th><th>納品</th><th>判定</th></tr></thead><tbody>"
    )

    def status(keys):
        return '<span class="alert">保留</span>' if keys & tags else "通過"

    def row(label, fn, keys, required=None):
        x, y = fn(a), fn(b)
        result = status(keys) if not required or b[required] or keys & tags else "対象外"
        if result == "通過" and y == "—":
            result = "未測定"
        return f"<tr><td>{label}</td><td>{safe(x)}</td><td>{safe(y)}</td><td>{result}</td></tr>"

    def count(keys):
        return lambda m: str(sum(k in keys for k, *_ in m["findings"])) + " 件"

    def total(name, key, fmt=","):
        def read(m):
            data = [d.get(key) for d in m[name]]
            return "—" if not data or None in data else format(sum(data), fmt)

        return read

    def dim(m):
        if not m["meshes"]:
            return "—"
        return " × ".join(f"{1000 * v:.3g}" for v in max(m["meshes"], key=lambda t: t["faces"])["size_m"])

    def distance(m):
        return (
            format(max([d["bottom_m"] for d in m["meshes"]], key=abs) * 1000, ".3f")
            if m["meshes"]
            else "—"
        )

    body += row("静的検査の指摘", count(security), security)
    body += row("出典・許可の指摘", count(source), source)
    body += row("全体容量　MB", lambda m: f"{m['bytes'] / 1e6:,.3f}", {"SIZE", "LIMIT"})
    body += row("主形状　mm", dim, {"SCALE", "SPAN"}, "meshes")
    body += row("三角形　枚", total("meshes", "faces"), {"LIMIT", "SOLID", "MATERIAL"}, "meshes")
    body += row("推定質量　kg", total("meshes", "kg", ",.4f"), {"MASS", "MASS_NA"}, "meshes")
    body += row("床との差　mm", distance, {"FLOAT", "SINK"}, "meshes")
    body += row(
        "重なり　箇所",
        lambda m: sum(len(v["overlaps"]) for v in m["meshes"]) if m["meshes"] else "—",
        {"OVERLAP", "SOLID"},
        "meshes",
    )
    for label, key, codes in [
        ("足滑り　区間", "slips", {"SLIP", "SUPPORT"}),
        ("飛び　コマ", "jumps", {"JUMP"}),
        ("明るさ急変　コマ", "flashes", {"FLASH", "LUMA"}),
        ("停止　区間", "stops", {"STOP"}),
    ]:
        body += row(label, total("motion", key), codes, "motion")
    body += '</tbody></table><p class="sub">主形状は最多面のモデル。質量は密度と閉じた体積から推定。— は計測値なし。</p>'
    body += "<h2>目で確かめる所</h2>"
    for code, name, detail in f[:4]:
        if detail:
            if code in ("FLOAT", "SINK"):
                detail = f"{float(detail) * 1000:.2f} mm"
            if code in ("STOP", "JUMP", "FLASH", "SLIP"):
                detail = "コマ " + detail
            if code in ("HIDDEN", "NETWORK", "LAUNCH", "VARIABLE_WRITE", "WRITE", "SYNTAX"):
                detail = "行 " + detail
        body += f'<div class="item"><b>{messages.get(code, "要確認")}</b><span>{safe(name)}　{safe(detail, 22)}</span></div>'
    if not f:
        body += "<p>自動検査で停止項目はありません。輪郭、接地する縁、光の下の材質感を左右で見比べてください。</p>"
    if len(f) > 4:
        body += f'<p class="sub">ほか {len(f) - 4} 件。詳細は report.json に収録。</p>'
    note = {
        "matched": "申告されたカメラと照明は一致。比較票を使用できます。",
        "unconfirmed": "撮影条件の記録がありません。比較前に確認してください。",
        "absent": "比較画像の指定なし。",
    }.get(r["pair"], "画像か撮影条件がそろわず、比較票の発行を保留しました。")
    body += f"<aside>{note}<br>現行側の指摘は {len(a['findings'])} 件。判定には納品側の検出結果を使います。</aside>"
    if len(f) <= 1:
        body += '<h2>確認者のメモ</h2><div class="note">□　採用　　　□　再確認　　　□　修正して再検査</div><div class="note"></div>'
    return shell(body + foot("納品コードは未実行　／　隔離したデータ検査"))


def output(out, r, which):
    images = r.pop("images", [])
    (out / "report.json").write_text(json.dumps(r, ensure_ascii=True, indent=2) + "\n")
    (out / "summary.html").write_text(summary(r))
    if len(images) != 2:
        return
    labels = ["A", "B"]
    note = "撮影条件の記録は一致" if r["pair"] == "matched" else "撮影条件は要確認"
    body = head(r["ticket"], "比較票")
    body += (
        '<div class="line"><h1>どちらが自然に見えますか</h1><span class="sub">'
        + note
        + '</span></div><div class="pair">'
    )
    for side in (0, 1):
        raw = base64.b64encode(base64.b64decode(images[side ^ which], validate=True)).decode("ascii")
        body += f'<figure><figcaption>{labels[side]}</figcaption><img alt="{labels[side]}" src="data:image/png;base64,{raw}"></figure>'
    body += '</div><div class="vote">□　A　　　　□　B　　　　□　差がわからない　　　　□　どちらにも気になる所がある</div>'
    body += '<div class="note">理由　　形や素材、光と影など、判断に使った箇所を書いてください。</div>'
    (out / "sheet.html").write_text(shell(body + foot("内訳は記入後に別紙で照合してください。"), True))
    key = head(r["ticket"], "照合用・別紙") + "<h1>比較票の内訳</h1>"
    key += f'<div class="metrics"><div>納品<strong>{labels[which]}</strong></div><div>現行<strong>{labels[1 - which]}</strong></div></div>'
    key += "<p>比較票と照合番号が同じことを確認してください。回答前の閲覧や、別の番号への流用は避けてください。</p>"
    key += "<h2>回答の集計欄</h2><p>選択された側に印を付け、自然に見えると判断した理由を記録します。自動検査と見た目の評価を別々に残してください。</p>"
    key += (
        "<table><tr><th>選択</th><th>納品</th><th>現行</th><th>同等</th></tr>"
        + "".join(f"<tr><td>回答 {j}</td><td>□</td><td>□</td><td>□</td></tr>" for j in range(1, 7))
        + "</table>"
    )
    key += "<h2>両方に気になる点があった回答と、その理由</h2>" + '<div class="note"></div>' * 5
    (out / "answer.html").write_text(shell(key + foot("確認者用　／　比較票とは別に保管")))
