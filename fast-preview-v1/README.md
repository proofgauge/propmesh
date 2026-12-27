# CPU で動く下見用レンダラー

展開した見本の index.html で1分の動画、下見と Blender Cycles を並べた10枚、検査用画像を確認できます。撮影案の確認向けで、既定の幅は640。動画に入る短い音は同期を検査するための合成母音です。

## 組み立て

[fast-preview-v1](https://github.com/proofgauge/propmesh/tree/delivery-fast-preview-v1/fast-preview-v1) に移ります。C++17、OpenMP、Embree 4 の開発ファイル、CPython 3.11以上、NumPy と Pillow、動画用に FFmpeg と ffprobe を使います。Python とネイティブライブラリのビット数を揃えます。

### Linux

Debian 13 では g++、make、libembree-dev、python3-venv、ffmpeg を導入した環境で実行します。

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install 'numpy>=1.26' 'Pillow>=10.1'
make
export OPENBLAS_NUM_THREADS=1 PREVIEW_WORKERS=4
python samples.py
python timeline.py example/demo.json out/check.mp4 --passes
```

libembree4.so.4 と異なる構成では `make EMBREE=-lembree4` または下の CMake を使えます。最初の試験は同梱の3つの箱だけで2秒。外部モデルの取得は不要です。

### Windows x64

Visual Studio 2022 の C++ デスクトップ開発用ターミナルで CMake と Python が使えるようにします。公開の Embree 4 SDK の展開先を例では C:\embree とします。ffmpeg.exe と ffprobe.exe が PATH にあり、libx264 と AAC が使える構成を選びます。

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install numpy Pillow
cmake -S . -B build -A x64 -DCMAKE_PREFIX_PATH=C:/embree
cmake --build build --config Release
Copy-Item 'C:\embree\bin\*.dll' 'build\Release\'
$env:PREVIEW_WORKERS='8'
.\.venv\Scripts\python.exe samples.py
.\.venv\Scripts\python.exe timeline.py example/demo.json out/check.mp4 --passes
```

embree4.dll が依存する TBB が別配布の構成では、そのランタイムDLLも preview.dll と同じフォルダに置きます。Windows 手順は実機未確認です。

## Python で1枚

```python
import json
from pathlib import Path
from engine import Library, Scene

s = json.loads(Path("example/demo.json").read_text())["setups"]["blocks"]
lib = Library("example")
with Scene(lib, s["items"]) as screen:
    a = screen.draw(s["camera"], s["light"], t=0, size=(640, 360))
    a.save("out/still")
    print(screen.mapping)
```

出力は RGB PNG と NPZ。左上原点で列が右、行が下、配列は高さ×幅です。depth は光軸方向の距離 m で空は0、object はノードごとの uint32、person は入力の人物番号 uint16、0 は人物以外。flow は現在見える点の現在位置から前コマの投影位置を引いた x,y の画素差です。sun は直射の見え方0～1です。カットの先頭は cut=True で移動量をリセットします。遮蔽が解けた点でも前コマの幾何位置を投影します。

## 場所と声を入れ替える

- example/demo.json を複製します。setups の items に file、at、yaw、任意の一様 scale を書きます。人には1～65535の person を付けます。GLB内の名前付きアニメーションは animation、speed、offset 秒、loop で指定できます。無名クリップには0から始まる番号を文字列で渡します。GLB と WAV は JSON からの相対パスです。
- 距離は m。GLB の (x,y,z) を (x,−z,y) に直してから配置。上は+Z、yaw は+Z回りの度。camera は eye から aim を見る透視投影。mm は焦点距離、sensor はセンサーの横幅で既定36 mm。to を省くと固定です。to に終点 eye、aim、mm の一部を置くと滑らかに移動します。
- light の sun は光源に向かう方向。color は太陽、sky は空の線形RGB。radius は太陽の角半径の正接。点光源の lamp は位置、power は1 m先で面が正対した時の線形RGB。ao は近くの遮りによる暗さの強さです。
- cuts の at を声の時間軸での絶対秒、setup を構図のキーにします。先頭は0秒、end は終了時刻。カットは最寄りのフレーム、voices の at は最寄りの音声サンプル。各声には file、任意の gain を指定します。入力音声は48 kHz・モノラル・符号付き16 bit PCM の WAV。voices を省くと無音です。長い時間では --passes を省いてディスク使用量を抑えられます。
- スクリプトは入力ごとに1つの Library を作り、同じパスは初回だけ読みます。組み上げた Scene は使用順で既定10個、上限は max_scenes。プログラムからは同じ Library を使い回します。入力は手元で信頼できるファイルに限ります。

## 再試験

```sh
python get_examples.py --online
python samples.py
python plan.py
python -m unittest -v test_preview
python measure.py
python timeline.py fixtures/minute.json out/minute/one.mp4
python timeline.py fixtures/long.json out/long/full.mp4
python verify_media.py
blender -b -t 3 --factory-startup --python-exit-code 1 -P reference.py
python compare.py
python package_preview.py
```

最初の行は公開の固定版の試料と利用条件を約210 MB取得してハッシュを確認します。同じファイルが fixtures/ にある時は --online を外せます。比較用に Blender 4.3.2 のコマンドと内蔵 glTF 読込機能を使用。比較の画像は comparison/ に保存します。記録した値は [速度と精度](計測.md)、調整は [直し方](直し方.md)、[制約](弱い所.md) と [出典](SOURCES.md) にまとめています。
