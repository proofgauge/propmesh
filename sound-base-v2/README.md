# 遠い町・人のざわめき・雨

48 kHz ステレオの合成音。録音とネット接続は不要です。[試聴用 ZIP](preview/sound.zip) をすべて展開し、まず `index.html` を開くと、名前を伏せた音を10問、順不同で聞けます。始めは再生機の音量を下げてください。答えと正解数は最後に表示します。回答の保存・送信はありません。

**人の耳では、まだ。** 初めて聞く人が10問中8問を当てられるかは未確認です。以下は計算結果と試聴用の資料です。

|旧 / 新|聞き所|時間と図|
|---|---|---|
|01 / 02|遠い町。ひづめ、子どもの呼び声、水くみ、石うす、犬、木づち、戸の順に一巡|[9件の時刻](results/town30.csv) ・ [図](results/town.png)|
|03 / 04|0、7.5、15、22.5秒から4、12、40、150人。近い2～3人の発音と、後ろの息、笑い、せき|[声ごとの時刻](results/people30.csv) ・ [図](results/people.png)|
|05 / 06|新版は0、10、20秒から屋根、地面、水たまり。旧版は一種類。最初の山は25.30秒|[粒ごとの時刻](results/rain30.csv) ・ [図](results/rain.png)|

全6本が30秒、192 kbps MP3。前後の組ごとに復号後の音量が一致しています。切替は0.5秒重ねています。図の上段は旧版、下段は新版。線は40ミリ秒ごとの左右合算 RMS を −61～−12 dBFS で表示し、下の図は明るいほどその周波数が強いことを示します。上部のラベルは新版の目安です。[復号後の数値](results/pairs.csv)

## 音を作る

Python 3.12 と FFmpeg 7.1.5 で確認しました。`ffmpeg`、`ffprobe`、libmp3lame と ebur128 フィルターを使える環境でこのフォルダに移動します。既存の出力ファイルは上書きしません。

```sh
python -m pip install -r requirements.txt
python sound.py town.json town.wav
python sound.py soft.json voices.mp3
python sound.py rain.json rain.wav
```

- [町](town.json) の count は通りの奥で話す人の密度に効きます。物音の順は seed で変わります。木づちの連打、ひづめの一連の足取りはそれぞれ1件です。
- [ざわめき](soft.json) の people は0～300の人数、または count と changes の組です。各 at は先頭からの秒、state は quiet、talk、rise、fade は移行秒数で既定1.75、最短0.36。移行期間が重ならない順に並べます。
- [雨](rain.json) の surface は roof、ground、puddle のいずれかです。rain は1秒あたりの粒数の基準で0～280、0で無音です。時刻で発生率が変わります。
- seconds は0.1～600秒、seed は非負整数です。room を null にすると直接音を出します。動作音と残響を合わせる例は [example.json](example.json) にあります。

```python
from ambient import ambience, people
log = []
street = ambience("town", 60, seed=1205, events=log)
crowd = people(20, 40, seed=272, changes=[{"at": 8, "state": "quiet"}, {"at": 14, "state": "rise"}])
water = ambience("rain", 130, seed=1204, surface="puddle")
```

配列は左、右の順で形は (標本数, 2)、float32 です。people 直接呼び出しで JSON と同じ声を作るには JSON の seed に231を足します。声の記録は話者順に追加されます。時刻順にするには sorted(log) を使ってください。

## 検査結果

|確認|測定値|
|---|---|
|町|最初の20秒の音量差は4.02から16.03 dBへ。10分で[167件](results/lane.csv)、[分ごと](results/minutes.csv)に16～17件、任意の連続60秒では15～19件。種128通りで順に重複なし|
|声|同じ種272で各7.5秒の RMS は4人から順に −42.87、−39.39、−37.08、−35.01 dBFS。10分版は134秒で静まり、182秒で高まり、222秒で通常に戻ります。静かな部分と高まった部分の差は全人数で16 dB超。時刻表は [4人](results/voices4.csv)、[12人](results/voices12.csv)、[40人](results/voices40.csv)、[150人](results/voices150.csv)|
|雨|[強さの節](results/storm.csv) の間は20.71～59.03秒。10分で同じ21,657粒の落下時刻を使い、[屋根](results/roof.csv)、[地面](results/ground.csv)、[水たまり](results/puddle.csv) の響きを比較|
|[10分連続を8条件](results/soak.csv)|各1,199区間で重複0。各59,961窓で急変0。最大変化は町の3.64 dB。最大隣接標本差0.123未満。クリップ0|
|[旧版との比較](results/unchanged.csv)|変更対象を含まない全42例。生の浮動小数点波形、24 bit WAV、MP3 の126個、190,734,888バイトすべて一致|
|従来の検査|[環境音8種を各10分](ten_minutes.csv)、[47例の音量](results/levels.csv)、[開始と停止](results/sync.csv)、[画とのずれ](results/frames.csv) を再測定。開始最大0.097コマ、停止最大0.064コマ。従来8件と追加5件の単体テスト合格|

重複は左右の生波形を1秒ずつ、0.5秒刻みで完全一致検査しました。急変は両チャンネルの400ミリ秒の平均二乗を10ミリ秒ずつずらし、隣り合う窓で6 dB超の差と定義しました。先頭と末尾も含めます。町の20秒の音量差はこの窓の最大と最小の差です。従来の検査では別の種で1秒ずつの相関と継ぎ目も確認しています。

## 再現

```sh
python -m unittest -v
python soak.py
python endurance.py
python examples.py new-set
python timeline.py new-set
python -m pip install matplotlib==3.10.8
python preview.py
git clone --single-branch --branch delivery-sound-base-v1 https://github.com/proofgauge/propmesh.git ../base-copy
python compare.py ../base-copy/sound-base-v1
```

new-set と base-copy は新しいフォルダ名を使います。比較対象の版は [出典](SOURCES.md) に記載しています。検査は同じ名前の表と試聴 ZIP を更新します。旧版の例の検査表は new-set の中にできます。長時間の検査は3プロセスで実行します。

## まだ弱い所

1. 人による聞き分けの点数がありません。近い少人数の母音と子どもの呼び声には合成らしい響きが残ります。言葉や個人の声の再現には使えません。
2. 町の出来事は一巡ごとに七種が入ります。ひづめだけで動物の種類を断定するのは困難です。雨の面は三つの代表例で、屋根材の個別指定はありません。
3. 完全一致の検査は短い似た音を全て検出するものではありません。町と雨は全体を生成してから分割するため長尺では長さに比例してメモリが必要です。

[直し方](直し方.md) ・ [出典と条件](SOURCES.md)
