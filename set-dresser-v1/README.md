# 室内の人物と道具の配置

床と壁の数値、人物の指示、道具の寸法から、家具と人の配置が異なる上位3案を返す。1案にカメラが1台付く。[見本 ZIP](preview/set-dresser-v1.zip) では、各番号の `views/番号/plan.png` と `camera.jpg` が同じ第1案を表す。

[例 01](examples/room01.json)　[例 02](examples/room02.json)　[決まりの表](rules.csv)　[実測](checks.json)　[直し方](直し方.md)　[出どころ](NOTICE.md)

## まず動かす

このフォルダで Python 3.11以上。計算は標準ライブラリだけを使い、通信・認証・GPUは不要。ファイルはUTF-8。

```sh
python dress.py examples/room01.json --seed 1 -o room.json
python dress.py examples/conflict01.json
python -m unittest -v test_dress
python verify.py
```

最初のコマンドで room.json に3案が入る。2つ目は入口が55cmしかないため終了コード2。成功は0。プログラムからは次のように呼べる。

```python
import json
from pathlib import Path
from dress import solve

spec = json.loads(Path("examples/room02.json").read_text(encoding="utf-8"))
result = solve(spec, seed=2)
if result["ok"]:
    for plan in result["plans"]:
        print(plan["score"], plan["camera"], plan["actors"][0]["p"])
else:
    print(result["issues"])
```

## 入力

- 単位は m、角度は度。床の左下を原点、右にX、奥にY、上にZ。底面中心 p から見て yaw 0 は −Y、90 は +X。人物の左手 L は yaw 0 のとき +X 側。形の判定は直方体単位で行う。
- room.size は幅、奥行き、天井までの高さ。door は Y=0 の壁にある入口の中心Xと幅。室内の独立した壁や柱は kind を wall または pier とした固定物で置ける。theme は図の色を変える任意の指定で study、hall、court、store を用意した。
- row.actors の先頭が主役。各人に一意な id、動作の短いラベル action、身長 height（1.40〜2.05）、姿勢 pose（stand または sit）、視線 look（人物・道具のIDまたは front）が要る。姿勢、相手、使用先の各値で配置を制御する。動作の文からの自動推測は行わない。
- 着席時は desk に床置きの台のIDを指定。座面高0.44の座具は自動で追加される。立ち仕事でも台を指定できる。talk は話す相手のID。use に使う物のIDを指定し、肩からの距離を調べる。手に載せる場合は、例02のように hold の R または L に物のIDを、物の on に「人物ID.R」または「人物ID.L」を指定する。掌の支持点に底の中心を置く。
- row.shot は close、medium、wide のいずれか。主役の奥行きでの画面幅は順に1.88、2.95、4.55を目標とする。任意の width_m で目標を上書きできる。wide では床まで収める。
- objects は id、kind、size、on、yaw の一覧。size は向きを変える前の幅、奥行き、高さ。on は floor、親のID、または手。yaw は床に対して、台上や手の上では親に対して90度単位、既定0。人の正面に出す作業台は0を指定すると人物に追従する。床で固定する物は at に [X,Y,0]、台の上で固定する物は offset に [横,前] を与える。使用例は [例05](examples/room05.json)。未指定の位置を探索する。図に専用の形がない kind は箱で描く。
- IDは人と物を通して重複不可。floor、front、末尾の _seat と、区切りのピリオドやスラッシュは予約済み。

## 出力と検査

- plans は score の高い順。各案の actors に基準点 p、yaw、視線先 gaze、頭の向き head_yaw、pitch（視線の仰俯角）、tilt（首の傾き）、両肩 shoulders、両手 hands（どちらも R、L の順）、判定用の parts が入る。objects は向きを含む世界座標。camera は視点 eye、注視点 look、水平センサー36mm換算の lens_mm、水平画角 hfov、yaw、pitch と縦横比。画面座標 eyes は左上を [0,0]、右下を [1,1] とし、第3値はカメラから見た奥行き。
- paths は入口から各人の近くまで幅0.60の正方形の中心が通る折れ線。体と物の箱を膨らませた格子上を探索し、検証側で各区間の掃引体も調べる。判定高さは1.90。話者間は床への投影で0.80〜1.50。台上は底全体を、手では底の中心を支持し、使う物の上面中心は肩から0.68以内。人体自身の関節は一体として扱う。
- 視野内の目、顔の向き、目の高さの差、前後の投影枠の重なりと遮りを検査する。視線は各人の顔7点と主役の左右の手各5点で調べる。layer_pair は手前から順に2つのIDを示す。1人のときは人同士の目の高さの差は適用しない。
- 失敗時は plans が空、issues に規則、理由、棄却数が入る。探索の深い段階で出た原因から示す。valid は途中まで見つかった件数。無効な配置を混ぜて3案にすることはない。
- checks.json は25入力を別プロセスで起動し、同じ種の値で直接呼び出した結果と照合した記録。20場面60案の交差・浮き・顔と主役の手の遮りは0。1,293本の視線と2,784区間を確認。任意の画像検査では、人物単独と全体の640×360の部位マスクも比較し、対象の欠落は全案で0画素。CPU実測で最長0.305秒以内（Linux、Python 3.13、4コア相当の割当、一部区間で別の描画処理を併走）。画像作成は別計測。無理な5例は入口不足、過密、通路遮断、台の大きさ不足、到達距離超過で停止した。

## 画像を作り直す

配置の計算に画像用ツールは不要。以下は Linux、G++、OpenMP、Embree 4の開発用ヘッダーとライブラリ、NumPy、Pillow、Noto Sans CJK JP がローカルにある場合の操作。ビルドは通信を行わない。

```sh
make
export OMP_NUM_THREADS=4
python render_one.py examples/room01.json room.json work/one --rank 1 --width 1920
python verify.py --pixels --out work/checks.json
python plates.py work/plates
python package.py work/plates
```

出力先の work/one に図とカメラ画像を保存する。plates.py の末尾に空白区切りの番号を追加すると、その組だけを再描画する。1番号で同じ解像度・描画条件の2枚を生成する。

## 匿名比較

先に ZIP 内の blind フォルダだけを取り出し、index.html をブラウザーで開く。20組の選択後に表示される文字列を `python grade.py 回答20文字` に渡す。左右は10組ずつ入れ替えてある。正解表と数値は別ファイル comparison.json。保存や送信を行わず、個人情報を必要としない。

比較側も同じ部屋・物・動作、支持面と通路の検査を通した上で、有効な配置から無作為に1つ、物の内部を避けたカメラ候補から無作為に1つ選んだ。構図の点や遮りによる選別は提案側だけで行う。乱数種は入力番号ごとに固定。

同じ構図規則による照合では、無作為側の13組に遮りや向きなどの不適合があり、両方が適合した7組は提案側が高得点だった。この得点には探索と同じ評価関数を使っている。

## まだ弱い所（影響の大きい順）

1. 初見の第三者が17組以上で提案側を選ぶかは未測定。数値評価や自動検査でこの結果を代用していない。
2. 矩形室・単一入口に対応。人物や道具は数値の箱で検査する。実際の衣服の揺れ、指の握り方、関節可動域の全域は扱わない。手は載せる形だけを扱う。絵は配置確認用で、動作途中の接触まで保証しない。
3. 探す場所と画角は有限。最大5人を受け付けるが、実測は1〜3人。斜めに並ぶ大人数、狭い室内、共用の長机に複数の着席者が付く条件に弱い。「できない」は現在の探索範囲での結果で、解が存在しないことの数学的証明ではない。
