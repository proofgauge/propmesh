2026-12-27T03:36:07Z
8dcd501a

## 現状

Blender 4.3.2 で4種類の場面を生成。固定背景の照明補正、カメラ移動時の再投影、前後の動きの照合、時間推定、再開に対応。全コマの計測中。途中のキャッシュは build/ に置き、ソースだけで再生成できる。下の順で実行。

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python3 -m unittest test_steady
python3 smoke.py
blender -b --factory-startup -t 4 --python-exit-code 1 -P make_test.py -- build chamber folio letter grove
blender -b --factory-startup -t 4 --python-exit-code 1 -P capture_test.py -- build probe chamber folio letter grove
blender -b --factory-startup -t 4 build/letter/scene.blend --python-exit-code 1 -P projection.py -- build/letter/cache
python3 references.py build chamber folio letter grove
blender -b --factory-startup -t 4 --python-exit-code 1 -P capture_test.py -- build all chamber folio letter grove
python3 analyze.py chamber folio letter grove
blender -b --factory-startup -t 1 --python-exit-code 1 -P benchmark.py -- calibrate grove chamber folio letter
blender -b --factory-startup -t 1 --python-exit-code 1 -P benchmark.py -- sequence grove chamber folio letter
```

次は4場面の誤差と動きの境界の確認、比較動画、検査表と操作資料。基準画像はフレーム49を別に計算。Cycles のログで実測サンプル数を確認する。
