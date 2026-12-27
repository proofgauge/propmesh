# 暗い部屋の光とほこり

窓からの光は、光の通り道の奥に暗い面が多い時だけ足す。灯の周りでは、暗い部屋に限って芯から1 m以内の空気に光を足す。カメラの距離画像で遮り、顔と文字の指定部分、明るい壁、光の通らない所は変えない。室名の指定は不要。

## 最初の実行

Python 3.12とNumPy 2.3.5で確認。合成と試験にはこの二つだけを使い、通信しない。コンパイルも不要。このフォルダで実行する。

```sh
python -m unittest test_air
python apply.py room.json plate.npz result.npy --time 2.4 --strength 0.74
```

2行目の入力は使用する画面に合わせて用意する。出力は線形 RGB。PNG に書き出す時だけ Pillow が要る。太陽側の距離がある場合は `--sunmap sun.npz`、粒を止める場合は `--no-dust` を加える。strength は0〜1。0で元の画像を保つ。

設定例を次に示す。単位 m、上は Z。eye はカメラ、look は注視点、lens は幅36 mmの撮像面での焦点距離 mm。bounds は室内の最小XYZと最大XYZ。sun は太陽を向く方向。apertures は枠の内側に沿う凸多角形のリスト。灯だけなら sun と apertures を省ける。

```json
{"eye":[0,-2,1],"look":[0,1,1],"lens":30,"bounds":[-3,-3,0,3,3,3],
 "sun":[-0.75,1,0.45],"apertures":[[[-1,2,1.06],[-0.51,2,1.06],[-0.51,2,1.7],[-1,2,1.7]]],
 "lamps":[{"point":[0.5,0.75,1],"radius":0.85,"color":[1,0.47,0.2]}],"seed":72}
```

- plate.npz の rgb は高さ×幅×3の線形 RGB、z は同じ縦横で視点から最初の面までの距離。ともに float32。空には十分遠い正の有限値。深度が前方軸に沿う距離の場合は、各画素の視線方向と前方軸の内積で割る。任意の整数画像 ids は通常0、顔1、文字2。
- 空間の遮りを追加する sun.npz は v1 と同じ frame、depth。開口に対して太陽側から最初に当たる距離を sunmap.py で記録する。省くと視点と窓の形だけで判定する。
- apply は追加の有無。support は光が通り奥に室内の面がある画素数。fraction はそのうち線形輝度が画面全体の中央値より低い割合。0.5以下なら筋は出さず、それを超えると滑らかに強くする。中央値0.088以上で筋を消し、0.048以上で灯の効果を消す。明るさ0.115以上の面には加えない。照明と露出を変える時はこの基準も確認する。

固定画面では最初の一回で光の通り道と判定を記録する。手元の v1 の設定、距離と色も使える。床全面のもやは足さない。設定ファイルと入力の場所を明示して読む。

```python
from air import load, envelope
air, rgb = load("room.json", "plate.npz")
plate = air.prepare(rgb)
print(plate.stats)
lights = envelope(air, 0, 24, 192)
for i, tint in enumerate(lights):
    image = plate.frame(i / 24, tint=tint)
```

## 見比べた結果

[比較表](comparison.csv) の before と after の画像は同名の先頭語で対応する。静止画は横960。別添の見本では index.html を最初に開くと、暗い5室を名前を伏せ、順と左右を変えて提示する。人を替える時は「次の方へ」。集計は画面を閉じると消える。

| 画面 | 結果 | 光の通り道の奥で暗い割合 |
|---|---|---|
| desk 窓に向いた机 | 追加なし | 11.0% |
| dome 丸天井の広間 | 追加なし | 32.9% |
| morning 朝の窓 | 追加なし | 22.7% |
| supper 夜の食卓 | 灯 | 窓なし |
| letter 手紙の部屋 | 灯 | 窓なし |
| predawn 明け方の家 | 青い筋 | 86.8% |
| barn 納屋 | 桟で分かれる筋 | 67.9% |
| steps 石段 | 柱で遮られる筋 | 62.2% |

全8画面で光の範囲外の変化は最大0/255。明るい3画面は全面で差が0。窓のある部屋と広間は既存の形を読み込んで撮り直した。5つの暗い部屋は比較用に作成した。

[動画の検査](movies.csv) は各8秒、毎秒24コマ。元の RGB と復号後の両方で、8コマ以内の明暗と赤の反転、画面・領域の輝度変化を計測。点滅と急変は各0。暗い部屋での比較は [食卓](supper-time.csv) が1.0306倍、[石段](steps-time.csv) が1.0261倍。固定した室内を1枚描く実測時間に、太陽側の深度、初期化、粒の前後計算と192コマ分の合成時間を加えた比率 fixed_ratio。色変換、出力の保存、動画圧縮は除外。rerender_estimate は元の室内を毎回描く場合の参考計算。

[カメラ移動](move.csv) は石段の視点をずらした10コマを個別に描いた別試験。横384で24サンプル、最初の準備用1コマを除外。光の処理を足した比率は1コマ最大1.0163倍、太陽側の深度作成を含む全体で1.0210倍。速度は入力と実行環境に依存する。

## 見本の再生成

空のバックグラウンドプロセスで Blender 4.3.2 を使う。明るい3画面を作る場合のみ、[出典](SOURCES.md)の constantinople フォルダを同名でこのフォルダの中に置く。暗い5画面だけなら2行目から実行し、films.py の引数は `supper steps` にする。Pillow 13、FFmpeg 7.1とffprobe、libx264を使用。計測用データと画像を work に生成する。Linuxで約1 GBの空き領域を見込む。実測値は同名の表を確認する。

```sh
blender -b -t 4 --factory-startup --python-exit-code 1 -P plates.py -- constantinople work/plates 960 24 desk dome morning
blender -b -t 4 --factory-startup --python-exit-code 1 -P plates.py -- constantinople work/plates 960 36 supper letter predawn barn steps
OPENBLAS_NUM_THREADS=1 python films.py supper steps stills
python inspect_film.py
OPENBLAS_NUM_THREADS=1 blender -b -t 4 --factory-startup --python-exit-code 1 -P benchmark.py
```

## 弱い所

1. 初見で8割の人が追加した方を選ぶかは未測定。暗い画面では、特に納屋の弱い筋が見えにくい。
2. 明るさがしきい値の近くにあると、動くカメラで判定が変わる場合がある。8秒の検査は固定画面の2例。
3. 灯は半径内での単一散乱の近似。灯から家具の裏への回り込みは計算しない。窓の筋は奥に室内の面がある所に限る。

[直し方](直し方.md) ・ [出典](SOURCES.md) ・ [利用条件](LICENSE)
