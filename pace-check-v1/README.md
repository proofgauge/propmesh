# Pace Check

MP4、場面の区間表、発話の時刻表を読み、編集で見直す候補を 1 枚の時間図にまとめる。入力は手元で処理し、画像・音声・単語を外部へ送らない。画像認識モデルや学習済み判定器は使わない。点数は確認の優先順を表す。実際の視聴者の反応を予測する確率ではない。

[調整の手引き](直し方.md) ・ [検査記録](RESULTS.md) ・ [判定値一覧](limits.csv) ・ [根拠](SOURCES.md)

## 使用手順

Python 3.11 以降、Noto Sans CJK JP のフォントが必要。PyAV の wheel があれば検査時の FFmpeg コマンドは不要。試験用の映像を作る場合は libx264 と AAC が有効な FFmpeg も用意する。実行場所はこのディレクトリ。

```sh
python -m pip install -r requirements.txt
python report.py input.mp4 scenes.csv cues.csv output
```

`--font` にフォントファイルを指定できる。`--settings` で [limits.csv](limits.csv) の複製を指定できる。出力先の同名ファイルは更新する。まず出力先の `timeline.png` の赤い帯を見て、`report.json` の `top` にある区間と案を確認する。黄は参考、赤は優先。候補が少なければ件数も少なくなる。意図した静けさや間を機械的に消さない。

## 区間表

UTF-8 CSV。映像の先頭フレームを 0 秒とする。`start` を含み `end` は含まない。実数秒に対応。空欄は不明。表の終端は再生時間までに収める。

```csv
start,end,place,people,objects,labels,layout,boxes
0,4,R1,P1,cup|cloth,,wide,"0.12,0.10,0.33,0.70"
4,8,R1,P1|P2,cup,title,detail,"0.10,0.10,0.3,0.8|0.50,0.12,0.3,0.8"
```

- 1 行は 1 カット。重ねない。`place`、`people`、`objects`、`labels` は初めて出た時刻を調べる ID の列。空欄を許す。複数は `|` で区切る。同じ物に同じ ID を使う。`layout` は構図の ID。なければ区間ごとの明暗と輪郭の分布で隣り合う構図を比較する。
- `boxes` は人を囲む矩形。左上 x、y、幅、高さを画面幅と高さで割った 0〜1 の値で指定。上端は頭の少し上に置く。複数人は `|` で区切る。誰か一人でも動いた場合は最大の変化率を使う。枠がなければ人物の動きは未判定。画面外へ出たりカメラが大きく動いたりしたら行を分ける。
- `start,end` 以外の列は省略可能。初出が記録されない長い区間では「新規要素の空白」に注意する。`uncovered_s` は区間表で覆われない秒数。

## 発話表

```csv
start,end,items,units
0.5,2.7,cup,7
4.2,5.9,cup|cloth,6
```

- `items` は言及した物の ID。最初に言った時を `start` とする。すでに見える物、またはそこから 2 秒以内に現れる物を一致とする。例の 2 行目では cloth は画面から消えている。単発の不足も記録し、繰り返した時に優先度を上げる。
- `units` は発話量。日本語は読みの拍数など、全行で同じ単位にする。時刻が重なると速度を加算する。無言なら見出し 1 行だけの表を渡す。
- `text` を任意で渡すと、`items` が空の行では、場面表にある物の語を正規化して文字列照合する。映像中に一度もない ID、同義語、複合語は `items` に明示する。`units` が空なら英数字列を 1、ほかの文字をおおむね 1 として概算する。原文は出力に書かない。

## 読み方

|出力|内容|
|---|---|
|`timeline.png`|全編、冒頭の拡大図、悪い順に最大 10 か所。音の青線は持続音の帯域変化候補、黄色い点は発話速度の変化|
|`report.json`|全候補 `alerts` と重複を省いた `top`、初出と間隔 `new`、構図 `layout`、発話ごとの不足 `cues`、音の節目 `bed_changes`、測定条件。`review` が true なら要確認|
|`timeline.csv`|全体を 0.5 秒ごとに集計。時刻、面積、静止時間、人物、明暗、初出、音、優先点|
|`opening.csv`|最初の 90 秒までを 0.25 秒ごとに集計。短い映像では全長まで|

`still_pct` は露出差を引いた静止面積の平均、`still_over_pct` は連続 2 秒以上の静止面積の平均。`median_still_s` は各時点の静止時間の画面内中央値のうち最大の値、`longest_still_s` は最長。`person_moving_pct` は人物枠全体、`core_moving_pct` は上体領域の変化率。枠なしは空欄。`light_only` は区間内で照明だけが変わった候補がある時に 1。`brightness_pct` は画面輝度の平均、`brightness_delta` は 8 bit 値での最大変化。

`layout_s` は構図の継続秒、`place / people / objects / labels` は種類別の初出数。`mentions / missing` は物を言った数と絵が間に合わなかった数。`audio_dbfs` は小区間の dBFS の平均、`bed_change` と `speed_shift` は持続音と発話速度の変化候補。`units_s` は毎秒の発話量。`flash_pairs` は移動窓内の反転対数、`flash_pct` は回数上限を超えた区画の画面全体に対する比率を百分率で示す。いずれも区間内の最大値。`coverage` が 0 の行は直前の標本を持ち越した値。

## 自分で試す

```sh
python -m pytest -q test_boundaries.py
python examples.py samples 3 long
python verify.py samples checks --jobs 2 --long
python overview.py samples checks
python examples.py alternate 19
python verify.py alternate checks2 --jobs 2
```

`examples.py` は組み替えた 40 本の小さな映像と対応表を作る。`long` をつけると速度試験用の 20 分版も作る。`verify.py` は個別の結果と集計を出力する。長尺だけを測る場合は `--only-long`。`overview.py` は 5 本を連結し、候補 10 件の図を作る。試験用の出力は合計で 1 GB 程度の空き容量を見込む。
