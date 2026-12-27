# Cycles 素材と表面マップ

56 種の名前、別名、引数は [初版](https://github.com/proofgauge/propmesh/tree/828c89afa8c4510e860028bae899ef458bc73e91/materials) を継承。第 2 版では、摩耗に使う面の選択、木口や手加工した金属の凹凸、泥から小石の立ち上がり、石板の組み合わせ、革の曲げと切り口を変更した。外部画像を必要としない。

[結果](RESULTS.md) ・ [直し方](直し方.md) ・ [出典と条件](SOURCES.md) ・ [原寸と名前](materials/library.py)

## 最初の一枚

このディレクトリを作業場所にする。Python 3.11 以降と NumPy で使える。出力先に同じ名前のファイルがあると更新する。

```sh
python -m pip install numpy pillow pytest
python -c "from materials import bake; bake('oak', 'out/oak', resolution=2048, age=.35, seed=17)"
python -m pytest -q test_materials.py
```

`color.png` は sRGB、`height.png` は 16 bit。`normal.png` は接空間 +Y。`roughness.png`、`metallic.png` と高さ、法線は色変換なしで読む。法線と高さは片方だけ使う。`surface.png` の RGB は順に粗さ、金属度、高さ。末尾の `_1` と `_2` は面積積分した遠距離用。`tile.json` は 1 周期と凹凸の高さを m で記録する。平面に焼いた画像に、形状の角、曲率、切断面、インスタンスごとの違いは入らない。

## Blender で使う

Blender 4.3.2 の Cycles で確認。レンダリングには Blender 同梱の Python と NumPy を使う。新しいセッションを開き、ファイルをこのディレクトリに保存する。1 単位は 1 m。対象は単独のメッシュにして、法線を外にそろえ、スケールを適用してオブジェクトモードにする。以下をスクリプト画面で実行する。

```python
from pathlib import Path
import sys, bpy
sys.path.insert(0, str(Path(bpy.data.filepath).parent))
from materials import Settings, make, apply, names
from materials.cycles import wear_masks

bpy.context.scene.render.engine = "CYCLES"
obj = bpy.context.active_object
mat = make("oak", age=.26, seed=17, resolution=2048, directory=bpy.path.abspath("//cache"))
apply(obj, mat)
print(names(), Settings("oak").spec.period)
```

**`apply` は材質スロットを全て置き換える。** 複数の材質を使う場合は `wear_masks(obj)` を実行し、対象のスロットに手動で割り当てる。形や折れを変えたら再実行する。属性がない物は角の摩耗ゼロ。モディファイアを使う場合は複製した方に適用してから計算する。

石の連続した模様を左右に開くときは、同寸・同方向の 2 枚を用意する。原点は各板の中央、合わせる方向をローカル X にそろえる。2 枚の選択順で左右が決まるため、必要に応じて `left` と `right` を入れ替える。

```python
from materials import bookmatch
left, right = bpy.context.selected_objects
bookmatch(left, right, make("marble_green", seed=17))
```

個別に戻すには両方の `obj["pm_pair"]` を 0 にする。通常の BOX はオブジェクトごとに模様の切断位置と明度が異なる。1 個のメッシュ内の複数の板には別々の seed を使う。木の軸はローカル X、革の厚さは Z。手動の UV 指定は展開図を優先し、自動の板取りは使わない。

|設定|値と単位|
|---|---|
|`age`、`wet`、`dust`、`soot`|0〜1。初期値は順に 0.25、0、0、0|
|`scratches`、`edge_wear`|0〜1。初期値は 0.1、0.5。槌跡と加工傷は新品にもある|
|`saturation`、`scale`、`seed`|彩度 0〜3、実寸の倍率は正、乱数は整数。初期値は 1、1、4|
|`resolution`|128〜4096 の 2 のべき乗。既定は 2048。斑岩や細い木目の接写は 4096 を推奨|
|`projection`、`wide`|`BOX` はローカル実寸。`UV` は UV 幅 1 で 1 周期。短い周期を広い面で使う場合は `wide=True`|
|`distance`|既定の None ではカメラ距離で 3 段階を連続的に混ぜる。数値は固定する距離 m|
|`fast`、`pack`、`directory`|簡易反射は False、画像の内蔵は True。保存先は指定した場所、環境変数 `MATERIALS_CACHE`、一時領域の順|

`Settings` と `bake` は上表の resolution まで。投影以降は `make` 専用。

## 検査と再描画

以下はこのディレクトリから実行する。空き容量の目安は 2 GB。比較には、初版の `materials` パッケージの親を `v1` として用意する。リポジトリ直下のファイルを上書きする必要はない。単独描画だけなら v1 を使う行は省ける。Blender は常に空の作業場を読み込むため、実行中の編集用セッションでは試験スクリプトを実行しない。

```sh
blender -b -t 4 -noaudio --factory-startup --python-exit-code 1 --python check.py -- cache out/check
blender -b -t 4 -noaudio --factory-startup --python-exit-code 1 --python studio.py -- . cache out/after 720 18
blender -b -t 4 -noaudio --factory-startup --python-exit-code 1 --python studio.py -- v1 cache out/before 720 18
blender -b -t 4 -noaudio --factory-startup --python-exit-code 1 --python compare.py -- v1 cache out/speed
python blind.py out/before out/after out/trial
blender -b -t 4 -noaudio --factory-startup --python-exit-code 1 --python detail.py -- cache out/studies
python track.py out/studies
```

`studio.py` は末尾に `3_oak 5_rust` のように試す種類だけを渡すこともできる。`blind.py` は `deck` の番号順に A、B、同点なら `=` を記録し、空白なしの 26 文字を `python blind.py out/trial 回答文字列` として渡す。採点まで `hidden.csv` は開かない。再試行時は空の出力先を選ぶ。`track.py` は FFmpeg の libx264rgb を使い、復号まで検査する。動画は RGB 可逆 H.264 に対応するプレーヤーで再生する。
