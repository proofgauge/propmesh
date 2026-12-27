# 字の場所を変えずに面の光を変える

Python 3.13、NumPy 2.5.5、opencv-python-headless 5.1.0.95、Pillow 13.0.0 で確認。このディレクトリを作業場所にする。

```sh
python -m pip install numpy opencv-python-headless Pillow
python -m unittest -v
```

## 1枚を処理する

字なしの RGB 画像を scene.png として置く。明るい水の上に載せる例。

```python
import numpy as np
from PIL import Image
import surfaces, strokes

frame = np.asarray(Image.open("scene.png").convert("RGB"))
a, words, heights = strokes.mask(frame.shape, "still water", .55, .746, .087)
out = surfaces.river(frame, a, 1.75)
Image.fromarray(out).save("result.png")
```

全関数とも第1引数は H×W×3 の uint8 sRGB、第2引数は **縦横とも2倍** の単色アルファ（0〜1の配列）、第3引数は秒。出力は元の解像度の新しい RGB 配列。手元の字形も使える。顔や手を保護するにはキーワード引数 `exclude=` に H×W の領域マスクを渡す。文字から2画素以内に非ゼロの場所があれば例外で知らせる。物体検出は行わない。動画では全コマの顔と手の領域を合わせた物を推奨。

|関数|適した入力|変える所|
|--|--|--|
|glass|木などが見える戸外|息の外縁、透明な指跡と2本のしずく|
|river|下半分が水面|視線の角度による反射、波による光の縁|
|dusk / night|夕方 / 夜の暗い空|動く薄雲、静止した雲の切れ目|
|linen / wool|布の面、暗い毛地|細い白糸、太い毛糸と弱い斜光|
|wall / wood|明るい土壁、暗めの板|砂粒、年輪が顔料の下を通る効果|

面が画面の一部しかない時はその範囲を切り出して処理し、面のマスクで戻す。追跡、奥行き処理、露出の自動補正は含まない。中心の固定には入力と字の位置、階調が固定されていることが必要。

## 見本と検査

`preview/word-surfaces-v1.zip` の動画は 640×360、毎秒24コマ、6秒、無音の VP9 入り MP4。対応プレーヤーで開く。PNG の末尾は秒。4種類の動画と8面の静止画がある。静止した素材の2枚は同じ。別の絵で検査するには、表の関数名をファイル名にした8枚の字なし PNG を inputs に用意する。任意で同じ場所に幅640高さ360の glass-exclude.png などを置く。

```sh
python gallery.py inputs results --clips
```

検査では上の画面サイズに合わせてから測る。元画像や文字を変えたら置き場所の再調整が必要。測り方と弱点は「直し方.md」にある。動画を作らない場合は --clips を外す。

## 出どころ

|対象|由来と条件|
|--|--|
|字形|このフォルダで座標を定義。CC0 1.0、FONT-LICENSE.md 参照。収録文字は strokes.PATHS のみ|
|水滴、波、雲、織り目、砂、木目|数式と固定シードの手続き生成。ライブラリの外部画像やフォントは使わない|
|見本の下地|提供されたコード描画の風景、布、机、壁の無記名部分を切り出し。加工見本のみに使用。元データ、台詞、個人の画像は含めない。再配布用素材には含めない|
|明暗の見比べ|[美術館の版画 1991.233](https://www.clevelandart.org/art/1991.233)（収蔵記録 CC0）。比較のみで画像は不使用|
