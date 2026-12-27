2026-12-27T03:36:07Z
8dcd501a

## 現状

Blender 4.3.2 で4種類の場面を生成。パスの読み出し、固定背景の照明補正、前後の動きの照合、再開可能な出力を実装。検証中。最終比較、配布用見本、検査表と操作資料はまだ含まない。

```sh
blender -b --factory-startup -t 4 --python-exit-code 1 -P make_test.py -- build chamber folio letter grove
blender -b --factory-startup -t 4 --python-exit-code 1 -P capture_test.py -- build probe chamber folio letter grove
python3 steady.py build/chamber/scene.blend --frames 48-50 --budget 3 --device CPU --out build/example
```

次は4場面の誤差と動きの境界を検査し、全コマと比較用の出力を作る。基準画像はフレーム49で別に計算する。Cycles のログで実測サンプル数を確認する。
