# 音の土台

時刻をフレームで指定して、環境音、動作、群衆、単発の楽器音を組み立てる。48 kHz、2チャンネル。合成に録音やオンラインサービスは使わない。番号付きの試聴ファイルを別に用意し、コードには音声を含めない。

## まず一つ作る

このフォルダで実行する。Python 3.12と、`ffmpeg` と `ffprobe` を使う。動作確認は Linux、FFmpeg 7.1.5、libmp3lame と ebur128 フィルターがある環境。出力名は未使用のものを選ぶ。

```sh
python -m pip install -r requirements.txt
python sound.py example.json example.wav
python sound.py example.json example.mp3
python -m unittest -v
```

[設定例](example.json) は8秒。15コマ目に木戸が動き、43コマ目に止まる。後に布、杯、ペンの音が入る。書き出し後に復号して音量、真ピーク、クリップ数と適用した利得を表示する。声を重ねるときは `python sound.py example.json output.wav --voice input.wav`。先頭を合わせ、短ければ無音を足し、長ければ指定時間で切る。声のある帯域だけ背景を優先的に下げる。入力の声に対しては前後の短いフェードと一定の音量調整を行う。

|指定|意味|
|---|---|
|`seconds`、`fps`、`seed`|全長0.1～600秒、基準コマ数、0以上の整数。分数レートは文字列 `"30000/1001"` も使える。0コマ目が先頭|
|`bed`|`kind` は `garden` 夜の園、`dawn` 朝の鳥、`lake` 湖岸、`sea` 海、`rain` 雨、`town` 遠い町、`quiet` 石室の静けさ、`wind` 荒れ野。`wind` は風速 m/s、`rain` は1秒当たりの雨粒発音数、`count` は町の人数、`gain_db` は重ねる前の利得。省略で無音から始める|
|`people`|聞き取れる単語のない群衆の人数0～300。乱数で母音域、長さ、息、音高、左右の位置を変える。単語データはない|
|`cues`|`kind` と `frame` は必須。`mass` は kg、`speed` は0.25～4倍、`pan` は左−1～右+1、`gain_db` は−80～24 dB。木戸と転石は `stop_frame` で停止時刻を優先する|
|`room`|`hall` 石の広間、`small` 小部屋、`outside` 屋外。`null` で直接音だけ。寸法指定は `size` が幅・奥行・高さの m、`walls`、`floor`、`ceiling` は `stone`、`wood`、`cloth`、`earth`、`lime` から選ぶ|
|`duck_db`、`target_lufs`|声の帯域の抑制量0～24 dB、全体の目標−59～−18 LUFS。既定13 dBと−23 LUFS。ピークの余裕を優先し、目標に届かない場合は出力値を確認する|

物音は `door` 木戸、`stone` 転がって止まる石、`cloth` 布、`paper` 紙、`parchment` 羊皮紙、`pen` ペン、`cup` 杯、`coin` 金貨、`chain` 鎖、`fire` 火のはぜ。楽器は `lyre` たて琴、`horn` 角笛、`bell` 小鐘。`hz` は楽器の基準周波数。1回の呼び出しにつき単音。

## 試聴と検査

```sh
python examples.py set
python timeline.py set
python endurance.py
```

`set` は新規フォルダ。01～10が試聴問題、11～20が屋外、21～30が広間での別条件、31～38が環境音各20秒、39～41が4・22・83人、42～44が同じ杯の屋外・小部屋・広間、45～47が楽器。声を重ねた2点も作るには `python examples.py set_voice --voices first.wav second.wav` とする。各2～30秒の音声を指定する。別添の48と49は検査用に計算合成した声と雨・海。試聴専用の声は同梱していない。

初見の人に01～10と [回答用紙](choices.csv) と物音の選択肢だけを渡す。`choice` に英語の識別子を入れたコピーを `python score.py answers.csv` で採点する。8個以上の正解を判定の目安とする。回答前には番号と対応する検査表を見せない。

[測定結果と制限](RESULTS.md) ・ [出典](SOURCES.md) ・ [変更手順](直し方.md)
