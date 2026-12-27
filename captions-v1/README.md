# 英語の字幕と音声の照合

正しい英語の表記を保ち、手元の声に合わせて SRT と WebVTT を作る。音声をそのまま文字起こしして採用する機能はない。[見本](preview/captions.zip) の中に3組の字幕と A4 一枚の試験結果がある。

## 動かす

Linux x86-64、Python 3.12、FFmpeg、DejaVu Sans、requirements.txt のパッケージ、展開済みの **vosk-model-small-en-us-0.15** を使う。試験音声の生成に限り eSpeak 1.48.15 の共有ライブラリ libespeak.so.1 と en-us データも用意する。モデルの入手元と利用条件は [出典.md](出典.md)。通信や鍵は不要。Python の検索先と外部コマンドを用意した環境でこのフォルダに移る。依存パッケージを手元の wheel から入れる例も示す。

```sh
python -m pip install --no-index --find-links /path/to/wheels -r requirements.txt
export VOSK_MODEL=/path/to/vosk-model-small-en-us-0.15
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python example.py short
python captions.py work/short/source.json work/short/voice.wav work/test
```

通常の原稿なら次の形。第3引数は空の出力先。ファイル名に空白がある場合は引用符で囲む。音声はローカルの WAV など FFmpeg が読めるファイル。先頭の音声トラックを使う。

```sh
python captions.py source.txt voice.wav output
python captions.py source.json voice.wav timed --word-times clock.json --names protect.txt
```

書体が異なる時は --font で TrueType ファイルの場所を指定する。--model は環境変数の代わりに使える。外部へ渡したくない原稿、音声、秒表、出力は手元に保つ。

## 入力の形

UTF-8 のテキストは英語1文1行を推奨する。空行は区切り。行内の一部の文末でも分割する。厳密な発話単位を指定する時は JSON 配列を使う。例は形式説明用で、実際の開始秒を入れる。

```json
[
  {"type":"speech","text":"Listen to the next line."},
  {"type":"reference","text":"Genesis 1:3."},
  {"type":"scripture","text":"“Let there be light.”"},
  {"type":"sound","text":"[Two knocks]","start":8.1,"end":9.6}
]
```

- speech は通常の発話。reference は書名と章節、scripture は曲がった二重引用符で囲んだ引用、sound は角括弧の説明。括弧や綴りは入力に含める。規約違反は報告する。sound の区間には発話を重ねない。
- 音と文字の対応には空白区切りの語を使う。表示用と別の読みが必要なら同じ行に `"readings":{"1":"three sixteen"}` のように0始まりの語番号と英語を付ける。保護語表 protect.txt は改行で分けた固有名、熟語の一覧。複数語の名称は自動判定に加えてここで保護できる。
- 任意の秒表は `[{"word":"Listen","start":0.31,"end":0.65},{"word":"to","start":0.65,"end":0.81}]` と同じ形で、音の説明以外の全語を元の順で並べる。秒、開始を含み終了を含まない。句読点・大文字まで入力どおり。数値と文字が正しければ秒表を優先し、音声照合も行う。不正な行は invalid_clock として知らせ、推定時刻を残す。
- text の前後の余白や行内の改行は受け付けない。字幕の折り返しには単一の区切り空白を使う。複数空白の位置では切らない。元の各行について字幕の行・ブロック境界を空白に戻して全字を比較する。<、>、& は表示形式でエスケープし、読み戻した文字で検査する。

## 判定を読む

- 終了値 0 は PASS、1 は FAIL、2 は入力か処理の失敗。FAIL の字幕は仮出力。原稿だけにある文も削らないので、推定位置の時刻や表示速度が不正になることがある。2 の場合は出力を使わない。
- verdict.pdf は合否の1ページ。result.json は全エラー、words.json は入力内の位置と単語の秒、evidence.json は元の文字、認識候補、複数の読み、行・字幕・間の記録。words.json の時刻は秒、ほかの JSON の時刻は原則ミリ秒。行番号は1始まり、文字位置と内部の unit 番号は0始まり。
- 音声の自由認識 open と、入力中の語句と未知語を候補にした guided を別々に実行する。全体の語列を挿入・削除・置換で対応付ける。音量から見つけた発話の始まりと語の認識秒を使い、対応不明の語は前後から補間して印を残す。既に前後の語が対応する発話だけ、局所的にも照合する。
- script_only は原稿だけ、audio_only は音声だけ。word_mismatch は語の差、clock_drift は時刻の差。recognition_variant は片方の仮説との差で、期待した読み・自由認識・候補付き認識の順。再照合の前の結果は prior_guided と local_recheck に残す。PASS でも認識の異同は evidence.json の notes を確認する。差の候補が一つでもあれば止めたい時は --strict を付ける。
- 字幕は単語と保護境界を保ちながら候補を動的計画法で比較し、読点、節の境、行の長さを考慮して分ける。調整方法は [直し方.md](直し方.md)。

## 試験を繰り返す

```sh
python regression.py
python example.py
python benchmark.py
```

音声と正解表を work 内で作る。一般例、名前と章節、20分の音声、欠落2種を含む負例の4組。名前の組だけ秒表を与える。採点用 truth.json は音声の合成時に記録し、字幕処理には渡さない。単語イベントが結合された短い機能語は試験用の秒表でのみ補間する。文の開始は各文を WAV のどのサンプルに挿入したかで採点する。

[集計](results/results.csv)・[開始時刻全件](results/onsets.csv)・[50名と20箇所](results/spelling.csv)・[意図した差](results/differences.csv)。負例は FAIL で正常。余分な文の認識内容には誤りがあっても、差の位置は正解表の前後の発話に挟まれることを確認する。時間はプロセスの起動から帳票保存まで。CPU は4コア相当で、経過秒とコアの合計使用秒を別記。語の候補数と秒数は実行環境や並列処理で少し変動する。

## 弱い所（大きい順）

1. 音の重なる複数話者、音楽、訛り、未知名では照合に偏りが出る。候補付きの再認識は原稿に引かれやすく、似た音の置換を見落とすことがある。自由認識には短い語の誤報も多い。名前の検査は文字と分割の正確さで、発音の採点ではない。
2. 開始ずれの試験は無音のある合成音。20分の例は日常語の組み合わせ。連続する生の会話では単語の精度や複数文の境界を同じ値で保証できない。
3. 章節の読み方は数字を順に読む形が基本。特殊な略記、複数語名、省略や書名の別読みは追加指定が必要。字形は指定した書体での検査。背景色、映像と顔の重なり、各プレーヤーの空白処理は検査外。
