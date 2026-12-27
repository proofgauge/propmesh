# 時間に合わせて作る小編成の伴奏

秒数と気分を並べた JSON を受け取り、48 kHz ステレオの演奏を1本作る。録音素材や外部の音源ライブラリを使わず、CPU で音を合成する。各気分に旋律・和声の進み方・主奏の異なる3つの版がある。

## 初回実行

Linux、Python 3.12、C++17、make、FFmpeg と ffprobe（AAC、EBU R128 対応）が必要。このフォルダで実行する。

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
make
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python tests.py
python score.py example.json music.m4a
```

[入力例](example.json) は180秒。短い例は次のように書く。`seed` は0以上の整数。`seconds` は区間の長さで最小0.25秒、合計は最長3600秒。`version` は1〜3、省略時は1。

```json
{"seed":2719,"scenes":[{"seconds":12,"mood":"morning","version":1},{"seconds":18,"mood":"thought","version":2}]}
```

|mood|気分|3つの主奏の順|
|---|---|---|
|morning|静かな朝|笛、ハープ、弦|
|night|迫る夜|低弦、弦、ハープ|
|grief|悲しみ|弦、低弦、合唱|
|wonder|驚き|ハープ、笛、弦|
|thought|考える|ハープ、笛、弦|
|light|光がさす|合唱、弦、笛|
|end|終わり|笛、ハープ、弦|

## 声に合わせる

```sh
python score.py cues.json mix.wav --voice speech.wav
python score.py cues.json backing.wav --voice speech.wav --stem
```

`cues.json` は自分の表に置き換える。声は同じ長さのローカル音声を用意する。48 kHz への変換は自動。`--stem` で声の下を空けた伴奏だけを保存できる。各出力は個別に音量を合わせるので、同じ相対音量のまま別々に使うときは `conductor.accompany` の戻り値2本をそのまま使う。

- 休みの時刻が分かる時は `"pauses":[[11.4,12.3]]` のように開始と終了の秒を入れる。声も渡すと、指定した休みの中で実際に静かな所を探す。例の休みは動作確認用。自動検出だけで動かすには pauses を省く。
- 10 ms 刻みで前後約90 msが静かな位置を検出する。探索範囲は両隣の短い方の39%以内、最大2.5秒。休みがなければ元の時刻を守って `no pause` と報告する。全体の長さは変わらない。
- 全区間を同じ残響器に通し、前の音を次の区間に残す。発声中は声の周波数に合わせて伴奏を引き、さらに全体も下げる。出力は M4A または24 bit WAV。既存ファイルは上書きしない。`target` は既定 −23 LUFS、範囲 −46〜−18。極端な音量の声は先に整える。

## 再検査

```sh
python show.py
python contours.py
python voice_test.py
python endurance.py
```

`show.py` は新しい `listening` フォルダに全21曲を各30秒と通し1本、`voice_test.py` は小音量の発声試験2本を作る。再実行時は出力先の重複を避ける。`endurance.py` は20分を2回作り、照合後に一時音声を片付ける。時間に比例してメモリーが増える。20分の検査には一時保存用に約461 MBが必要。

[検査表と限界](検査.md) · [音の出どころ](SOURCES.md) · [直し方](直し方.md) · [利用条件](LICENSE)
