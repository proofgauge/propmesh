# 暮らしの道具 01〜100

[見本ZIP](preview/household.zip) を展開して [見方](見方.md) に従う。単品は [手本の表](手本.md) の左端で番号を探し、例えば [08 小かご](near/08.glb) を glTF 2.0 対応のソフトで開く。遠くに置く時は同じ番号の [遠景版](far/08.glb) に替える。1単位は1 m、Y上、床面での外接箱の中心が原点。全ノードをまとめて動かす。色、法線画像、接線は埋め込み済み。

[catalog.json](catalog.json) は従来の配列とキーをそのまま使用する。01〜40の番号と slug を維持し、41〜74は食材、織り、旅具、灯台、武具、身の回りの品、75〜100は台所、身支度、農具などを補った。所蔵品をそのまま復元していない部分は notes に記した。時代や地域は品ごとに違う。持ち物の多い集合画像は組合せの例。

## 生成する

この README のあるフォルダで実行。Python 3.12 を使用。既製品を開くだけならインストールは不要。

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
export OPENBLAS_NUM_THREADS=1
python build.py 8 11 21 74 --seed 19 --age .84 --out work/samples
python build.py 17 30 --age .95 --patina --lod near --out work/oxidized
python build.py 58 --size 3.5 --out work/large
```

- 指定した出力先に near と far を作る。番号は空白区切り。--lod は near、far、both（既定）。--seed は0以上の整数、--age は0〜1。--size は正の倍率。既定の17、0.63、1で配布品と同じ形を作る。
- 通常の青銅は褐色、鉄は黒く、磨いた場所と刃先に光を集める。--patina を付けると錆を加える。標準以外は出力先を省くと work/custom に保存する。
- 04、05、08、11、12、13、14、19、21、32は seed 17〜21で5種類。輪郭、胴のつぶれ、編みの開き方、座面の落ち込み、すり傷、実の位置などが違う。見本の組合せは [直し方](直し方.md) を参照。
- 01〜40には付属物や置き方が変わった品がある。02は台石を加え、25は横置き、27は折り重ね、31はつまみを付けた。旧版から交換するときは [計測値](measurements.json) で空間を確認する。棒や長い道具は横置きで使う。71は展示時に横へ傾けて傘の縁を接地させている。

## 作り直しと検証

```sh
python src/maps.py
python build.py
python check.py --models --update
python testing.py
python check.py --models --extra
npm install --no-save --package-lock=false gltf-validator@2.0.0-dev.3.10
node validate.cjs
python src/quiz.py
node quiz-test.cjs
```

check.py はGLBを読み直し、有限値、接線、法線、索引、三角形、容量、寸法と設置面を確認する。--update は手本の表と計測値を更新する。記録と比較するだけの場合は --models を使用。testing.py は同じ環境とパッケージで全品の再生成をバイト単位で照合し、木口、部材の木目、5種類の形、仕上げの切替も検査する。

画像を作る場合は Linux、C++17、OpenMP、Embree 4 の開発ヘッダと libembree4.so.4 が必要。標準以外の場所なら CPLUS_INCLUDE_PATH に embree4/rtcore.h を含む include を指定する。旧版の near は修正前との比較だけに使用する。

```sh
sh compile.sh
export OMP_NUM_THREADS=4
git clone --depth 1 --branch delivery-household-v1 https://github.com/proofgauge/propmesh.git work/original
python src/proof.py pairs before variants close scenes pack --old work/original/household-v1
python check.py
```

組写真では先に variants を実行して別形状を用意する。一部の描き直しは `python src/proof.py pairs --first 3 --last 4` のようにページで指定できる。近景GLB本体にはプレビューの背景、照明、光源は含まれない。

## 測定結果

|対象|近景100点|遠景100点|
|---|---:|---:|
|最大三角形数|27,174|2,952|
|最大ファイルサイズ（バイト）|2,128,008|196,028|
|手本の照合軸に対する最大差|2.0144%|2.0144%|
|glTF Validator のエラー・警告|0|0|

追加1,200通りの生成・容量・寸法も確認した。台帳にない寸法や推定した実用品の付属物は史料との照合対象に含めない。回答画面の100問×2回、未記入、採点境界を模擬入力で検査した。人による点数は含まない。

## 弱い順

1. 初見2人の自由回答と10点評価は未実施。とくに28の網のおもり、31の分銅、50の投石ひも、94の木の道具、100の石いかりは単品で用途を誤りやすい。
2. 47、53、54などは棒の記録を長さの基準にし、組み方や幅を補った。灯台は図像と別の灯台の高さを合わせた解釈。58は模型寸法。75〜100は暮らしの場面で組み合わせられるように選んだ補足品。
3. 近景は編みと環を立体にしたが、束や鎖の全ての繊維や相互の食い込みを解いていない。遠景では網目の数を減らす。66のレンズは反射線だけで、68と76のガラスは簡易透過。屈折や鏡の映り込みはない。
4. 個別の構図では品ごとに背景の寸法と画角を合わせている。比較画像では個々の大きさを読み取れない。室内と中庭の集合画像、表の数値を併用する。

[出どころと条件](出どころ.md) ・ [直し方](直し方.md)
