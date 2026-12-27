# 構図の考え方と数値

下表の考え方を参考にした。閾値、重み、演出への対応は本実装で決めたもの。資料にある実測値や、普遍的な法則を意味しない。

|観点|この道具の測り方|参照先|
|---|---|---|
|画面内の関係と重心|明暗の偏り、輝度勾配×0.871、人物領域×0.128 を質量とし、中心からのずれを横2.7、縦2.21倍して減点|[Tate](https://www.tate.org.uk/art/art-terms/c/composition)・[National Gallery](https://www.nationalgallery.org.uk/paintings/glossary/composition)|
|三分割|目の位置から最も近い交点への距離を d として exp(−d²/0.046)。力では中央軸も可|[Adobe](https://www.adobe.com/creativecloud/photography/discover/rule-of-thirds.html)|
|枠の中の枠|人物までの距離×1.05以内で、左・右・上に背景の立体と輪郭がある割合。奥行きのある空間のみ加点|[Framing](https://en.wikipedia.org/wiki/Framing_(visual_arts))|
|主役に向かう線|頭から画面高の18.7%以上離れた背景で、輝度勾配と放射方向の内積の絶対値が正規化後0.194未満の割合|[Adobe](https://www.adobe.com/creativecloud/photography/discover/photo-composition.html)|
|余白|人物以外で勾配0.045未満の面積を計測。「ひとり」「遠い」で81.3%、他は63.1%が目安|[Adobe](https://www.adobe.com/creativecloud/photography/discover/negative-space-photography.html)|
|かげ絵|周辺との負の輝度差を0.308、輪郭の差を0.208で割りそれぞれ1で止めて掛ける|[Adobe](https://www.adobe.com/creativecloud/photography/discover/silhouette-photography.html)|
|距離と視点|立ち姿の投影高を画面高に対する割合で比較。水平方向に36 mmのセンサー、16対9、ロール0°|[Film Analysis](https://filmanalysis.yale.edu/cinematography/)|
|切り返し|前の画面内で横差0.8%以上の全員の組について並びを維持。投影高の変化は1.77倍まで|[Editing](https://filmanalysis.yale.edu/editing/)|

第一印象の代理値は表示RGBで輝度差38%、色差23.6%、輪郭差38.4%。人の眼球運動や認識秒数を測った値ではない。奥行きは胸との距離を基準に0.776未満の前景、1.43未満の中景、それ以遠の遠景で26、34、40%。総合は照明方向だけで決めず、実際に描いた明暗、頭の遮蔽、白飛び、目立つ脇役、背景の連続性も比較する。完全な式は scoring.py の measure にある。

## 作例と利用条件

|対象|出どころと扱い|
|---|---|
|回廊など8点|[medieval-v1](https://github.com/clarityframework/bible-props/tree/588ba83075f9c8d352d9232f481d8f0d2910acf0/medieval-v1)。コードで生成した自作の場所。回廊のみ例に同梱。|
|石の中庭|[governor-court-1c-v1](https://github.com/clarityframework/bible-props/tree/2d1602e248d11419386497216188e38e1f7fcada/governor-court-1c-v1)。コードで生成した自作の場所。試験時のみ取得。|
|人物3点|[soldier-1c-v1](https://github.com/proofgauge/morphstage/tree/24ceb7374f07c72cd2e821e694d6f3d5b89c82cc/soldier-1c-v1)。既存のコード生成模型を試験時のみ取得。元コードはMIT、GNM 4.0に由来する人体はApache 2.0。模型に添えるNOTICE.md、Apache-2.0.txtもハッシュで固定。人物のGLBは再収録しない。|
|見比べ用の絵画|[Cleveland Museum of Art](https://www.clevelandart.org/open-access)。登録番号 1991.233、1977.99、1981.14、1940.560、1990.120、1987.130。APIで CC0 の表示を確認し、人物の周りの空き、前後の分離、窓と光を観察。絵の取り込みや同梱なし。|
|表示|人物代役、撮影案、作例画像はここでコード生成。演算はNumPy、画像入出力と見出しはPillow、交差判定は[Embree 4](https://www.embree.org/)の公開ライブラリを利用。バイナリの再配布なし。|
