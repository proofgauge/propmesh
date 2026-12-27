# Words in Pictures

短い文や年、数から、彩色版画風の図を描く部品。画面は 1280×720、動画は無音 24 コマ毎秒で 6 秒。付属の見本は `preview/words.zip` で見られる。PNG は 77 コマ目（先頭を 0 とする）。MP4 は色差 4:2:0 で量子化後のデータを可逆圧縮した H.264。再生機器で開けなければ VLC または ffplay を使う。

## 動かす

Python 3.12 と libx264 が使える FFmpeg 6 以降を用意し、このフォルダで実行する。Pillow は RAQM 対応の公式 wheel を使う。書体は同梱済みで、実行時の通信は不要。

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python -c 'from PIL import features; assert features.check("raqm")'
ffmpeg -version
python src/render.py --sample 1a --movie --out work/quote
python src/render.py --sample 6a --out work/shield
python -m unittest discover -s tests
python src/render.py --gallery
```

最後の行は全例と検査表で ZIP を作り直す。単品は PNG と CSV を毎回出し、`--movie` を付けると MP4 も作る。同名ファイルを置き換えるので、比較時は別々の出力先を指定する。

## 文・数を替える

`examples/gallery.json` の値を一つ、UTF-8 の `item.json` に写す。例えば次の一件を `python src/render.py --input item.json --movie --out work/my` で描ける。

```json
{"kind":"quote","bg":"wall","reference":"PSALM 23:1","lines":["I shall","not want."],"times":[0,1.875,3.625],"avoid":[{"kind":"face","box":[20,60,137,215]},{"kind":"hand","box":[112,245,215,345]}]}
```

| 見本 | kind | 入力 |
|---|---|---|
|1a・1b|quote|reference は出典、lines は2行。times は1行目・2行目・最後の表示を始める秒。keep に残す1語を指定。省くと2行を合体|
|2a・2b|parallel|lang は el または he。source と target は対応する順の2項。ヘブライ語は論理順で入力。線の両端の形と色が同じ組|
|3a・3b|timeline|range は始年・終年。events は年順の [年,短い語]。横位置は年に比例。各点を同じ時間ずつ強調|
|4a・4b|tree|nodes は上、左、右、左の子2つ。血縁にも伝達経路にも使える固定の5点|
|5a・5b|compare|sides は左右の [絵柄,項目,説明]。quill、press、cart、boat を用意|
|6a・6b|shield|nodes は左上、右上、下2行、中央。yes と no は内と外の辺に載せる文|
|7a・7b|count|icon は person または jar。count は絵の数 1〜24、value は1個分、unit は総数の単位|
|8a・8b|route|from、to、via、distance（km）。reverse で左右を反転。1本の矢が進む模式図。距離は入力値|

共通の bg は sky、earth、wall、paper。reader を left か right にすると人物と避ける範囲を同時に生成する。外から渡す avoid は各コマで避けたい領域のリスト。box は高さ360の画面の [左,上,右,下]。全区間の全矩形を避けて中央、左右、上下の順に空きを探し、一度決めたら動かさない。安全な位置がないときは例外で停止する。図と合成する場合は `src/cards.py` の make から返る Board の frame(コマ番号) が Pillow RGB 画像を返す。

## 検査表の読み方

- summary.csv は高さ360の最小字高、最低明暗比、最も忙しい区間の毎秒語数、重なり、生成実秒、動画のコマ数・位置ずれ・ちらつき・連続コマの平均輝度差の最大値（%）。静止画のみの動画欄は空。生成は組版からPNG保存、動画は圧縮まで。検査用の再生、ZIP、環境構築は別。4 CPU の Linux 上で計測。
- labels.csv の start、deadline、end は表示開始、読み終える期限、表示終了（右端を含まない）。英単語、年、章、節、ラテン語も数え、開始と期限の全組合せで、区間に収めるべき語数を計算。3語/秒超は描画前に停止する。ギリシャ語とヘブライ語は英語の速度に含めない。
- 書体の公称サイズとは別に、各英数字・基底文字を同じ大きさで描き、高さ360に面積平均した被覆率50%以上の行の両端で字高を測定。句読点・結合記号は字高から除く。実際の行の被覆率90%以上の各画素と、同じ位置の下地で sRGB を線形化し、相対輝度に0.05を加えた比を取る。字高が14.4以下、明暗比が4.5以下のどちらでも停止。
- 動画は全コマを復号。文字が出ている間、最初に表示したときと行矩形の全 RGB バイトを比較。1画素の違いも不合格とし、差があれば重心移動も数える。行の出入りは指定時刻の切替。復号後も行ごとの初出で明暗比を測る。protect.csv は保護領域、placements.csv は4背景・左右・2文の16通りの再検査。
- 直し方、素材の条件、制約は `直し方.md` と `出どころ.md` を参照。
