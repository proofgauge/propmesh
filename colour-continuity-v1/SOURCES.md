# 根拠と利用条件

画像と試験用の変化は samples.py で手続き的に生成。背景、人物、器、布、船、天体は単純な描線と面を組み合わせた。外部の写真、実在人物の資料、学習済みモデルは使っていない。図の字体は実行環境の既存のものを使用し、見つからなければ Pillow の既定字体を使用する。フォント本体は配布しない。

| 用途 | 資料と扱い |
|---|---|
| 色の変換 | [CSS Color 4の色変換](https://www.w3.org/TR/css-color-4/#color-conversion-code) で扱うsRGBの伝達関数とXYZの考え方。D65の基準白は0.95047、1、1.08883。色差は同じ白色点でのCIELAB空間のユークリッド距離。CSSで使うD50への変換は行わない。数式と定数を使い独自に実装 |
| 表形式 | [LUTの入出力](https://opencolorio.readthedocs.io/en/latest/guides/authoring/transforms.html) の考え方を参考に、赤の変化が最も速い3D Cubeの格子を生成。係数はこの道具独自のもの |
| 合成 | [Blender 4.3 Mix](https://docs.blender.org/manual/en/4.3/compositing/types/color/mix/mix_color.html) の演算。実行結果を画像で照合。閾値や合否の見本は独自に作成 |

## 使う道具

| 道具 | 利用条件 |
|---|---|
| [Python](https://docs.python.org/3/license.html) | PSF License |
| [NumPy](https://numpy.org/doc/stable/license.html) と [SciPy](https://github.com/scipy/scipy/blob/main/LICENSE.txt) | 修正BSD系。バイナリの同梱ライブラリには各条件 |
| [Pillow](https://github.com/python-pillow/Pillow/blob/main/LICENSE) | HPND |
| [PyPNG](https://pypi.org/project/pypng/) | MIT |
| [OpenEXR](https://github.com/AcademySoftwareFoundation/openexr/blob/main/LICENSE.md) | BSD-3-Clause |
| [Blender](https://www.blender.org/about/license/) | GPL。任意の合成試験用。実行ファイルは同梱しない |

このフォルダの独自コードは [MIT](LICENSE)。上記ライブラリは環境側で用意する。インターネットへの問い合わせ、認証、外部サービスは使わない。
