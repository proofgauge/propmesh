# 構図と光を6案ずつ比べる

展開した見本の **index.html** を開くと、手で決めた案と自動選択の1位を、ラベルを隠して10組比べられます。先に試す時は key.json と tests/review.txt を閉じておきます。通信はありません。画面を閉じる前に集計をCSV保存できます。

- choices/01 から 10 の sheet.jpg が6案の一覧。左上が第1候補です。cameras.json に値、scores.csv に60案分の内訳があります。
- sequence.jpg は左から右、上から下に20カットです。moods.jpg は同じ二人の配置で、ひとり、こわい、しずか、力、希望、近い、遠いの順です。
- コードと同梱の例は [shot-chooser-v1](https://github.com/proofgauge/propmesh/tree/delivery-shot-chooser-v1/shot-chooser-v1) にあります。

## 同梱例を動かす

Linux、Python 3.11以上、C++17とOpenMP、Embree 4。Debian 13 では g++、make、libembree-dev、python3-venv を使います。このフォルダに移り、次の順で実行します。

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install 'numpy>=1.26' 'Pillow>=10.1'
make
export OPENBLAS_NUM_THREADS=1
python choose.py example/quiet.json --out out/first
python choose.py example/quiet.json --mood 希望 --out out/next --previous out/first/cameras.json
python choose.py example/quiet.json --mood 力 --out out/third --previous out/first/cameras.json out/next/cameras.json
python -m unittest -v test_camera
```

結果は指定先の sheet.jpg、1.png～6.png と cameras.json です。ライブラリ名が異なる環境では `make EMBREE=-lembree4` が使えます。計算にGPUは要りません。

## 入力と座標

example/quiet.json を別名で保存します。place は静止した場所、people は人物の配列、lead は主役の id、mood は上の7語のどれかです。人物ごとに重ならない文字列の id、足元 at、向き yaw、頭頂までの実寸 height、任意の model を指定します。model を省くと無名の代役を作ります。sex が m または male 以外なら、大きい正面像を避けます。

GLB は外部参照のない glTF 2.0 の三角形で、人物は足元原点、正面は読込後の −Y です。GLB の (x,y,z) は入力座標の (x,−z,y) に移します。単位は m、上が +Z、yaw は0°が−Y、90°が+X。モデル自体は拡縮しません。ファイルは JSON と同じ場所か --assets の中に置きます。信頼できるデータを指定します。

previous は直前の camera 辞書1件、または古い順に2件。別の案を採用したら choices の対応する camera を入れます。前の人が移動した時も画面位置を引き継ぐため positions を残します。前2件がそろうと三連続の制限が働きます。--previous は各ファイルの1位を使います。

## 数字の読み方

camera の eye から aim を見ます。mm は焦点距離。distance は胸への直線距離、level は主役の足元を0とした高さ、bearing は主役からカメラへの方位角、size は画面高に対する全身の投影高です。sun は光源に向かう単位方向、source は補助光の位置です。light は画面左・右・逆光の3種。tone は狙い、measured と一覧の LIGHT / DARK は**実際の主役の平均輝度と周囲との差**です。再描画時は spot_gain も渡します。motion は常に locked です。

attention は1秒で視線を引きそうな度合いの推定、depth は前・中・奥、balance は画面の重心です。点は0～100を目安とし、露出等の計測欄は百分率です。選別では似た案を減らすために散らして6つを選び、その6つを最終画素で採点し直します。[出典と式](SOURCES.md)・[調整方法](直し方.md)・[限界](弱い所.md)

## 比較を再実行する

最初の行だけ、公開されている同じ版の試験用GLBと利用条件を約210 MB取得します。手元に同じ物があれば fixtures/ に置いて --online を省きます。

```sh
python get_examples.py --online
python bench.py --out tests/run/trial
python audit.py tests/run/trial
```

手動10案と光は実装前に [e441589](https://github.com/proofgauge/propmesh/commit/e441589c71ab2a61384ead96307fa802a779a515) で固定しました。bench.py は手動案と全試料のハッシュを確認し、同一の描画条件で A と B を各5組ずつ無作為に割り当てます。画角や主役の予告は同じにします。自動案の選定は manual や intent 欄を読みません。新しい比較の左右は毎回変わります。

## 計測

Debian 13、CPU 4コア枠、Python 3.13.5、NumPy 2.5.5、Pillow 13、Embree 4.3.3。GLB読込から試写、6画像・一覧の保存まで、10組の最長4.721秒。連続20件と意図差7件も含む37件で中央値4.385秒、最長9.667秒。ビルド、入力の取得、比較用の手動案の描画は別です。実測は tests/audit.json と scores.csv にあります。

37件のすべてに3方向と明暗の両方が入り、連続20件の左右の反転と三連続は各0、最大の大きさの比は1.746倍でした。7種類で選ばれた視点はすべて異なります。手動案と自動1位の比較は作成側で5勝1分け4敗。再照明機能の追加後、10組の20画像と自動の60画像が判定時とバイト単位で一致することを確認し、A/Bの並びだけを配布用に対応させました。
