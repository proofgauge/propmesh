# 時刻と風で変わる光

緯度・経度、日付、地方時を JSON で指定し、Blender の Cycles に太陽、月、灯、動く遮光板、浮遊するほこりを加える。距離は m。X が東、Y が北、Z が上。影は受け面の形に沿う。

動きを見るには [見本の ZIP](preview/moving-light-v1.zip) を展開する。時刻を答えるときはファイル名を見る前に order.html を開く。通信も採点結果の保存も行わない。

|動画|見どころ|
|---|---|
|court|朝の斜光が石の中庭へ入る。静止画 court-1 から court-5 も同じ構図。|
|leaves|枝葉の形を 2 層重ね、床、壁、机、本の上でずらす。木の立体は不要。|
|coast|雲の間から差す光帯が山、海、町を横切る。|
|moon|同じ海岸で雲の穴が広がり、月光が届く。|
|window|窓枠と戸口の光が床、段、壁を上り、日没で消える。光の中に粒が漂う。|
|lamps|油灯、ろうそく、火ばち、たいまつの光がゆっくり変わる。|
|steps|人、十字形の柱、門の影が伸びて段を折れ曲がる。|

## 必要な環境

Linux、Python 3.12、g++ と OpenMP、GNU Make、Blender 4.3.2 で確認した。既存のシーンへの取り付けには Python での時刻表作成と Blender だけが必要。7 場面のプレビュー再生成には加えて Embree 4 のヘッダーとライブラリ、libx264 入りの FFmpeg と ffprobe を使う。作業用として 4 GB 以上の空きを推奨。以下はこのフォルダで実行する。

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
make sun
python schedule.py recipes/leaves.json work/light.json
```

make sun は work/sky.so を作り角度の比較を行う。work/light.json の frames には 1 コマごとの時刻、太陽と月の方向・色・直達照度、空、灯の光度、遮光板のずれが入る。これ以降、Blender 側で外部 Python パッケージの導入は不要。

## 今あるシーンに付ける

Blender で Cycles を選ぶ。以下の最初のパスをこのフォルダの絶対パスにしてスクリプトエディターで実行する。新しいコレクションに追加するため、繰り返すと光源が増える。既存の照明と重ねたくない場合は事前に不要な光源を無効にする。

```python
from pathlib import Path
import bpy, sys
folder = Path("/absolute/path/moving-light-v1")
sys.path.insert(0, str(folder))
from blender_rig import attach
rig = attach(bpy.context.scene, folder / "work/light.json",
             start=1, world=False, adjust_range=False)
```

world=True で空の明るさも時刻に追従する新しいワールドを割り当てる。adjust_range=True でシーンの再生範囲と fps を入力に合わせる。両方の既定値は False。コレクションの外では、遮光板の座標を動かすカスタムプロパティとそのキーがシーンに追加される。照明はキーフレームとして保存され、遮光画像も内蔵される。灯の器や炎そのものは見本の形状に含まれ、attach は点光源を追加する。

## 作例を再生成する

```sh
make prepare
make demo
make check
make bench
make proof
make films
make zip
```

prepare が examples.py の初期値で recipes、maps、work の見本を作り直す。自分の設定は別ファイルに保存する。demo で work/leaves.blend と work/native-leaves.jpg ができる。ほかの例も個別に保存できる。

```sh
blender -b --factory-startup -t 3 --python-exit-code 1 --python blender_demo.py -- window lamps steps --save
```

check は光源と影のキーを確認する。bench は Cycles で固定と移動を交互に描く。proof は太陽・月・空を止め、動く遮光板のみで描画が変わるか確認する。films は同じメッシュと光源表を読む固定カメラ用 CPU 描画で動画と時刻別の絵を作り、圧縮前と復号後を検査する。zip は表と動画と説明をまとめる。初めから全手順を実行する場合は make all。環境によっては make EMBREE=-l:libembree4.so.4 all のようにライブラリ名を指定する。

[検査表](検査.md) ・ [調整と追加](直し方.md) ・ [出典](出典.md)

## 弱い所（影響の大きい順）

1. 全コマの映像検査は CPU プレビューに対するもの。Cycles の低サンプル描画は粒が出やすく、暗部、海面、空、窓の散乱も異なる。実際に使う場面、解像度、サンプル数での再確認が必要。描画速度は付属の 7 場面の実測。
2. 時刻の並べ替えは初見の人による確認が残る。古代の空は暦と地球の自転の近似、晴天の大気を用いた一例。空の明るさや色には暗所への順応を見込んだ調整が入る。
3. 影用の葉と雲は平面の濃淡。近くで見た枝の立体的な揺れや、雲の内部から見る場合には向かない。ほこりの二次反射と落ち影は省略した。炎の外形、人物、船と町は光の見え方を確かめるための簡略形。
