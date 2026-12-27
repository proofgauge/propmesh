# 出どころと使用条件

このフォルダのソース・数値例・出力図は [MIT License](LICENSE)。外部の画像、3D素材、映像、学習用データを使っていない。入力例・比較用配置は examples.py、dress.py、plates.py で、形・面の色・照明・図の記号は model.py、studio.cpp、plan.py で生成した。寸法と閾値は配置を試すための設計値。特定の建物や出土品の実測値ではない。

|用途|道具と公開条件|扱い|
|---|---|---|
|探索・検証|[Python](https://docs.python.org/3/license.html) PSF License|標準ライブラリのみで配置と数値検証が可能|
|画像用の配列・組版|[NumPy](https://numpy.org/doc/stable/license.html) BSD 3-Clause、[Pillow](https://github.com/python-pillow/Pillow/blob/main/LICENSE) HPND|画像を作り直す場合だけ使う|
|レイの交差検査|[Embree 4](https://github.com/RenderKit/embree/blob/master/LICENSE.txt) Apache-2.0、[oneTBB](https://github.com/uxlfoundation/oneTBB/blob/master/LICENSE.txt) Apache-2.0|ローカルにある動的ライブラリを使用|
|コンパイル・並列描画|[GCC と libgomp](https://gcc.gnu.org/onlinedocs/libgomp/) GPL と GCC Runtime Library Exception、[GNU make](https://www.gnu.org/software/make/) GPL|任意の画像作成に限定|
|配置図の文字|[Noto CJK](https://github.com/notofonts/noto-cjk) SIL OFL 1.1|システムの日本語用 Sans を使用|

外部の実行形式、ヘッダー、書体は収録しない。比較ページには外部スクリプト、外部フォント、通信処理はない。
