# 形を決めた資料と利用条件

絵、GLB、材質、動画はすべて数式と手続きから生成した。写真、既存の立体、フォント、音声は組み込んでいない。

|参照先|条件と使った範囲|
|---|---|
|[素材の第2版](https://github.com/proofgauge/propmesh/tree/76cd4d9b2972317f38d1612eaef5caf12eca1b75/materials-v2)|同じライブラリの [MIT](LICENSE-materials)。表面の乱数場、白大理石の配色と層の組み方を基に、1枚ずつ濃い筋の本数と幅を制御するよう変更。白い板を旧版の生成器で描いて比較。|
|[道具の第2版](https://github.com/proofgauge/propmesh/tree/3246449f5a46a5837a1b1e1c2e9d44b4b097c24d/household-v2)|同じプロジェクトのコードと比較用出力。形状関数、地塗り、火鉢とかごの外形、GLBの出力、描画、検査を複製して改訂した。旧版の枝には個別の利用許諾の表示がないため、独立した再配布権を追加していない。|
|[公開台帳](https://github.com/metmuseum/openaccess/blob/master/LICENSE) と [画像の条件](https://www.metmuseum.org/about-the-met/policies-and-documents/open-access)|CC0。公開APIの `isPublicDomain` が真であることを確認した下記資料を手元だけで目視した。旧版の寸法の由来は[資料表](https://github.com/proofgauge/propmesh/blob/3246449f5a46a5837a1b1e1c2e9d44b4b097c24d/household-v2/手本.md)も参照。|
|[公開美術資料](https://openaccess-api.clevelandart.org/)|[CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/)。公開APIの `share_license_status` が `CC0` の作品を目視比較に使った。|
|計算・検査|Python、NumPy、SciPy、Pillow、C++、OpenMP、Embree 4、FFmpeg、Node.js、glTF Validator を各配布条件の下でローカル実行。実行環境の複製は含まない。|

## 見た箇所と推定した箇所

|対象|根拠と限界|
|---|---|
|白大理石|[1948.25](https://www.clevelandart.org/art/1948.25) の白い地に長く流れる縞、[1949.539.b](https://www.clevelandart.org/art/1949.539.b) の細く分岐する筋。色幅、板組、広間の半径はこのモデル用の設計。|
|炭|[250786](https://www.metmuseum.org/art/collection/search/250786) の浅い焼き物の縁と足。かごは旧版19のたて材と横編みを引き継いだ。枝の長さ、年輪、切り口、赤熱は設計値。|
|銀貨と袋|[1920.267](https://www.clevelandart.org/art/1920.267)、[1941.294](https://www.clevelandart.org/art/1941.294)、[1916.993](https://www.clevelandart.org/art/1916.993) の輪郭、打刻の縁、銀の明暗。[316925](https://www.metmuseum.org/art/collection/search/316925) は袋の高さの参考。横顔は無銘の創作で、裏面も簡略な起伏だけ。袋は革を絞る構造に置き換えた。|
|サンダル|[548292](https://www.metmuseum.org/art/collection/search/548292) の長さと左右の輪郭。底の材料、層、指と踵の留め方は実用を想定した推定。|
|革ひもと杖|[474911](https://www.metmuseum.org/art/collection/search/474911) の巻き方、[550138](https://www.metmuseum.org/art/collection/search/550138) の枝の長さ、[244449](https://www.metmuseum.org/art/collection/search/244449) の曲がりを参照した。柄の太さと曲率はこのモデルの値。|
|灯台|[465921](https://www.metmuseum.org/art/collection/search/465921) の金箔の図に見える中央軸と弧、[247089](https://www.metmuseum.org/art/collection/search/247089) の金属製燭台の立ち上がりを参照した。凱旋門浮彫を意識した六角二段の台、節の花と杯の配置はいずれも推定。実物を測量した値ではない。|
