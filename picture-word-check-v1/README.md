# 画面と読み上げの校正

手元の MP4 を復号し、出す予定の文字、台本の画面用の行、箇所表、指定区間の音声を照合する。動画や台本を送信しない。見本は `preview/words.zip` のA4三枚。左列を上から下、次に右列の順で読む。

## 動作環境

Linux x86-64、Python 3.12、FFmpeg と libx264、libtesseract.so.5、英語と日本語の Tesseract 5 用学習データ、Chromium、DejaVu と Noto CJK のシステム書体を使う。試験映像を作る場合は eSpeak 1.48.15 も使う。Debian 系の構成例を示す。

```sh
sudo apt-get install ffmpeg libtesseract5 tesseract-ocr-eng tesseract-ocr-jpn chromium fonts-dejavu-core fonts-noto-cjk espeak python3-venv unzip curl
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
mkdir -p work
curl -fL https://alphacephei.com/vosk/models/vosk-model-small-en-us-0.15.zip -o work/voice.zip
unzip -q work/voice.zip -d work
export VOSK_MODEL="$PWD/work/vosk-model-small-en-us-0.15"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
```

音声を照合しない用途では音声モデルを省ける。独自のデータ配置では TESSDATA_PREFIX を traineddata があるフォルダに、ESPEAK_ROOT を espeak-data の親に設定する。モデルを取得した後はオフラインで実行できる。

## 一度試す

```sh
python examples.py clean3
python audit.py work/clean3/test.mp4 work/clean3/scenes.json work/clean3/script.json work/clean3/passages.json work/one --pdf
```

第5引数は空の出力先。終了値 0 は指定した全行が一致、1 は要確認の行あり、2 は入力・処理の失敗。判定は必ず終了値と results.json の双方を見る。summary.html は1ページで要確認行から40件まで、全件と文字単位の差分は results.json に残す。古代語は forms-01.html など6行ずつ。--pdf で同じ内容のA4 PDF を加える。出力には元の文字や画像の部分が入るため、実データの出力先は公開しない。

### 4つの入力

1. MP4 は表示方向を反映済みのフレームを用意する。先頭の映像・音声トラックを使う。
2. scenes.json は時間と位置を持つ画面表。秒は開始を含み終了を含まない。box は元映像の左上を原点に左、上、右、下の整数ピクセル。左右上下に余白を付け、字幕は1行1枠とする。同時表示にも別の id を使う。
3. script.json は id から表示用の screen と任意の読み上げ原稿 voice を引ける表。voice がある場合は対応する画面表で spoken を true にする。
4. passages.json は参照キーから画面に出す完全な文字列を引く。章節の表記も引用本文も同じ形式。空なら {}。実際の節の正しさは表を作る側で確認しておく。

次は 1280×720 の入力例。上から順に画面表、台本、箇所表。

```json
{
  "cues": [
    {"id":"a","start":0,"end":4,"text":"Genesis 1:3","box":[142,268,1138,418],"lang":"eng","passage":"p1"},
    {"id":"b","start":4,"end":8,"text":"One two three","box":[142,268,1138,418],"lang":"eng","spoken":true,
     "short":{"screen":"One two three","voice":"one two three four five"}}
  ],
  "protected":[{"kind":"person","start":0,"end":3,"box":[0,32,154,601]}]
}
```
```json
{"a":{"screen":"Genesis 1:3"},"b":{"screen":"One two three","voice":"one two three four five"}}
```
```json
{"p1":"Genesis 1:3"}
```

- lang は eng または jpn。grc、ell、heb、lat は原文と実際の字形を横に印刷する。機械判定で一致にしない。
- protected に人物 person、保護する物 object を時刻ごとに入れる。動く場合は区間を分割。保護対象がないと確認したときだけ空配列にする。欄がなければ「見る所」に残す。
- 事前に承認した短縮は short に元の発話と短い表示の両方を書く。画面・声がそれぞれの指定と一致して初めて短縮を認める。違う音声へのすり替わりを許すスイッチにはならない。

## 判定の読み方

| 表示 | 条件 |
|---|---|
| 合った | 指定した照合で差や不確実な値がない |
| ちがう | 文字・声・原稿・参照・表示秒数・位置・高さ等の差がある |
| 読めない | 無表示、低い明暗比、認識の信頼度不足、欠落、読み上げ取得失敗など。差もあれば flags に両方記録 |
| 見る所 | 古代語、保護枠の情報不足、申告範囲外の文字候補など |

画面はUnicode NFC、前後の空白除去、日本語OCRが文字間に補った空白の整理をして照合する。英字の大小、引用符、句読点を保存する。声は大文字小文字と句読点を区別しない。OCR と音声認識には正解文を渡さない。文字差の at は1からの位置、want は元、seen は読んだ文字。

時間は画面表の全区間について全フレームの輝度面を調べ、5画素以上で36階調超の変化があれば再認識する。連続表示の最長区間を 1 秒＋語数×0.3秒と比べる。日本語は仮名・漢字を各1単位とした保守的な目安。画面表にない候補は毎秒1回、別に探す。縦360pxで字高14px、明暗比4.5、下端12%を再生帯とする値はこの道具の初期設定。表示位置は検出された字の外接枠で見る。

## 検査の再現

```sh
python examples.py
python benchmark.py
python regression.py
python benchmark.py --time
```

examples.py は試験素材を work に生成する。採点キーは映像や入力表の外に置く。benchmark.py は原因まで一致した場合だけ検出として数える。正しい映像の「読めない」「見る所」も誤検出に含める。20分試験は別プロセスで起動し、モデルの読込からPDF保存までの経過時間を測る。試験素材の生成時間は含まない。結果は results/ 以下。

## 弱い所を影響の大きい順に

1. 数値は自作の試験入力に対する結果。実写、背景と重なる細字、圧縮の強い映像、多言語の音声で同じ精度や時間を保証できない。表外の短い表示、1文字だけの表外表示は見落とし得る。
2. 人物と物の領域は指定が必要。指定の漏れや実際より大きい枠は自動補正しない。電話の視認性も字高と輝度による近似。
3. 声は英語の合成音声で試験した。雑音、同音語、話者の重なり、音楽、数字と読みの表記差に弱い。台詞ごとの時間境界を合わせる必要がある。
4. 古代語は人が見るための比較紙。長い本文は短い行に分割して渡す。差がなかった行も公開可否の保証ではない。

## 今回の測定

| 組 | 入力 | 結果 |
|---|---|---|
| 誤り | 40件、160秒 | 40件を狙った原因で検出。「ちがう」38件、「読めない」2件。最後の1件は158.5秒での文字の変化 |
| 正常 | 3本、計30行、計120秒 | 誤検出0件。短縮を許可した発話1行を含む |
| 字形 | 3言語、6行 | 6行を目視対象にし、対照紙へ出力。人による正誤の判定はしていない |
| 時間 | 20分、1280×720、24 fps、28,800フレーム、240行中120行に合成音声 | 全行一致。CPUのみで、PDF保存と起動を含めた実経過 85.565 秒。複数コアを足したCPU使用時間 140.477 秒 |

CPU割り当ては4コア相当。時間試験は5秒ごとに4秒の表示と1秒の空き。年号120種と同じ短い英語の発話120回を交互に使い、120回すべて別々に復号・認識した。背景は図形、文字は固定位置。会話が連続する実写や4Kの測定値ではない。試験値の全行は [cases.csv](results/cases.csv)、採点は [detection.csv](results/detection.csv)、速度は [speed.csv](results/speed.csv) にある。
