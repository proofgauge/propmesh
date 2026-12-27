# Scene Doctor　撮影前の場面検査

GLBとカメラを読み、計算で気になる箇所を探す。GPUや画像認識モデルは使わない。`report.json` に種類、対象、測定値、しきい値、3D位置、画像位置、直し方を記録し、`view.png` に番号と丸を付ける。橙色の塗りは重なりを検出した画素。結果の `limitations` は省略した検査と近似を示す。

## まず試す

Linux、Python 3.12、NumPy 2.3、Pillow 13、C++17、make で確認。フォルダ内で実行する。日本語の表示にはインストール済みの Noto Sans CJK が使える。見つからない環境では画像を英文略号表示にし、日本語の説明はJSONに残す。

```sh
make
python fixtures.py sample.glb --inject FLOAT
python inspect_scene.py sample.glb --out report
python inspect_scene.py sample.glb --sidecar camera.json --out another
```

1例目は机から浮く杯。指摘があると終了値1、指摘がなければ0。画像とJSONは出力のたびに同名で更新する。`--finding 2` で2番目を重点表示できる。丸の中心は上左を原点とした画像座標。画面外の印だけ枠内へ寄せる。

### 自分の場面に使う

1. Blenderなどからバイナリ glTF 2.0 をメートル単位で書き出す。三角形、外部参照なし、カメラは透視投影。固有名を避けた一意のノード名を付ける。1つのノードに複数の材質を含められる。
2. `python inspect_scene.py room.glb --sidecar camera.json --frame 12 --out review`。内蔵カメラがある場合は、[入力例](camera.json)の `camera` を省略すると最初の透視カメラを使う。入力表の座標は Z 上、+Y が奥、単位 m。GLBの (x,y,z) は (x,−z,y) に変換する。縦画角 `vfov` と傾き `roll` は度。`--frame` は0始まり。
3. [入力項目](INPUT.md)を使い、人物の部位、机などの支持面、接地期間、関節、想定する接触を指定。部位の意味が分からないときは未検査項目が残る。自動判定の前に `checked` と `limitations` を読む。
4. [しきい値](limits.json)をコピーして必要なキーだけ残し、`--limits custom.json` で指定する。例えば `{"floor_mm": 7}` なら上下の差が7 mmを超える場合に報告する。

## 検査と再現

```sh
python test_local.py
python suite.py results
python suite.py independent --first 51003
python fixtures.py dense.glb --million --inject CLOTH_HIT
python inspect_scene.py dense.glb --out heavy
```

出力先は新しい名前を使う。試験用GLBは室内、人物3体、机、椅子、小道具、4種の背景を数式で構成した。30種の異常をそれぞれ異なる2つの乱数で作り、別の60場面を正常例にした。正常例にも壁の向こうで互いに交差する不可視の物体を置く。ファイル名はすべて同じで、検査側に正解は渡さない。異常の種類が一致した場合だけ検出とする。正常例は1件でも指摘が出ると誤停止とする。

- [標準試験](cases.csv) と [別の乱数](independent.csv) の1～60行が故障、61～120行が正常。121～123行はそれぞれ100万三角形を超える追加試験。秒数はGLB読み込みから画像・JSON保存までの経過時間。検査用の模型の作成、プロセスの起動、コンパイルは含まない。
- 5件の単体検査で ±5 mm の境界、隠れた交差2件、実際の内蔵カメラと移動チャンネル、壊れたヘッダを確認。既存の62件も通過。試験で作った静止モデルと移動チャンネル付きの2点は glTF Validator のエラー・警告0件。
- [直し方と残る弱点](直し方.md)　[計算と出典](SOURCES.md)

### まだ弱い所

1. 合成室内に基づく成績。別の建物、複雑な群衆、自由な衣装で同じ率を保証しない。接合を意図した部材は同じ `object` として明示する。小さな部品を多数含む未分類の建物では継ぎ目の警告が多くなる。
2. 画面上の交差は各画素で手前から4面まで。細い線、開いた体、入り組んだ中空形状、半透明材は不安定。明度は基準色と簡易照明に基づき、最終レンダリングと異なる。
3. 全時間にわたる検査は移動記録の項目。形状、姿勢、見切れ、光は選んだコマだけ調べる。映像全体の保証には複数コマを指定して検査する。人物の担当交代には識別記録が必要。
