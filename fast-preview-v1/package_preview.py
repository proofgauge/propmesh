"""Package local playback, side-by-side comparisons and measurements."""

import json
import re
import shutil
import zipfile
from pathlib import Path

from PIL import Image

root = Path("preview")
root.mkdir(exist_ok=True)
out = root / "fast-preview-v1.zip"
checks = Path("tests")
checks.mkdir(exist_ok=True)
for name in ["minute/one", "long/full", "audio", "timing"]:
    p = Path(f"out/{name}.json")
    shutil.copyfile(p, checks / p.name)
tests = json.loads(Path("tests/audio.json").read_text())
assert tests["long"]["frames"] == 3600 and tests["minute"]["frames"] == 720
html = """<!doctype html>
<html lang="ja"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>下見と検査画像</title>
<style>body{margin:3em auto;width:94%;max-width:1292px;background:#171a1c;color:#eae7e2;font:16px/1.8 sans-serif}
nav,a{color:#f1bf87}nav a{margin-right:1.4em} h1,h2{font-weight:500}h2{margin:2em 0 .4em}
video,img{width:100%;display:block;margin:.6em auto 1.7em}video{max-width:780px}p{max-width:55em}
summary{cursor:pointer;color:#f1bf87}figcaption{margin:0 0 .6em}figure{margin:1em 0}</style>
<nav><a href="#minute">動画</a><a href="#pairs">10組の比較</a><a href="#pass">検査画像</a><a href="#check">校正</a></nav>
<h1>CPUで描いた下見</h1>
<p id="minute">60秒、12 fps。各カットの開始から0.65秒後に、同期確認用の短い合成母音が入ります。</p>
<video controls playsinline preload="metadata" src="one.mp4"></video>
<h2 id="pairs">同じ場所・同じカメラで比べる</h2>
<p>左が下見、右が Blender Cycles。最初の静止姿勢で、人物の位置と影が伸びる向きを比較します。</p>
"""
with zipfile.ZipFile(out, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=5) as z:
    z.write("out/minute/one.mp4", "one.mp4")
    for d in ["comparison", "tests"]:
        for f in sorted(Path(d).glob("*")):
            if f.suffix in [".jpg", ".json"]:
                z.write(f)
    for f in ["README.md", "計測.md", "直し方.md", "弱い所.md", "SOURCES.md"]:
        z.write(f)
    for j, title in enumerate(
        [
            "回廊",
            "門",
            "色窓",
            "路地",
            "石の中庭",
            "広場",
            "身廊",
            "礼拝堂",
            "巻き上げ機",
            "扉の前",
        ],
        1,
    ):
        html += f'<figure><figcaption>{j:02}　{title}</figcaption><img src="comparison/{j:02}.jpg" alt="{title}の比較" loading="lazy"></figure>'
    html += '<h2 id="pass">検査画像</h2><p>上段は色、深さ、物の番号。下段は人物の番号、移動の方向、直射光です。移動の向きは色相、量は明るさで表します。暗い部分はほとんど動いていません。</p>'
    for j in [1, 5, 6]:
        f = Path(f"out/minute/passes{j:02}.png")
        z.write(f, f.name)
        html += f'<img src="{f.name}" loading="lazy" alt="検査画像 {j:02}">'
    html += (
        '<h2 id="check">影と投影位置の校正</h2><details><summary>10方向の校正結果を表示</summary>'
    )
    for j in range(1, 11):
        html += f'<img src="comparison/target{j:02}.jpg" alt="校正 {j:02}" loading="lazy">'
    html += '</details><p><a href="弱い所.md">残っている弱点</a>　<a href="計測.md">計測結果</a></p></html>'
    z.writestr("index.html", html)
with zipfile.ZipFile(out) as z:
    assert z.testzip() is None
    for name in re.findall(r'(?:href|src)="([^"#]+)"', html):
        assert name in z.namelist()
    for name in z.namelist():
        if name.endswith((".png", ".jpg")):
            with z.open(name) as f:
                Image.open(f).verify()
assert out.stat().st_size < 25_000_000
print(out, out.stat().st_size)
