# 商用3D素材バンク（試験版）2026-12-25 JST

CPU YouTube映像制作、生活小物、建築・自然物、文化財の形状研究から共通利用できる**権利・取得条件つきの素材索引**です。非商用・権利不明・変更禁止・Editorialを自動で制作候補にしません。これは法律上の権利保証ではなく、制作前の保守的な確認と記録のためのツールです。

## 現在のデータ
- Poly Haven公式モデルAPI：522件の実メタデータを取得。本バンクの生活・自然・建築などの探索対象498件（武器・防御関連カテゴリ等は除外）。全モデルが実物フォトグラメトリとは断定しません。個別素材の第三者権利/無料公開状態/対応形式は制作前に確認します。
- 内部探索索引は上記＋歴史系・PBR等の追加8件、合計506行。選択済み16行のうち8点は1K/2K/4K glTF実ファイル選択肢の容量・依存ファイル・MD5を公式APIから取得確認。**素材そのものはこのカタログに含まれません。**
- Fab公式Quixel Megascansの2026年11月無料化と実匿名APIで公開23,207件、Standard Personal/Professional無料検索条件に各23,207件一致。ログインなしメタデータ検索可能。ただし取得前に対象プロジェクトと利用者によるEULA承諾が必要、元ファイル単独配布禁止。過去の入手契約やUEFN reference-only等は個別。
- Smithsonianの実3D媒体PD、奈文研の個別CC BY4.0軒瓦、ambientCGのCC0素材、MetのPD写真資料を別記。Met写真は3Dモデルではありません。
- 公式提供元11を個別に整理。Open Heritage 3D/Europeana等は個別権利まで必ず確認。NC/権利不明の例は別のquarantine、制作庫に入れません。

## 区別する運用
1. CC0/明示PDを優先、CC BY4.0は出典・作者・ライセンス・改変情報の表示を管理。CC BY-SAは素材/改変の共有義務など制作目的ごとに確認し、自動承認しない。
2. Fab Standardは完成した動画・作品への利用条件と元素材再配布を分け、権利取得前の候補のみ。ライセンス承諾や購入をこのツールが行うことはありません。
3. 著作権ライセンスだけで商標、肖像、著名現代デザイン、文化的権利、個別規約が無条件にクリアとは言いません。
4. **Bible-propsは外部モデル・texture・写真をコピーしない既存規則のまま、すべて資料参考のみ。** CPU YouTubeでは条件に適合する素材を逐次選び、安全に取得して初めて使います。
5. 公開GitHubには小規模な確認済み索引およびコードのみ。全内部探索索引は個人向けローカル、画像や3Dモデルの無断再配布なし。Fab規制素材はライセンス別プライベートキャッシュ。
6. 作業時のファイル・バージョンの記録、ライセンス証拠、入手元、MD5/SHA256、第三者権利の確認、静的フォーマット検査と実CPUレンダーの別工程が必要です。

## ファイルと使い方
- `providers.json`: 11提供元の公式利用条件とAPIの索引。
- `curated-assets.json`: 16件の小規模実確認・出典つき参照/素材候補。
- `internal-discovery-assets.json`、`asset-index.csv`、`asset-index.sqlite`: 506件の内部探索専用索引。公開ブランチには含めない。
- `assetbank.py`: Python標準ライブラリだけで動くオフライン検索・出典マニフェスト・検査。ネット接続、ダウンロード、EULA承諾、購入をしない。
- `test_assetbank.py`: セキュリティ/ライセンス回帰試験。

例：
```sh
python assetbank.py validate
python assetbank.py query --q ceramic --max-polygons 10000 --max-bundle-mib 10
python assetbank.py --catalog internal-discovery-assets.json query --q furniture --max-polygons 10000
python assetbank.py manifest polyhaven:ceramic_pot --project cpu-youtube
python assetbank.py manifest polyhaven:ceramic_pot --project bible-props
python assetbank.py manifest fab:378f57ef-1450-4c1d-b96f-2e2cc6f10b27 --require-ready
```
最後は必ず未承諾・未取得の場合に終了コード3（準備未完了）。V1カタログは取得済みや商用利用準備完了を一切表明しません。JSONのstatus変更だけでreadyにすることはできません。実素材の取得は別の確認済みの工程で行います。

公式ライセンス・API：
- https://quixel.com/news/update-megascans-are-going-free-again
- https://www.fab.com/eula ・ https://www.fab.com/llms.txt
- https://polyhaven.com/license ・ https://polyhaven.com/our-api
- https://docs.ambientcg.com/license/ ・ https://docs.ambientcg.com/api/v3/
- https://www.si.edu/openaccess/faq ・ https://www.si.edu/openaccess/devtools
- https://sketchfab.com/licenses ・ https://sketchfab.com/developers/data-api/v3
- https://www.nabunken.go.jp/usage/application.html
- https://www.mlit.go.jp/plateau/site-policy/
- https://pro.europeana.eu/index.php/page/available-rights-statements
- https://openheritage3d.org/faq
- https://cdn.myminifactory.com/static/STW_For_Galleries_Archives_and_Museum.pdf
詳細は提供元索引・個別出典。2026-12-25確認。将来取得時には最新版を再確認。

### 検証済みスナップショット（2026-12-25）
CLI は審査済みの提供元・索引 JSON の SHA-256 と一致するバイト列のみ受理します。スキーマ検査単独はライセンスの事実確認ではありません。追加・更新は新たに公式出典を確認してスナップショットを更新する必要があります。
別配布の CC0 スターターキャッシュには、Poly Haven の8モデル（1K glTF、40ファイル、計14,564,682バイト）を実際に取得し、各ファイルを公式メタデータのサイズ・MD5および保存時SHA-256で照合した記録を含めます。第三者権利や用途の最終審査は別途必要です。bible-props の現行規則では外部モデル・画像を直接使いません。

公開研究枝には監査済み16件の索引と提供元の利用条件・検査コードのみを保存しています。全件のローカル索引、元素材、API原文、写真はこの枝に含めません。`internal-discovery-assets.json` を使う例は別途配布済みのローカル版に限ります。
