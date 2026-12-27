# 出どころと利用条件

点の軌道、形状、模様、映像、効果音、部屋音、発声例、操作画面はこのフォルダのコードから生成しています。既存映像、写真、録音、曲、フォントデータ、外部素材、生成画像は収録していません。独自コードと生成データの利用条件は同梱の LICENSE です。下記の外部ソフトウェアは配布物に含めません。

| 使用した道具 | 利用範囲 | 利用条件 |
|---|---|---|
| Python 3.12.14 と標準ライブラリ | 表、音声区間、試験、配布 | [PSF License Agreement](https://docs.python.org/3/license.html) |
| NumPy 2.3.5 | 幾何、雑音、振動、FFT、実音の測定 | [BSD 3-Clause](https://numpy.org/doc/stable/license.html) と同梱依存物の表示 |
| Pillow 13.0.0 | 自作した姿勢の確認用 PNG | [MIT-CMU](https://pillow.readthedocs.io/en/stable/about.html#license) |
| GCC、GNU Make、OpenMP 実行環境 | ローカルの描画用ライブラリをビルド | [GPL](https://www.gnu.org/licenses/gpl-3.0.html)、該当ランタイムには [GCC Runtime Library Exception](https://www.gnu.org/licenses/gcc-exception-3.1.html) |
| Embree 4 | 三角形との交点と遮蔽 | [Apache License 2.0](https://github.com/RenderKit/embree/blob/master/LICENSE.txt) |
| FFmpeg と ffprobe 7.1.5、libx264 | 動画の圧縮、AAC、検査用の復号 | [FFmpeg の条件](https://ffmpeg.org/legal.html)。使用した実行ファイルは GPL 2以降の構成、[x264](https://www.videolan.org/developers/x264.html) は GPL 2以降。コマンドとして使用 |
| Node.js 24、unzip | ZIP 内の画面操作の回帰試験 | [MIT と同梱依存物の条件](https://github.com/nodejs/node/blob/main/LICENSE)、[Info-ZIP License](https://infozip.sourceforge.net/license.html) |

吸音率・体積・距離・運動のしきい値・音の高さ・減衰・体感上の優先度はすべて制作値です。室内の平均的な残響にはセービンの式、開放境界にはアイリングの式を参考にした計算を使います。個別の建築の測定データは使っていません。音色は短い減衰振動と帯域ごとの雑音、声は声帯の周期と口腔の共鳴を変える非言語の合成音です。リンクは利用条件の参照用で、実行中に接続しません。
