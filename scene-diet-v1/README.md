# カメラの経路に合わせて GLB を軽くする

固定した場面を、指定したカメラ列と一つの固定方向光で描くための道具。GLB 2.0 を読み、三角形、物体、重複した形、画像を整理した別の GLB を作る。カメラを動かしても途中で詳細度を切り替えない。付属の CPU 描画では影も再利用できる。

[比較画像と動画の ZIP](preview/scene-diet-v1.zip) ・ [5 場面の実測](検査.md) ・ [直し方](直し方.md) ・ [出典と依存関係](出典.md)

枝の [比較一覧](compare) は上段が左から入力、出力。下段が差分と拡大部分。ZIP では各画像を個別に開ける。

## 導入

Linux、Python 3.12、g++ と GNU Make で確認。下のコマンドはこのディレクトリで実行する。GLB の変換だけなら C++ の実行形式の準備は不要。Python のライブラリの導入時に C++ コンパイラを使う。

```sh
python3 -m venv .venv
. .venv/bin/activate
CC=gcc CXX=g++ python -m pip install -r requirements.txt
make check
```

## 自分の場面を変換する

1. 1 場面の静止したメッシュを用意する。テクスチャは GLB に内蔵する。変形、骨、モーフ、圧縮メッシュ、複数シーン、追加の光源は先に分ける。入力は手元の信頼できるデータを使う。
2. 使う全コマを順に並べた JSON を作る。下は 2 コマの例。生成例の input/*.json は 96 コマ。glTF 座標、Y が上、距離の単位は m。eye はカメラの位置、target は注視点、hfov は横画角の度数。真下を向く場合は up を視線と平行にならない方向へ指定する。
3. 新しい出力名を指定し、必要な範囲の物が残ったか比較する。別のカットには必ず元のデータから作り直す。

```json
{
  "width": 960, "height": 540, "fps": 24,
  "near": 0.04, "far": 75,
  "sun": [-1, 1.2, 0.5],
  "shadow": [0, 1, -4, 60],
  "frames": [
    {"eye": [0, 1.55, 5], "target": [0, 1.35, 0], "hfov": 58},
    {"eye": [0.03, 1.55, 5], "target": [0, 1.35, 0], "hfov": 58}
  ]
}
```

sun は物から太陽へ向かうベクトル。shadow の初めの 3 数は影を描く正方形の中心、最後は 1 辺の長さ。見えている床と物が収まるようにする。影を再利用する場合は --bake を付ける。

```sh
python diet.py original.glb path.json output/cut.glb --bake
python profile_cut.py original.glb path.json output/cut.glb --cached --frames 0 1
```

profile_cut.py は元の絵と変換後の絵を PNG にする。--frames を省略すると先頭・中央・末尾。番号は 0 から始まる。--cached を外すと変換後も毎回影を描く。--bake と --cached を両方外せば補助ファイルを使わず比較できる。

|出力|使い道|
|---|---|
|cut.glb|普通の GLB ビューアでも開ける。入力の座標と階層で配置し、同形のノードは同じ mesh を参照する。|
|cut.report.json、cut.items.csv|変換時間、残した理由、詳細度、物体ごとの三角形数、材質別の負荷候補と対策。|
|cut.images.csv、cut.lod.csv|画像の寸法と容量、簡略化した部品の推定誤差。対象のある場合に作る。|
|cut.shadow.npz、cut.bake.csv|--bake で作る影の深度と物ごとの計算時間。CPU 描画で再利用する。GLB の内容、光の向き、範囲、解像度が変わったら再生成する。|
|cut.objects.csv、cut.frames.csv|profile_cut.py による物別とコマ別の実測。影、カメラ、その他を秒で分ける。|

## 見本を一から作る

動画には libx264 付き FFmpeg と ffprobe、GLB 形式検査には Node.js と gltf-validator を使う。作業容量は 3 GB 以上を推奨。

```sh
npm install --no-save gltf-validator@2.0.0-dev.3.10
make all
```

個別には make generate で 5 つの元データとカメラ列、make benchmark で GLB と速度表と比較画像、make movies で広間と海の動画、make validate で両方の GLB 検査、make package で ZIP を作る。全体の検査は CPU で数分かかる。30 秒の判定は各場面の変換から影の計算・保存まで。

## 弱い所（影響の大きい順）

1. この経路と固定した太陽の直射光専用。鏡や屈折、複数の光源、間接光の遮蔽まで保証できない。カメラが変わる場合や反射が重要な場合は元の GLB を保ち、保守的な設定を使う。
2. 速度は付属の CPU 描画で測定。広間は影の再利用で 30% を超えた。標準 GLB だけで測ると、広間で 30% に届かない。影の補助ファイル分だけ保存容量は増える。ほかの描画ソフトでの短縮率は未測定。
3. 細い帆綱、衣服のひだ、床の細かな影には画素単位の差が残る。視野内でも完全に隠れた物は安全側に残すことがある。毛髪と起毛の候補は名前・材質に依存。見本の人物、海、建築は負荷の試験用に簡略化した。
