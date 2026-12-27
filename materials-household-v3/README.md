# 白大理石と暮らしの道具

[見本 ZIP](preview/materials-household-v3.zip) をすべて展開し、`index.html` をブラウザーで開く。「全画像と動画」で6組を選ぶ。昼と灯の部屋、接写、追加の角度で計27枚と、各5秒の無音動画6本がある。画像を押すと原寸で見られる。

初めて見る二人で確かめる場合は、先に「一人目を始める」を選ぶ。順番は二人分を別々に混ぜている。主役の名前と自然さを答え、全員の入力後に表示した一覧で答え合わせをする。印刷するまで回答は画面の中だけにある。再読込で消える。

## 立体を置く

[models](models) の各 GLB に材質を埋め込んだ。Blender の glTF 2.0 で読み込める。1単位は1m。制作時の軸は右、奥、上の順で X、Y、Z。GLB 内部の順は x、z、−y。基本の床面は高さ0。カメラ、照明と周辺の小道具は見本用の別設定。金と銀は反射するため、環境光のある場所に置く。

|組|GLB と使い分け|
|---|---|
|大理石|[板](models/slab.glb) は横1m、厚さ38mm、高さ2m。表は −Y。[開き](models/bookmatch.glb) は中央目地4mm。[壁と床](models/lining.glb) は半径約12.14mの円を取り巻く仕上げ材。正面が Y=0、円の中心は −Y 側、床下に76mm必要。3・8・20mの画像は水平距離を変えた。|
|枝炭|[消えた枝](models/cold.glb) と [赤熱した枝](models/burning.glb) は同じ形。[火鉢](models/brazier.glb) と [かご](models/basket.glb) は器ごと置く。炭は個別のノード。周囲への照り返しには別途光源を置く。|
|革のさいふと銀貨|[1枚の近景](models/silver.glb)、[散らした30枚](models/scatter.glb)、[重ねた30枚](models/pile.glb)。`Pouch` と `Silver_01` ～ `Silver_30` は別々に動かせる。各銀貨の原点は裏面の中心。|
|サンダル|[左右一足](models/sandals.glb)。`Left` と `Right` の原点はそれぞれの底面。脱いで床に置いた形。|
|むちと杖|[むち](models/whip.glb) は `Grip` と `Thongs` を一緒に移動する。[杖](models/staff.glb) は先まで一つの `Branch`。ともに横置き。|
|灯台|[七枝の灯台](models/stand.glb) は芯の上端まで1.6m。`Cup_01` ～ `Cup_07` が受け。芯は消えた状態。|

部品の札は [src](src) の `*.part.json`。同じ場所の `build.py` から `make('pile', seed=17)` のように呼ぶと、ミリメートルで制作した形が返る。`.fitted()` の返り値は、部品名と材質番号をキーに、メートルの頂点列と三角形索引を持つ辞書。札の寸法もメートル。視点は横36mmの画面を前提にした焦点距離。円形の石張りは仕上げ材なので、移動には別に床の当たり面を用意する。

## 再生成と検査

この README のある場所で実行する。Linux、Python 3.12 で確認した。生成には [依存パッケージ](requirements.txt) が必要。検査器は Node.js を使う。

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
export OPENBLAS_NUM_THREADS=1
python src/build.py bookmatch pile --out work/try
python src/check.py
npm install --prefix work --no-save gltf-validator@2.0.0-dev.3.10
NODE_PATH="$PWD/work/node_modules" node validate.cjs
node quiz.cjs
```

自分の試作は `--out` に別の場所を指定する。たとえば `python src/build.py slab --seed 22 --out work/stone`。全体を同じ名前で作り直す場合は次の順番を使う。見本用の描画には OpenMP が使える C++17、Embree 4 のヘッダーと共有ライブラリ、libx264 付き FFmpeg、ffprobe が必要。標準外のヘッダーは `CPLUS_INCLUDE_PATH`、共有ライブラリは `LIBRARY_PATH` と `LD_LIBRARY_PATH` で場所を指定する。

```sh
python src/maps.py
python src/build.py
python src/check.py
sh compile.sh
export OMP_NUM_THREADS=4
python src/plates.py --width 1280 --aa 6 --ao 6
python src/plates.py v1 v2 v3 v4 v5 v6 --width 544 --aa 5 --ao 2
node quiz.cjs --media
python src/package.py
```

試し撮りは `python src/plates.py 11 d3 l3 --width 640 --aa 3 --ao 3 --out work/proof`。番号は [plates.py](src/plates.py) の `DETAIL`、`d` は昼、`l` は灯、`v` はカメラの移動。動画は24fpsで120コマ。画角や配置は [直し方](直し方.md)、数値と限界は [検査結果](CHECKS.md)、資料は [出どころ](SOURCES.md) にまとめた。
