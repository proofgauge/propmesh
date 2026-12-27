# 検査の再現

このディレクトリを作業場所にします。既存の結果を残したい場合は新しい作業コピーを用意します。検査は Blender 4.3.2、CPU、1920 × 1080、24 fps です。全比較では一時ファイルが十数 GB 以上になります。空き容量に余裕を持たせてください。

## 数十秒〜数分の検査

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python3 -m unittest -v test_steady
python3 smoke.py
blender -b --factory-startup -t 2 --disable-autoexec --python-exit-code 1 -P integration.py
```

単体検査では動きの符号、往復、遮蔽、反射率、空、sRGB、保存形式などを調べます。smoke は縮小した2場面の5枚を描き、再実行で0枚、描き直しで1枚だけ計算することと PNG のバイト一致を調べます。integration は実際のサンプル分布、開いている場面からの出力、動く物もカメラ移動もない場合の使い回しを調べます。

## 比較用の全計算

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
blender -b --factory-startup -t 4 --python-exit-code 1 -P make_test.py -- build chamber folio letter grove
blender -b --factory-startup -t 4 --python-exit-code 1 -P capture_test.py -- build probe chamber folio letter grove
blender -b --factory-startup -t 4 build/letter/scene.blend --python-exit-code 1 -P projection.py -- build/letter/cache
blender -b --factory-startup -t 4 --python-exit-code 1 -P capture_test.py -- build all chamber folio letter grove
python3 analyze.py chamber folio letter grove
python3 references.py build chamber folio letter grove
blender -b --factory-startup -t 1 --python-exit-code 1 -P benchmark.py -- calibrate grove chamber folio letter
blender -b --factory-startup -t 1 --python-exit-code 1 -P benchmark.py -- sequence grove chamber folio letter
python3 report.py
blender -b --factory-startup -t 4 --python-exit-code 1 -P exhibit.py -- chamber folio grove letter
```

- `make_test.py` は4場面を .blend に保存し、49コマ目だけ別の高サンプル手本を計算します。時間制限付きの実測 spp は Blender の最後の Sample 表示で確認します。EXR に記録される4096は上限です。
- `capture_test.py` の probe で中央付近と背景を用意し、all で全入力をそろえます。`analyze.py` で再構成と時間変化の検査を行います。1回目からやり直す時は別の作業コピーで実施してください。
- `references.py` は各場面に1プロセスずつ使います。49コマ目以外は最低12 spp かつ実時間124秒以上の独立した Cycles 計算です。足りない場合は別の乱数のパスを描いて、線形空間でサンプル数を重みに加算します。リファレンスの作成に新方式のキャッシュを使いません。複数時間を要します。完了した NPY と記録の組は次の実行で飛ばします。
- `benchmark.py` は CPU 1スレッドで49コマ目の新方式の連続描画費用を測り、通常側のサンプル数を計測に合わせて切り上げます。時間の計測には他のジョブで待たされた時間を含まない CPU 秒と、経過秒の両方を残します。描画済みの手本を開くのは両方の計測が済んだ後です。
- `report.py` が全384組の表示用 RGB を、動画圧縮前に比較します。検査に失敗した時は出力表を見て原因を直します。比較用コードは `build/` のデータを信頼します。方式や場面を変更した時は新しい作業コピーで計算してください。
- `exhibit.py` は Blender の VSE で横並びの動画を作ります。フル HD の元画像の各3×3画素を上段の1画素に割り当て、下段には元の640×360画素をコピーします。静止画では320×320の範囲を縦横2倍に複製します。変換はプレビューだけで、誤差計測には使いません。

## 同じ出力設定で1場面だけ使う例

```sh
python3 steady.py build/chamber/scene.blend --frames 1-96 --samples 1 --patch 12 --sparse --silhouettes --out example/chamber
python3 steady.py build/folio/scene.blend   --frames 1-96 --samples 1 --patch 14 --out example/folio
python3 steady.py build/grove/scene.blend   --frames 1-96 --samples 1 --patch 12 --silhouettes --out example/grove
python3 steady.py build/letter/scene.blend  --frames 1-96 --samples 1 --patch 7 --out example/letter
```

`--samples 1` は検査条件を固定します。実制作では外して予算に応じた自動選択を使えます。

CPU に余裕ができた時は、同じ場面を先頭から計算しているプロセスを動かしたまま、別の端末から `python3 references.py build grove --offset 1 --stride 2` を実行できます。さらに空きがある場合だけ、もう1つの端末で offset を2にします。同じ場面の補助プロセスは必ず stride を共通にし、offset を重複させません。末尾から別々のコマを受け持ち、先頭からの処理が近づいたら終了します。品質と検査条件は同じです。

動画を読み戻す検査も終わった後、資料を置いて `python3 package_preview.py` を実行すると、オフライン用 HTML、比較動画、拡大図、検査表、参照先と直し方を含む ZIP を作ります。

比較動画を作った後は次のコマンドで、Blender で動画を開き直して確かめられます。

```sh
blender -b --factory-startup -t 2 --python-exit-code 1 -P verify_movie.py -- chamber folio grove letter
```

動画の長さと fps を調べ、1、49、96コマ目を取り出します。下段の各列を、同じ列の三つの時刻の元画像と比較します。圧縮による差を記録し、対応する時刻が3候補の中で最も近いことを確認します。検査結果は qa/ の decoded.json で終わるファイルにあります。
