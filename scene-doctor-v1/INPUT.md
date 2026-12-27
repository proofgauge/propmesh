# 入力表と座標

`camera.json` と同じ形式のUTF-8 JSONを使う。GLB内部の `extras.inspection` にも格納できる。両方ある場合は外の値が優先され、辞書は最初の階層で合成される。座標は右手系、Z上、単位m。画像上の位置は左上から右・下へ数える。

## 場面の部分を結ぶ

|キー|内容|
|---|---|
|`camera`|`eye` と `target` は3要素。縦画角 `vfov`、画素数 `width`、`height`、水平の傾き `roll`、上方向 `up`、手前の切断距離 `near`。カメラ内蔵なら省略可。正射投影は対象外|
|`nodes`|ノード名から役割辞書への対応。ノード側 `extras.check` にも記入できる。名前の重複は避ける|
|`role`|支持面は `floor`、`table`。物は `object`、`cup`、`chair`、`door`、`pillar` など。人体は `head`、`body`、`leg`、`foot`、`hand`、`cloth`。役割を省くと名称の英単語から推定する。`decoration` は通常の衝突検査から外れる|
|`actor` と `main`|部品の `actor` に共通の人物番号を指定。場面の `main` に主対象の同じ番号を指定する。頭だけの見切れ検査には頭のメッシュを分ける|
|`object` と `allow`|同じ物を構成する部品は `object` を統一。例として扉と蝶番に同じ番号を付ける。許容する接触相手のノード名は `allow` の配列に入れる。`solid` は衝突対象かどうか。既定の除外は `glb.Part` を参照|
|`support`|床や机のノード名。支持面が複数ある場合に指定する。空中に固定された物は false。指定しない物、杯、椅子、足、柱は中心より下にある支持面を検索する|
|`family` と `heading`|同型部品の共通キーと平面の向き。度数指定が無ければノード姿勢または水平断面の主軸を使う。同じ単一メッシュの再利用は自動グループ化する|
|`seat_height`|椅子の座面高。背もたれと同じノードのときに指定。省略すると椅子全体の高さで計算する|
|`reference_height`|寸法比較に使う身長。通常は人体の外形高の中央値、人物を指定しなければ1.70 m|
|`light`|`to_light` は照らす物から光源へ向かう3要素ベクトル。`ambient`、`direct`、`exposure` は環境光、直射光、露光の係数。`shadows` は影の根と先の目印名の組を並べる|

固定された建築部品同士の食い込みを承認してある場合の例。

```json
{
  "nodes": {
    "Jamb": {"role":"wall", "object":"portal"},
    "Cap": {"role":"wall", "object":"portal"},
    "Handle": {"role":"prop", "support":false, "allow":["Door"]}
  }
}
```

## 関節と時間

目印名は `markers` の座標、該当メッシュの外形中心、空ノードの位置の順で解決する。以下はキーの書き方。測る点は自分のモデルに合わせる。

```json
{
  "rigs": {
    "A": {
      "fingers":[["joint0","joint1","tip",[0,0,1]]],
      "grips":[{"target":"handle","tips":["tip","thumb"]}],
      "feet":[["footL","toeL"],["footR","toeR"]],
      "forward":[0,-1],
      "stance":["footL","footR"],
      "mass":{"chest":0.55,"pelvis":0.35,"head":0.1}
    }
  },
  "fps":24,
  "planted":[["footL",0,24]],
  "bones":[["pelvis","chest"]],
  "shadows":[["heel","tipOfShadow"]]
}
```

- `fingers` の4番目は曲げる方向の正の回転軸。`grips` は指先から三角形までの最短距離を測る。`stance` はこの姿勢で接地する足メッシュ名、`mass` は重心推定の重み。`planted` は片足の固定開始・終了コマを両端込みで記す。
- 時系列は `frames` に各コマの目印名と3D位置の辞書を並べる。全コマに共通する目印を追跡する。`identities` は対象名ごとの番号列。`{"identities":{"head":["A","A","B"]}}` の例では2コマ目で交代を報告する。顔の認証は行わない。
- `frames` を省くとGLBの `clip` 番目のチャンネルとスキンの関節を指定のfpsで標本化。既定は先頭のクリップ。平行移動、回転、拡縮のLINEARとSTEP、先頭4ウェイトに対応する。指や足を含む形状の計測は選択コマ。CUBICSPLINE、モーフ、疎なアクセサ、圧縮済み拡張はあらかじめ通常の三角形、連続した配列と線形キーへ変換する。
