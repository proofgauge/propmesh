# 手元で見る器、貨幣、灯火

[見本](preview/relics.zip) を展開し、blind.html をブラウザで開く。初めて見る二人が別々に点を付け、一人目の記録を伏せて最後に並べる。集計はページ内だけで行う。再読込で消える。採点をしない場合は views と movies を直接開く。

|模型名|見るところ|
|---|---|
|chalice|脚と縁、金の立像、波打つ銀地と磨き残し|
|sherd|ペンの切れ目、反り、破面の芯と疎らな煤|
|solidus|二つの冠とひげの長短、ずれた縁、反対面の階段十字|
|denarius、mite|銀の軍旗と舟、小銅貨の星と逆さの錨|
|tapers|左右の青銅台と垂れた蜜蝋。GLB のアニメーションは5秒で点火から消火まで|
|matrix、wax|同じ花を左右反転した彫りと印影。印章は側面まで穴が貫通|
|key、lamp|輪と横の歯、十字を支える手と受け皿を結ぶ鎖|

各3枚。末尾0が正面、1が斜め、2は硬貨なら反対面。arc の4本はカメラ・立体を固定し、主光だけを30度移した。kindle は左右の点火と消火を芯に寄って見せる。確認した写真、採った句と想像した部分は[資料](資料.md)にまとめた。

## 使い方

glTF 2.0 対応ソフトに models の GLB を一つ読み込む。GLB は m、Y 上。カメラの手前の切り取りは小銭なら0.001 m程度にする。金属の反射には環境光を入れる。静止状態では左右に火がある。tapers の動画用照明は GLB 内の形状アニメーションと合わせて src/burn.py の levels で変える。

各 part.json は作図用の m、Z 上。GLB の (x,y,z) は作図の (x,-z,y) に対応する。lens は幅36 mmに対する焦点距離、横縦比は1.2。物単体なので人が立つ所・座る所・床関数は持たない。札にある呼び出しはメッシュをまとめる前の Shape を返す。例えば次をこのフォルダで実行できる。

```python
from build import make
from poses import place
surfaces = make('chalice', seed=17).fitted()
T, pads = place('chalice', 'grasp', origin=(0,0,1.1))
```

poses.json は卓上 rest、つまむ・握る grasp、手のひら palm の3通り。T は列ベクトル [x,y,z,1] に左から掛ける。pads は同じ座標系での接点。grasp では +Z と −Z の両側から指を閉じる。2本の燭台には二組の指が必要で、palm も二か所で支える。掌を水平とし、道具を移すには origin、向きを変えるには rotation で直交回転行列を渡す。手のモデルは利用側で選ぶ。

## 作り直す

Linux、Python 3.12、C++17、OpenMP、Embree 4 開発環境と libembree4.so.4、FFmpeg の libx264、Node.js と npm を使用。Debian 13 なら g++、libembree-dev、ffmpeg を用意する。見本の閲覧や GLB の読込にビルドは不要。

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
export PYTHONPATH=.:src OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=4
sh compile.sh
python src/maps.py
python build.py
python cards.py
python film.py
python film.py photos
python verify.py
npm install --no-save --package-lock=false gltf-validator@2.0.0-dev.3.10
node validate.cjs
python pack.py
```

## 確認結果

- views.csv は札の呼び出し、納品 GLB とのバイト照合、視野の検査。10点とも正面の高さ84.18%以上。単体撮影で手前に遮る壁はなく、全角度で画面内。形式検査のエラーと警告は0。
- contacts.csv は30通りで接点を測り直した。最後の列は握るときの指の間隔、それ以外は支えとの高さの差。単位 mm。
- text.csv は抜き出した50字の照合で差0。motion.csv は出力の全408コマを復号した結果。隣り合うコマで明るさが85段階を超えて変わる面積は最大0.097%未満。両方の火に一度の点火と一度の消火を確認した。

## 弱い所を大きい順に

1. 初見二人による各8点以上の確認はまだない。採点ページの動作確認と実際の評価を区別する。
2. 銘は読める範囲の抜粋。陶片と文字、封蝋と印章、蜜蝋と台は複数資料を組み合わせた。貨幣は旧貨、額面の呼び方に幅がある。
3. 顔と衣の細い線、ろうの層、鎖のつながりは簡略化した。指先の接点は出すが、手全体の衝突や重心を動かしたときの安定は判定しない。
4. 反射は撮影用の照明を近似し、炎は形状の変化で表した。実際の燃焼、溶解、煙の計算は含めていない。
