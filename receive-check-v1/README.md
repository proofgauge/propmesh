# 部品の受取検査

2つのディレクトリを比較して、判定表、検出箇所の一覧、伏せた比較票、答えを別々に作る。入力コードは実行しない。手元で動作する Linux 用の道具。

[印刷見本の ZIP](preview/receive.zip) に、通過・床からの浮き・接地中の足滑りの3例を収録した。各組とも summary が判定、sheet が比較票、answers が別紙。照合番号を合わせる。回答前には sheet だけを渡す。

## 始める

Linux x86-64、Python 3.12、libseccomp.so.2（Debian 系の libseccomp2）が必要。新規に作った信頼できる作業場所にこのフォルダを置く。検査される側が用意した環境・設定・スクリプトは使わない。

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python fixtures.py work/examples
python -IB receive.py work/examples/case31 work/examples/ref0 --out work/first
```

本番も同じ1命令。第1引数が納品、第2引数が現行。出力には入力の外の新しい場所を指定する。

```sh
python -IB receive.py /data/new /data/current --out work/check01 --config limits.toml
```

- 終了値 0 で自動検査通過、2 で要確認。引数や出力先の不備でも失敗する。中断時や report.json がない場合は通過とみなさない。必ず -I を使い、通常権限で実行する。-B はキャッシュ書き込みを防ぐ。
- summary.html は1ページの印刷用。先頭4件を抜粋し、report.json に両側の詳細を残す。容量は読み込めたファイルの合計。大きすぎるファイルは名前を指摘して読み込まない。表示の — は未計測。現行側の指摘は比較情報。撮影条件がそろわない場合は納品側でも止める。
- 両側に view.png または `--image pictures/front.jpg` で指定した同じ相対パスの PNG / JPEG を置く。view.json に camera と light のオブジェクトを入れる。両側の画素寸法と申告内容を照合する。記録のない2枚は未確認と明示。必須化は compare.require_metadata と compare.require_images で行う。比較票は RGB に再符号化して元ファイル名や画像の付属情報を出さずに並べる。順序は実行のたびに選ぶ。sheet.html と answer.html は分けて印刷する。
- 入力に比較画像がなければ比較票は作らない。指定外の資料に写る文字や画像自体の特徴まで匿名化する機能はない。判定・比較・答えには外部読み込みもスクリプトもない。

## 読み取りと隔離の境界

1. **信頼側**の receive.py が設定を読み、通常ファイルだけをバイト列として取り込む。先頭の .git ディレクトリを除き、リンク、特殊ファイル、容量超過、読取中の一部の変更は要確認。入力は書き換えない。検査中はファイルを差し替えないこと。
2. **隔離側**の worker.py が信頼する計算ライブラリを先に読み込み、CPU 1 個に固定する。sandbox.py がメモリ、CPU 時間、出力ファイル容量を制限し、seccomp の許可リストを有効にする。継承したパイプでの受け渡しは許す。新規ファイルを開く操作、通信、プロセスとスレッドの起動は許さない。無害な読取テストで拒否を確認してから入力を解析する。隔離を準備できない環境では停止する。
3. **静的検査**は inspect_text.py。Python は構文木、ほかは文字列やファイルの先頭を使う。圧縮ファイルは展開先を作らずに読む。通信、別プログラム、外部書き込み、書き込み先不明、制御文字、動的評価、大きさ、偽装を疑う名前を報告する。**データ計算**は geometry.py と motion.py。受取側に同梱した実装だけを使う。納品の関数、インストーラ、シェーダー、pickle は起動しない。
4. **信頼側**の pages.py が JSON の結果から固定書式のファイルを書く。文字列は HTML としてエスケープする。発見したものは調査候補で、悪意や安全性を確定する判定ではない。

## 入力の約束

**出典**　sources.json はルートからの正確な相対名をキーとする。外部素材の license は CC0 等の許可リストと完全一致させる。生成物は source に同梱した生成コードのパスを書く。個別に `path.source.json` を置く方法もある。材質ごとに `ファイル名#材質名` を指定でき、指定がなければモデルの札を引き継ぐ。ZIP 内の名前は `docs.zip!/asset.png` の形。内側の sources.json も読める。取得先には接続しない。

```json
{
  "vessel.glb": {"source": "pottery.py", "license": "generated"},
  "view.png": {"source": "pottery.py", "license": "generated"},
  "walk.npz": {"source": "pottery.py", "license": "generated"}
}
```

**寸法**　単位は m。三角形 GLB 2.0 はノードの配置を合成し、初期状態を測る。スキン、外部バッファ、必須拡張、モーフは形式の確認で止める。OBJ はグループ単位で三角形化。*.mesh.json には parts 配列で name、xyz、faces、material を書く。点は XYZ、面は先頭 0 の三角形。既定の上方向は GLB の Y、ほかは Z。次の receipt.json でモデル単位の上方向、床、密度、照合用 XYZ 寸法を渡せる。

```json
{"models":{"vessel.glb":{"up":"z","floor_m":0,"density_kg_m3":1950,"size_m":[0.138,0.138,0.186]}},"motion":["walk.npz"]}
```

質量は閉じた体積と申告した一様密度の積。部品ごとの密度辞書も可。GLB の部品キーは `ノード名@番号`。各部品の底面高さを記録し、モデル全体の最低点で床を判定する。部品の重なりは同一モデルの閉じた立体どうしを交差させ、連結成分ごとの体積と軸に沿う最短の外接寸法を測る。初期値では両方が 1 mm³ と 3 mm を超えたときに止める。ファイル間の配置を推測しない。

**動き**　*.motion.json、*.motion.csv、*.npz を自動読取。別名は receipt.json の motion に指定する。点列は全時刻を使う。JSON と NPZ は points（時刻 × 点 × 3）、fps、feet（足を表す点番号の配列）、contact（時刻 × 足の 0/1）、light（時刻別の 0〜1 の線形明度。複数列なら任意列の最大変化）、任意の up（既定 z）を使う。CSV の列名は次のとおり。

```text
frame,left_x,left_y,left_z,right_x,right_y,right_z,left_down,right_down,light,fps
```

コマ番号は0始まり。NPZ は base、acceleration、ticks_per_metre、hz の整数二階差分にも対応。数値配列だけを読み、初速はゼロ。歩行を含まない素材では motion.require_contact、光を含まない場合は motion.require_light を用途に合わせて設定する。データが欠けた欄には数値を補わない。

|検査|既定の数え方|
|---|---|
|滑り|足ごとに接地区間の始点から水平 10 mm を超えた区間数|
|飛び|1区間で 107 mm 超、または両隣の中点から 65 mm 超となるコマ数|
|明るさ|隣り合う明度の差が 0.06 を超えたコマ数|
|停止|すべての点の移動が 0.1 mm 以下で 0.5 秒以上続く区間数|

## 検証

```sh
python bench.py work/examples work/reports
python regression.py work/examples work/reports
```

[結果表](results.csv) はコマンド起動から全ファイルの出力までを計時した。異常 30/30 で予定した理由まで検出、正常 20/20 通過。試験例の最長 0.877 秒。追加で設定の効き方、空洞と重なりの区別、CSV、未実行の確認など10件、3組の左右と答えの照合を実施。実際のサイズや内容で所要時間は変わる。既定の解析制限は 280 秒。超過は保留にする。

PDF 見本を再出力する場合のみ、Chromium、Noto Sans CJK JP、Playwright 1.62.0、pypdf 6.21.4 を使う。これらは通常の受取検査には不要。CHROMIUM で実行ファイルを指定し、`python show.py work/reports work/pdf` で試験用 HTML を印刷する。受け取った HTML を直接渡さない。

## 弱い所の順

1. 静的判定は候補抽出。実行時に組み立てる先、別名、未知の形式には見逃しも誤検出もあり得る。生成元・許可・撮影条件の記録の真偽までは検証しない。50件は自作の回帰試験で、未知の納品に対する正答率は未測定。
2. 閉じていない形状の体積は確定しない。重なりの最短外接寸法は押し戻すのに必要な距離とは異なる。材質の意図的な重ね、空中の小物、演出上の停止も確認が要る。
3. 対応外の動きや連続時間の衝突は未検査。点列を伴わない動画だけでは足や明るさは測らない。試験例より大きいデータではメモリや時間の上限で止まることがある。

[調整と拡張](直し方.md)　[資料と条件](資料.md)
