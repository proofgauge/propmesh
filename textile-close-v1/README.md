# 糸と布 ｜ Cycles 用の十二の見本

織り、染め、傷み方を指定して、2 m × 1 m の布と、別の形にも移せる素材を作る。単位は m、糸径だけは mm。各見本の色・形・陰影・糸をコードで生成する。博物館の写真は見比べる時だけ使用する。

## 絵から始める

[見本 ZIP](preview/textiles.zip) をすべて展開し、同じ場所の index.html を開く。通信も記録の送信もない。「組を選ぶ」は順番を混ぜた十二択。各問で左の布の画角と光を変えられる。選んだ写真は再使用でき、最後にだけ正解と点数が出る。「見本と実物を見る」は自由閲覧用。写真の年代と比較できる範囲は [資料表](references.csv) の各行を参照。samples に昼・灯 × 幅 1 m・10 cm の48枚、results に動きの例がある。

## 手元で作る

このディレクトリで実行する。確認環境は Linux x86-64、Python 3.12、requirements.txt の2パッケージ、g++（C++17、OpenMP）、Blender 4.3.2。動画の再検査だけ FFmpeg と libx264 も使う。各実行ファイルは PATH に置く。必要なパッケージを用意済みならネットワーク、鍵、追加の素材は不要。手元の wheel を使う場合は `python -m pip install --no-index --find-links /path/to/wheels -r requirements.txt`。

```sh
export OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=1
./cloth_look.py --weave twill --fiber wool --dye madder --age .6 --mm 0.9 --seed 3
blender -b work/cloth.blend --python-exit-code 1 -P test_blend.py
python cloth_look.py --sample round --out work/round.blend --render
```

標準の柄は fruit。生成先は work/cloth.blend と同名の .maps フォルダ。上書きを避けるときは --out で別名にする。blend 内に画像3点を梱包し、Loom で始まる素材をアセットに登録する。F12 で接写。--render は近・中それぞれ昼と灯の JPEG を出力。--only-render なら blend の保存を省き、--maps-only なら Blender が不要。

別の物に移すには Blender の「アペンド」で Material 内の Loom を取り込み、使用する UV の横 1 を 2 m、縦 1 を 1 m に対応させる。カメラを選んだ状態でテキストエディターから bind.py を一回実行し、カメラと出力設定の参照先を移す。正方画素で横基準の画面を使う。房やほつれの立体は別オブジェクトなので素材だけの移植には含まれない。

## 検査の再現

```sh
python cards.py
python all.py
```

all.py は地図の計算、Cycles 描画、検査、ZIP 作成まで行う。作業用に 1 GB 以上を空ける。検査だけ再実行する時は生成後に `python verify.py` と `python verify.py movie`。最適化で assert を無効にしない。各札は catalog.make から生成条件を返す。形は drape.grid(条件.data())。正投影のため焦点距離はなく、視点と注視点の距離が画面幅に等しい。背景面に先に当たる視線は不合格。吊った布に人が乗る場所はない。

|確認箇所|今回の結果と測り方|
|---|---|
|太さ|12枚のメッシュ全辺の長さの誤差は最大 0.148%。[metric](results/metric.csv) は 1 m と 10 cm に沿った弧長、設定した本数とそこから逆算した公称径を含む。写真の糸径は実測していない。|
|織りの消え方|[visibility](results/visibility.csv) で12枚とも幅 1 m、960 px で細部の強度が 0、接写では正。最も太い rug を曲げて回した [48コマ](results/folds.mp4) で、織りを明示的に切った対照と遠景の RGB 差が全コマ 0。近景対照は平均差 10.09 / 255。[数値](results/motion.csv) は圧縮前。|
|繰り返し|[unique](results/unique.csv) で 2 m 全域の各200区画、計2400区画を同じ布内で比較。10 cm 角の標本に完全一致 0。色差の長周期自己相関の最大 0.0691。装飾の規則的な並びや織りの交差周期は意図的に残した。|
|写真の組|12組を収録。初見の人が10組以上合わせられるかは未測定。画面の採点動作と実際の正答率は分けて扱う。|

## まだ弱い所（影響の大きい順）

1. 初見での識別を人に試せていない。とくに淡色の平織りと補修布は現物の損傷具合と異なる。
2. 糸径、配色、摩耗の分布は設計値。天幕の帯は後代の鞍袋の配色を借りた想定。rug は結び目、絹は複合織りを簡略化した。lace の網目には貫通穴がない。
3. 動画の比較は太糸の一例で、柄の縁や房まで全条件のちらつきを保証できない。極端な斜め、縦長画面、移植先の UV の伸びには再調整が要る。

## 出典と利用条件

|対象|出典と条件|
|---|---|
|見本、文様、計算・検査コード|このフォルダの独自制作。[MIT](LICENSE)|
|実物写真と目録の事実|The Metropolitan Museum of Art の [Open Access](https://www.metmuseum.org/about-the-met/policies-and-documents/open-access)、[CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/)。公開対象と確認した12点。個別の URL、番号、年代、素材は references.csv。JPEG の個人名等を含み得る付加情報を除外し、画素の一致を確認。|
|計算・画像出力|[Python](https://docs.python.org/3/license.html) PSF、[NumPy](https://numpy.org/doc/stable/license.html) BSD-3-Clause、[Pillow](https://pillow.readthedocs.io/en/stable/about.html#license) MIT-CMU|
|コンパイル・描画|[GCC](https://gcc.gnu.org/onlinedocs/libgomp/Copying.html) GPLv3+、実行時ライブラリ例外あり。[Blender](https://www.blender.org/about/license/) GPL、Cycles は Blender 付属。|
|動画の圧縮|[FFmpeg](https://ffmpeg.org/legal.html) と [x264](https://www.videolan.org/developers/x264.html) の GPL 構成。外部ツール本体は同梱しない。|
