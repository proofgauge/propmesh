# 音の出どころ

|対象|出典と利用条件|使用範囲|
|---|---|---|
|旧版、入出力、共通処理、従来の検査|[sound-base-v1](https://github.com/proofgauge/propmesh/tree/2fa9952c5c303d2adf6c6241254da7fbc46ad4e1/sound-base-v1) の MIT ライセンス。許諾表示を [LICENSE](LICENSE) に保存|同じプロジェクトのソースを複製。旧 ambient.py は original.py に名前を変えてそのまま保存。sound.py は人数指定の拡張だけを追加|
|町の物音、非言語の声、雨、試聴音と図|本フォルダの計算合成と測定結果。MIT|乱数、減衰する振動、帯域雑音、声道近似、再帰フィルター。録音、言語コーパス、既製の効果音、写真は使っていない|
|数値処理|[NumPy](https://numpy.org/doc/stable/license.html) と [SciPy](https://github.com/scipy/scipy/blob/main/LICENSE.txt) は BSD 系|計算用。ライブラリ本体は同梱しない|
|音量、復号と符号化|[FFmpeg](https://ffmpeg.org/legal.html) は使用ビルドにより LGPL / GPL。[ebur128 フィルター](https://ffmpeg.org/ffmpeg-filters.html#ebur128-1)|実行ファイルを外部コマンドとして利用。プログラムを再配布しない|
|図|[Matplotlib](https://matplotlib.org/stable/project/license.html) は独自の PSF 互換ライセンス|音声配列のグラフを出力。実行時にのみ使用|
