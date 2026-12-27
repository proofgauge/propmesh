# Cycles の表面素材 56種

[見本をまとめた ZIP](../preview/materials-v1.zip) を展開し、同じ階層の `index.html` を開く。左は新品、右は古さを最大にした球と板。近接の12枚と、距離を変えた4例もある。名前を伏せて試す場合は一覧を見る前にテストを開く。通信も回答の保存もしない。

[測定結果と残る課題](notes.md) ・ [照合した実物](sources.md) ・ [直し方](../直し方.md)

## Blender で使う

Blender 4.3.2 と 5.3.1 の Cycles で確認。リポジトリを展開し、下のパスを自分の場所に置き換える。1 Blender unit を 1 m とし、対象を複製して単独のメッシュにし、オブジェクトモードでスケールを適用する。次をスクリプト画面から実行する。初回に画像を計算するので数秒から数十秒かかる。

```python
import sys

sys.path.insert(0, "/path/to/propmesh")
import bpy
from materials import make, apply, names

bpy.context.scene.render.engine = "CYCLES"
stone = make("limestone", age=0.6, wet=0, dust=0.3, soot=0.1, scale=1.0, seed=4)
apply(bpy.context.active_object, stone)
print(names())
```

**apply は対象メッシュの材質スロットをすべて置き換える。** 複数の材質を保持するには以下で角を計算し、使用するスロットだけを設定する。材質だけを付けた場合も Cycles の Pointiness で曲がりを推定する。メッシュを編集したら角を再計算する。法線は外向きにそろえる。

```python
from materials.cycles import wear_masks

obj = bpy.context.active_object
wear_masks(obj)
obj.data.materials[0] = stone  # スロットがある場合
```

### 値の選び方

|引数|初期値|働き|
|---|---|---|
|age|0.25|0 は新品、1 は最も古い。退色、摩耗、酸化などは素材別|
|wet|0|1 で濡れた色と反射|
|dust / soot|0 / 0|0〜1。土ぼこりとすすの濃さ|
|scratches / edge_wear|0.1 / 0.5|0〜1。細い傷と出隅の磨かれ方|
|saturation|1|0 で無彩色、最大 3。メッシュの角と汚れの色は別|
|scale|1|正の倍率。2 で模様の幅と高さが2倍|
|seed|4|整数。板や石ごとに変えると節、斑点や筋がずれる|
|resolution|2048|128〜4096 の2のべき乗。小さなプレビューには 512、繊維や穴の接写には 2048 以上|
|projection|BOX|オブジェクトの実寸を使う。木目はローカル X に沿わせる。UV は UV 幅1を1周期とする|
|distance|None|カメラの距離で3段階の画像を混ぜる。固定撮影では対象までの m を渡すと1段だけ読む|
|wide|False|2m以上の広い面には True を推奨。BOX で周期が 2 m 未満の素材は空間内の色と座標にゆっくりした変化を足す|
|fast|False|遠景向け。コート、布の光沢、内部散乱を省く。透過材では色付きの直進透過だけになる|
|pack|True|テクスチャを blend に同梱。False の場合はキャッシュも一緒に移す|
|directory|None|キャッシュの親ディレクトリ。未指定なら環境変数 MATERIALS_CACHE、次に一時フォルダを使う|

映り込みの形で判別するガラスや油は、厚みのある形と背景を用意し、近景では fast を切る。素材の角度依存の反射を見るには面光源を斜めに置く。重い固定カットでは `make('car_paint', distance=2, resolution=1024)` から始める。カメラが近寄る時は distance を外す。布や縄の向きの指定には UV を推奨。幅 W m の面なら UV 幅は W / tile_m（scale=1 のとき）とする。

## 画像だけを出す

通常の Python ではリポジトリ直下で `python -m pip install .` を実行するか、NumPy を入れてこのディレクトリの親を Python の検索パスに置く。Blender は不要。書き込み先は素材別に分ける。同じフォルダに再出力すると同名のファイルを更新する。

```python
from materials import bake

folder = bake(
    "limestone",
    "output/stone",
    resolution=2048,
    age=0.6,
    wet=0,
    dust=0.3,
    soot=0.1,
    scale=1,
    seed=4,
)
print(folder)
```

- `color.png` は sRGB。残りは Non-Color として読む。`height.png` は16ビット。`normal.png` は接空間の OpenGL +Y。凹凸にはこのどちらか一方を使う。
- `roughness.png` と `metallic.png` は単チャンネル。`surface.png` は R に粗さ、G に金属度、B に高さを8ビットで収納。色と surface の `_1` と `_2` は面積平均した遠景用。
- `tile.json` に1周期の幅 tile_m、凹凸の幅 height_m、設定と光学値を記録。透過や内部散乱は読み込み側で設定する。
- 画像は継ぎ目を周期境界として生成する。形状に沿った角の摩耗、物体座標の大きな色むら、近接時の別層の微細な導管や砂粒は Cycles 側で合成する。平らな画像だけでこの3つは再現されない。

## 名前と原寸

|分類|素材|make / bake の名前|1周期 m|凹凸 mm|
|---|---|---|---:|---:|
|石|石灰岩・切り石|`limestone`|2.48|9|
|石|石灰岩・自然岩|`limestone_rock`|2.71|27|
|石|石灰岩・磨いた床|`limestone_floor`|2.67|2.5|
|石|玄武岩|`basalt`|2.25|14|
|石|白大理石|`marble_white`|2.7|1.2|
|石|緑大理石|`marble_green`|2.74|1.6|
|石|赤紫の斑岩質大理石|`marble_purple`|2.45|1.4|
|石|砂岩|`sandstone`|2.6|13|
|土|日干しれんが|`adobe`|1.07|10|
|土|焼きれんが|`brick`|0.88|6.3|
|土|石灰しっくい|`plaster`|2.42|9|
|土|粘土|`clay`|0.65|4.4|
|土|素焼きの器|`terracotta`|0.61|2.4|
|土|道の土|`road_earth`|2.76|18|
|土|砂|`sand`|2.13|8|
|木|オーク|`oak`|1.23|2.5|
|木|杉|`cedar`|1.54|2.2|
|木|オリーブ|`olive`|0.84|1.4|
|木|いちじく桑|`sycamore_fig`|1.19|2.3|
|木|古い板|`old_planks`|2.62|9|
|木|焼けた木|`charred_wood`|0.93|6.2|
|布|粗い毛織り|`wool_coarse`|0.24|2.1|
|布|細い毛織り|`wool_fine`|0.128|0.87|
|布|擦れた毛織り|`wool_worn`|0.246|1.7|
|布|生成りの亜麻|`linen`|0.148|1.15|
|布|晒した亜麻|`linen_white`|0.12|0.8|
|布|絹|`silk`|0.082|0.39|
|布|山羊毛の天幕|`goat_tent`|0.352|2.9|
|革と皮|サンダルの革|`sandal_leather`|0.46|1.7|
|革と皮|帯の革|`belt_leather`|0.39|0.86|
|革と皮|羊皮紙|`parchment`|0.49|0.55|
|革と皮|パピルス|`papyrus`|0.39|0.9|
|金属|磨いた青銅|`bronze`|0.62|0.6|
|金属|緑青の浮いた青銅|`verdigris`|0.69|2.5|
|金属|黒鉄|`iron`|0.84|1.2|
|金属|さびた鉄|`rust`|0.82|3.2|
|金属|銀|`silver`|0.46|0.38|
|金属|金|`gold`|0.51|0.43|
|金属|鉛|`lead`|0.76|1.8|
|その他|蜜ろう|`wax`|0.36|1.2|
|その他|油|`oil`|0.47|0.46|
|その他|墨|`ink`|0.32|0.48|
|その他|骨|`bone`|0.37|0.97|
|その他|象牙|`ivory`|0.4|0.45|
|その他|気泡入りの古代ガラス|`ancient_glass`|0.54|1.1|
|その他|わら|`straw`|0.67|6.4|
|その他|撚り縄|`rope`|0.245|4.9|
|その他|パンの皮|`bread`|0.43|7.4|
|その他|灰|`ash`|0.64|4.3|
|その他|炭|`charcoal`|0.55|7|
|現代|アスファルト|`asphalt`|2.53|8.6|
|現代|ペンキの壁|`painted_wall`|2.68|3.8|
|現代|合板|`plywood`|2.5|1.8|
|現代|綿織物|`cotton`|0.13|0.7|
|現代|自動車の塗装|`car_paint`|0.6|0.145|
|現代|窓ガラス|`window_glass`|2.5|0.18|
