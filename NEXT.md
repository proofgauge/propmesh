# ローマのインクつぼ

着手 2026-12-27T11:07:56+09:00　識別番号 `7f1765c2`

## 1回目

`inkwell.py` で素焼きの器と黒いインクの液面を作り、[近景](preview/near.png)を出力した。
高さ51 mm、最大径75 mm。液面を見やすくするため、丸い口は資料写真より広めの内径約24 mmにした。
液面中央は底から46.6 mm。器と液面は別のメッシュで、底面の中心が原点。土の色はまだ均一。

| 寸法と形の参考資料 | 使用範囲と条件 |
| --- | --- |
| [メトロポリタン美術館 26.60.34](https://www.metmuseum.org/art/collection/search/252501)　ローマ時代、1～2世紀、テラコッタ製。高さ5.1 cm、直径7.5 cm | [Open Access（CC0）](https://metmuseum.github.io/)。寸法と外形を参照。写真はモデルや描画に使用していない。 |

### 近景の再生成

Blender 4.3.2 で確認。リポジトリの直下で実行する。

```sh
blender --background --factory-startup --python-exit-code 1 --python inkwell.py -- preview/near.png
```

### 2回目に残した作業

口の縁に小さな欠けを作り、土の色むらとインク染みを加える。器とインクだけをGLBに書き出し、
再読込して外観、実寸、容量（10 MB以内）を確認する。近景と少し離れた視点の絵を各幅1280 pxで出力し、
コード、使い方1枚、GLB、絵2枚を `delivery-inkwell-v1` にまとめる。
