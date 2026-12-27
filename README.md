# 巻物と筆記具

UTF-8 の文を筆の線として描き、曲面に載せた GLB を作ります。`assets` の見本は外部ファイルを参照しません。長さの単位は m、上は +Y、机の高さは 0 です。Blender の「インポート」から glTF 2.0 を選び、マテリアルプレビューで見られます。

## 最初の一枚

Python 3.12 と pip を用意します。次の例では読み込み元と書き出し先を分けます。既存の GLB と同名のファイルには書き込みません。

```sh
git clone --depth 1 --branch delivery-writing-v1 https://github.com/proofgauge/propmesh.git writing-kit
cd writing-kit
python -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python writing.py codex --text samples/codex.txt --lang grc --style uncial --open 0.5 --age 0.4 --seed 2 book.glb
python audit.py -v
```

## 物を選ぶ

```sh
python writing.py papyrus --text samples/papyrus.txt --open 0.74 --offset 0.3 scroll.glb
python writing.py skin --text samples/skin.txt --lang he --style square hide.glb
python writing.py codex --text samples/codex.txt --page 0 --turn 0.44 turning.glb
python writing.py letter --text samples/letter.txt --progress 0.57 note.glb
python writing.py letter --text samples/letter.txt --sealed closed.glb
python writing.py wax --text samples/wax.txt board.glb
python writing.py sherd --text samples/sherd.txt potsherd.glb
python writing.py tools kit.glb
```

| 種類 | 標準の言語と字形 | 操作 |
|---|---|---|
| papyrus | grc papyrus | 繊維の交差、重ね継ぎ、欠け。開口を 48〜377 mm に変えられる |
| skin | he square | 棒のない巻物。糸も表面と一緒に移動する |
| codex | grc uncial | 革の表紙、とめ具、綴じた束、表裏を持つ1枚。毛穴が多い側と少ない側が交互に出る |
| letter | la capital | 折り目と筆線。`--sealed` で文字を内に巻き、よりひもと粘土の印を載せる |
| wax | la capital | 木枠の内側に溝と盛り上がった縁を法線と色で表現 |
| sherd | arc aramaic | 胴の丸みと不ぞろいな断面を残した陶片 |
| tools | 文は不要 | あしのペン、鉄の小刀、すみ入れ、定規、尖筆、軽石。部品名ごとに分離できる |

- `--open` は巻物の開く幅と本の開き具合。0 でも狭い開口を残し、1 で読みやすく開きます。`--offset` は巻物だけに使い、0 で先頭寄り、1 で末尾寄りです。
- `--page` は左に置くページの番号で 0 始まりです。その次のページが右、もう1枚先がめくる葉の裏、その次が右の下です。`--turn` を 0 から 1 にすると1枚をめくれます。片面だけの文は左側だけに載ります。存在しないページは白紙です。見えていない別の見開きはページ番号を変えて出力します。
- `--progress` は各書字面で最初の筆から表示する割合です。0 は地、1 は全文です。`--age` はしみと擦れ、`--seed` は非負整数で、同じ数字なら同じ筆と地を使います。割合はすべて 0〜1 です。各 GLB は指定時点の静止形です。
- 文字列は UTF-8、BOM なし。改行は LF、CRLF、CR に対応します。本の改ページは U+000C です。空白も字送りに含みます。原文の大小、綴り、記号を自動で変えません。行替えも入力側で指定します。ヘブライ語とアラム語は Unicode の論理順のまま入力してください。
- ギリシャ語は大文字と対応する合成済みのアクセント付き大文字、ラテン語は大文字と Æ、Œ、角文字は母音点のない子音と終止形に対応します。記号の一覧は `letters.py` の `MARKS` にあります。未対応文字は位置と文字番号を表示して停止します。極端に長い行や密なページもエラーになります。

## 絵と動画の再現

静止形を作るだけなら上の Python 環境で足ります。描画する場合は Linux で C++17、OpenMP、Embree 4 の開発用ファイル、H.264 を書ける FFmpeg が必要です。例は Debian 13 用です。

```sh
sudo apt-get install make g++ libembree-dev ffmpeg
make
OMP_NUM_THREADS=4 python preview.py output all
python readback.py output
```

`all` の代わりに `proof` を指定すると読み取り用の正面3枚、`write turn open` なら無音動画3本、`papyrus` などの物の名前なら近景と全景を出します。動画は各 960 × 600、24 fps、96 フレーム。動画の再生成には空の出力先を使います。`preview.frame` の t は 0〜1 です。サンプルの筆先は手紙のストローク列から位置と離筆を求めています。

## 確認したこと

| 確認 | 結果 |
|---|---|
| 絵から文に戻す | `grc.jpg` 25文字、`he.jpg` 16文字、`la.jpg` 25文字。3枚とも全位置一致。`characters.csv` の LF は改行、SP は空白 |
| 方法 | `readback.py` で各画像の本文領域を濃度で分け、輪郭までの距離と字幅で候補を選ぶ。全画像を読み終えてから元の文と比較。保存した読みは `readings` に格納 |
| 検査の範囲 | `audit.py` は保存した読みと表、GLB の構造、文字の順、未対応文字、巻きの座標を再検査。描画結果を再測定するには `readback.py` も実行 |
| 形と大きさ | `objects.csv` に全8個のバイト数、面数、検査値を記録。glTF Validator 2.0.0-dev.3.10 のエラーと警告は全て 0。情報欄は2の累乗以外の画像寸法。Blender 4.3.2 でも全て読み込み |
| 材質の見分け | パピルスは横繊維と貼り合わせ、皮は針穴と縫い目、羊皮紙は薄いふちと裏写りを近景で確認 |

## 残る弱点

1. 初めて見る人による材質の見分けは未検証です。縫い目と端が画面外に出ると、皮と古い羊皮紙が似ます。
2. 読み取りは同じ字形辞書で作った定型の正面図が対象です。影、別の書き手、角度の違いを含む汎用の文字認識は想定していません。字形と筆順は時代を参考にした近似です。
3. ページの曲げと巻きは長さを使った幾何モデルです。紙同士の摩擦や押さえる手まで解く仕組みはありません。ろうの溝と裏写りは表面の表現です。

[出典](SOURCES.md) と [直し方](直し方.md) も参照してください。
