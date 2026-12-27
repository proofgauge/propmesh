# 素材と参照先

| 対象 | 出どころ | 条件と使い方 |
|---|---|---|
| 石室、人物、灯、机、本、紙、文字列、樹木、風、カメラ | この枝の scenes.py | すべて数式、手続き的な形、固定した乱数で作成。外部モデル、写真、既存の文章、スキャン素材を使わない |
| 紙面と比較図の文字の形 | Blender に付属する Bfont | Blender のテキスト機能で組む。フォントファイルは取り出さず、再配布しない |
| パスと動画 | Blender 4.3.2 の Cycles、VSE、Python API、NumPy | 手元の API で動作を確認。ライブラリや Blender 自体を配布物に含めない |
| 色と照明の分離、履歴を使う考え方 | [SVGF の研究概要](https://research.nvidia.com/labs/rtr/publication/schied2017spatiotemporal/)・[DOI](https://doi.org/10.1145/3105762.3105770) | 公開概要を参照。処理を独自に実装。論文の図表、文章、配布コードは収録しない |
| 動きと再投影、履歴の棄却 | [時間方向のアンチエイリアシングの調査](https://research.nvidia.com/labs/rtr/publication/yang2020survey/)・[DOI](https://doi.org/10.1111/cgf.14018) | 公開概要にある考え方を参照。輪郭の面積推定、往復検査、照明近似を自作 |
| 樹木の遠近、樹冠と空の境界の目視比較 | [美術館の作品ページ](https://www.metmuseum.org/art/collection/search/10497)・[公開条件](https://www.metmuseum.org/about-the-met/policies-and-documents/open-access) | パブリックドメインの作品画像に対する Open Access の CC0。目視のみ。画素、切り抜き、加工物を入力にも配布物にも含めない |

画像生成モデル、学習済みの画像ノイズ除去モデル、外部のテクスチャ、有料サービスは使っていません。
