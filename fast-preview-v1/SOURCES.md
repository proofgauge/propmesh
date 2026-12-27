# 出典と利用条件

図形、材質、撮影設定と音はコードで作りました。外部の録音、写真、学習用画像、音楽、フォントのファイルを素材として収録していません。

|対象|参照先と扱い|
|---|---|
|下見の基本部分|同じリポジトリの [shot-chooser-v1](https://github.com/proofgauge/propmesh/tree/4aeaa3ac1dbfa01ba94653c946ffa1ba4839fff5/shot-chooser-v1) の自作コードを改訂。MIT。GLB解釈、座標、例の入力と撮影設定を引き継ぎ、スキン、時間処理と描画を拡張。|
|回廊、街路など|[medieval-v1](https://github.com/clarityframework/bible-props/tree/588ba83075f9c8d352d9232f481d8f0d2910acf0/medieval-v1)、[中庭](https://github.com/clarityframework/bible-props/tree/2d1602e248d11419386497216188e38e1f7fcada/governor-court-1c-v1)。公開済みのコード生成試料。ローカルの比較用に固定版を取得。|
|人物|[soldier-1c-v1](https://github.com/proofgauge/morphstage/tree/24ceb7374f07c72cd2e821e694d6f3d5b89c82cc/soldier-1c-v1) の3体。既存のコード生成物。元コードはMIT、人体表面はGNM 4.0由来、Apache 2.0。骨・重みと動きを追加する時も、取得したNOTICE.md、Apache-2.0.txtを同じフォルダに保持。人物GLBの再収録なし。|
|校正試料・音|samples.py の箱と plan.py の基音・倍音・フォルマントで合成した母音。発声の時刻を調べるための自作信号。|
|目視|[Cleveland Museum of Art](https://www.clevelandart.org/open-access) の公開APIでCC0を確認した1991.233、1977.99、1981.14、1940.560、1990.120、1987.130。陰の中の人物、回廊の明暗差などを観察。画像の流用なし。|
|ファイル仕様|[glTF 2.0 仕様](https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html)。データの並びとアニメーション補間。|
|演算と画像入出力|[Embree 4](https://github.com/RenderKit/embree) Apache 2.0、[NumPy](https://numpy.org/doc/stable/license.html) BSD、[Pillow](https://github.com/python-pillow/Pillow) HPND、[GCC](https://gcc.gnu.org/onlinedocs/libgomp/) OpenMP ランタイムはGPLとRuntime Library Exception。|
|動画と比較|[FFmpeg](https://ffmpeg.org/legal.html) の libx264 対応 GPL ビルド、[Blender](https://www.blender.org/about/license/) GPL を独立したプロセスで実行。外部プログラムやライブラリのバイナリは含めない。再配布時は採用した版の条件と動画形式の権利を別途確認する。|
