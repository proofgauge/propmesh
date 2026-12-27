# ローマのインクつぼ

着手 2026-12-27T11:07:56+09:00　識別番号 `7f1765c2`

## 2回目　納品完了

口の縁と外周の欠けを立体で作り、土の焼きむら、細かな凹凸、インクの染みを加えた。
GLBを読み戻し、高さ51 mm、最大径75 mm、液面の位置とファイル容量（6,101,612バイト）を確認した。
[近景](preview/near.png)と[少し離れた絵](preview/far.png)はどちらも1280 × 960 px。

`delivery-inkwell-v1` にコード、[使い方](README.md)、GLB、絵2枚を収録。次の作業はなし。

### 再生成

Blender 4.3.2 で確認。リポジトリの直下で実行する。

```sh
blender --background --factory-startup --python-exit-code 1 --python inkwell.py -- ./out
```

## 1回目の記録

`inkwell.py` で素焼きの器と黒いインクの液面を作り、近景を出力した。
高さ51 mm、最大径75 mm。液面を見やすくするため、丸い口は資料写真より広めの内径約24 mmにした。
液面中央は底から46.6 mm。器と液面は別のメッシュで、底面の中心が原点。土の色はこの段階では均一。

| 寸法と形の参考資料 | 使用範囲と条件 |
| --- | --- |
| [メトロポリタン美術館 26.60.34](https://www.metmuseum.org/art/collection/search/252501)　ローマ時代、1～2世紀、テラコッタ製。高さ5.1 cm、直径7.5 cm | [Open Access（CC0）](https://metmuseum.github.io/)。寸法と外形を参照。写真はモデルや描画に使用していない。 |
