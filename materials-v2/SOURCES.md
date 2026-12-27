# 出典と利用条件

描画対象、照明、表面の色・高さ・粗さ・金属度は全てローカルの式と手続きで生成する。外部の画素、3D データ、計測値を組み込まない。寸法の範囲は設計値で、物性の実測値ではない。

|対象|出典|利用条件と使い方|
|---|---|---|
|素材パッケージとテスト|[初版のソース](https://github.com/proofgauge/propmesh/tree/828c89afa8c4510e860028bae899ef458bc73e91/materials) と [公開試験](https://github.com/proofgauge/propmesh/blob/828c89afa8c4510e860028bae899ef458bc73e91/tests/test_cycles_materials.py)|[MIT](https://github.com/proofgauge/propmesh/blob/828c89afa8c4510e860028bae899ef458bc73e91/LICENSE)。同一プロジェクトのライセンスを維持。試験を移植し、素材の複製に変更を適用|
|漆喰と土|[剥離](https://polyhaven.com/a/rough_plaster_broken)、[粘土](https://polyhaven.com/a/clay_floor_001)、[砂利道](https://polyhaven.com/a/gravel_road)|CC0 1.0。淡い下地、粒の集合と平場を目視で照合|
|板・革|[オーク](https://polyhaven.com/a/oak_veneer_01)、[茶の革](https://polyhaven.com/a/brown_leather)|CC0 1.0。長い導管と、しわ周りのきめを目視で照合|
|金属|[鉄板](https://polyhaven.com/a/metal_plate)、[鉄さび](https://polyhaven.com/a/rust_coarse_01)、[塗装金属の腐食](https://polyhaven.com/a/green_metal_rust)|CC0 1.0。金属と曇りの境、赤茶と黒の分布を目視で照合。塗装色を緑青の成分資料としては使わない|
|石|[石板](https://polyhaven.com/a/granite_tile)、[大理石](https://polyhaven.com/a/marble_01)|CC0 1.0。石板の明暗差と地の濁りを照合。個別の岩種の鑑定資料ではない|

[Poly Haven の条件](https://polyhaven.com/license)と[配布 API](https://polyhaven.com/our-api)を確認し、配布素材の 1K diffuse 画像を目視の参照に限って使用した。実行時のダウンロードはない。
