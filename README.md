# ローマの素焼きのインクつぼ

[近くから見る](preview/near.png)　[少し離れて見る](preview/far.png)

## モデルを使う

Blender では「ファイル」→「インポート」→「glTF 2.0」で [inkwell.glb](inkwell.glb) を開き、
マテリアルプレビューで斜め上から見る。高さは **51 mm**、最大径は **75 mm**。
底の中心が原点で、縮尺は 1 単位が 1 m。色と凹凸の画像はファイルに入っている。

器は `Terracotta`、黒い液面は `Ink`。移動するときは両方を選ぶ。
口の内径は約24 mmで、液面が見えるように資料の写真より広めに作った。
インクは静止した液面として表現している。照明と背景は見本の絵にだけ使った。

## コードから作り直す

Blender 4.3.2 で動作確認済み。端末で [inkwell.py](inkwell.py) のある場所に移り、次の1行を実行する。

```sh
blender --background --factory-startup --python-exit-code 1 --python inkwell.py -- ./out
```

`out/inkwell.glb` を生成し、それを読み戻して `out/preview/near.png` と
`out/preview/far.png`（各1280 × 960 px）を描く。再実行すると同名の出力を上書きする。

| 寸法の資料 | 参照した内容と条件 |
| --- | --- |
| [メトロポリタン美術館 26.60.34](https://www.metmuseum.org/art/collection/search/252501)　ローマ時代のテラコッタ製インクつぼ、1～2世紀 | 高さ5.1 cm、直径7.5 cm。外形と寸法を参照。[Open Access（CC0）](https://metmuseum.github.io/)。写真の組み込みはなく、欠け、焼きむら、染みはコードで生成。 |
