# 部品見本帳

[見本帳と画面 3 枚の ZIP](preview/parts-catalog-v1.zip) を展開し、catalog.html をブラウザーで開く。一覧、各部品の 4 枚の画像、寸法、呼び出し方、検索機能を一つの HTML に収めた。閲覧にサーバーや外部のフォント、インターネット接続は不要。JavaScript を有効にする。

## 部品を選ぶ

- 名前や用途を空白で区切って入力する。検索欄には `/` キーでも移れる。種類、時代、場所、立ち位置などで候補を絞る。時代を二つ選ぶとどちらかに当てはまる物、点を二つ選ぶと両方を持つ物が残る。電話では「絞り込み」を押す。
- 昼・夕方・灯の夜・接写で一覧ごと切り替える。部品を押すと、4 枚を同時に比べられる。左右キーで画像を送り、Esc で戻る。呼び出し方を押すとコピーする。コピーが制限された環境では選択できる文字を表示する。
- しおりの印で保存し、右上から保存分を表示する。保存先はそのブラウザー内。ローカルファイルの保存を許さない環境では、画面を閉じるまでの記録になる。
- 読めない札、古い札、絵なし、重複は「要確認」で確認できる。対象がなければこの欄は出ない。

## コマンドで候補を 10 件まで引く

Python 3.12 でこのフォルダから実行する。見本帳の HTML と catalog.py があれば引ける。ZIP を展開して得た HTML をこのフォルダに置くか、実際のパスを指定する。

```sh
python catalog.py find catalog.html "7世紀 夜 机"
python catalog.py find catalog.html "水差し" --json
python catalog.py find catalog.html "desk" -n 3
```

最初の例の先頭は「写字机と巻物」。タブ区切りで一致点、名前、時代、場所、識別名、札の相対パスを返す。JSON 出力には呼び出し方も含む。該当しない物は返さない。見本帳を開いたときの「関連順」と同じ計算を使う。画像データを読み込む前に検索用の行だけを取り出す。

## 自分の見本帳を作る

Linux、Python 3.12、C++17、OpenMP、Embree 4 のヘッダーと libembree4.so.4 を使用。標準の描画器は CPU 用。以下はこのフォルダ内で実行する。生成物の catalog.html は出力用の新しいパスを選ぶ。同じ出力先を指定すると作り直す。

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
export OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=1
sh compile.sh
python catalog.py build examples -o catalog.html
python catalog.py find catalog.html "7世紀 夜 机"
```

[examples](examples) に 30 フォルダがある。別の部品をまとめるには examples の代わりに親フォルダを指定する。大きな見本帳では `--quality small` を付けると 1 枚 2,300 バイトを目安に軽くできる。

```sh
python catalog.py build parts -o shelf.html --quality small --cache work/cache
```

1 行の集計で parts は読めた札、drawn は描画した部品、cache_hits は再利用した部品、missing は画像がない部品、warnings は要確認の箇所、bytes は HTML のバイト数。警告は標準エラーに 1 箇所 1 行で出す。1 件の失敗で他の札の読み取りは止まらない。20,000,000 バイトを超える場合は前の出力を維持する。

## 入力の例

```json
{
  "version": 1, "name": "desk", "kind": "prop", "ja": "写字机と巻物",
  "world": "7c", "region": "書斎", "words": ["机", "羽根ペン", "desk"],
  "hours": ["day", "dusk", "night"], "size_m": [1.45599, 0.76739, 1.35196],
  "module": "samples.py", "call": "load('desk')", "stand": [[0, -0.92469, 0]],
  "never": ["引き出しは固定"], "asset": "model.glb"
}
```

完全な値は [机の札](examples/desk/part.json) を参照。名前は part.json または名前.part.json。再帰的に探す。asset は札からの相対パス。省略時は同じ場所の対応する名前の GLB、model.glb、隣の models または glb 内の対応名を探す。指定する入口は札、立体、依存ファイルすべてを含む場所にする。札の module と call は表示用で、読み込み時に実行しない。

|項目|内容|
|---|---|
|kind|place、person、prop、act、sky。ほかの値はその文字で表示|
|world、era|bible、7c、medieval、modern。独自の時代名は era が優先|
|region|場所。location と place も読める|
|size_m|幅、奥行き、高さの順で m|
|stand、seat、views、grip|立ち位置、座る位置、視点、持ち手の配列。登録数を表示|
|points、score|追加の点は名称ごとの配列を持つオブジェクト。数値の評価点がある場合は score に入れる。評価の下限でも絞れる|
|never|使用時の制約。weak や limits でもよい|
|depends|描画に関係する追加ファイルの相対パスの配列|

静止形の例は `from samples import load` に続いて `v, f = load('desk')` と呼ぶ。v は位置、法線、線形 RGB、UV、材質区分の順、f は三角形の番号。内部は Z が上で m 単位。GLB では Y が上。試しの部品は手続きで作った展示模型で、動作は一瞬の姿勢、空は層を重ねた縮景。時代や場所は検索例のための分類。

[直し方と差し替え](直し方.md) ・ [検査](検査.md) ・ [出どころと条件](資料.md)

## 弱い所の大きい順

1. 標準の描画器は静止した GLB の三角形、頂点色、基本色を扱う。画像テクスチャ、スキン、形状キー、アニメーション、透明材の再現には別の描画器が必要。小さい画像では細い線が失われる。
2. 検索は札に書かれた語の一致を使う。未知の同義語、誤字や似た形だけでは探せない。古さは版と更新時刻による目安。重複も名前・呼び出し・ファイル内容の一致による候補。
3. 電話は小さい画面幅とタッチ設定を使ったブラウザー試験。実機の読み込み速度、OS のファイルプレビュー、端末ごとの保存動作は未確認。
