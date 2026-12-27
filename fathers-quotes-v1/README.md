# 古い教会の文献から

10題の短い英文を、各40件ずつ集めた索引。行の末尾に、話者と前後の論旨が分かる一文を添えた。使う前に `do-not-use.csv` で除外対象を確かめ、`quotes.csv` の `url` から出典を開く。文中から抜いた句にも、冒頭の小文字や当時の綴りをそのまま残している。

| ファイル | 内容 |
|---|---|
| [quotes.csv](quotes.csv) | 英訳と文脈。著者、時期、書、章、訳者、使用版、題、原文位置を含む |
| [sources.csv](sources.csv) | 書ごとの扉・序文・刊年・権利表示へのリンク。各行の `book_id` で参照 |
| [do-not-use.csv](do-not-use.csv) | 疑作32件と流布句の識別用の書き出し4件。日本語訳、除外理由、確認先 |
| [preview/fathers-quotes-v1.zip](preview/fathers-quotes-v1.zip) | 各題1枚。右下の二次元コードが本文の版を開く |
| [直し方.md](直し方.md) | 原文位置、追加方法、見本の作り方、失敗例 |

## 照合する

Python 3.10 以上と curl を使う。このフォルダに移動して以下を実行する。最初の1件だけなら全件の取得を待たずに確認できる。

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install lxml
python verify.py check --book RES --chapter ch.1 --text "The resurrection of the dead is the Christian’s trust"
python verify.py check --id nic-11 --context
python verify.py resolve nic-11
python verify.py all --test
python verify.py --offline expand > work/local.csv
```

- `check` は一致なら終了値0、違う文・章や未確認なら1。IDを添えれば、差が始まる文字位置も表示する。`--context` で該当段落と同じページの前後の段落を表示する。段落が長い作品もある。
- `resolve` はIDまたは書の番号を受け取り、書誌での著者と訳者の表記を表示する。`expand` は全件を検証して表記を追加したCSVを標準出力に書く。書誌と扉で略記が異なるときは扉を優先する。公開表には著者番号A、訳者または共訳チームの番号Lのみを収める。+ は連名、? は帰属に疑いがある。個人名を含む取得結果は手元の `work/` にとどめる。
- `all` は初回に本文と書誌を順に取得する。数分以上かかる。中断後は同じコマンドで続行できる。取得済みファイルは `work/cache` に置く。`--offline` は通信を禁止し、未取得のファイルがあれば失敗する。
- 別の短い句を探すときは次を使う。これは文字列の所在を示すだけで、掲載を承認しない。掲載済みの書・章の範囲内で、見出しや他者の発言も見つかり得る。

```sh
python verify.py locate --book RES --chapter ch.1 --text "the Christian’s trust"
```

## 読み方

`date_ce` は西暦での原著の成立時期。c. は概算。説教の年幅は在任期間で、個々の説教の年は特定していない。`edition_year` はここで使った英訳の刊行版の年。同文の初訳が先に出た場合もある。`chapter` は ch. が章、§ が節、説教の 59.1 は第59説教第1節。書簡に収められた会議文書の箇所は直前の第4節に続く。祝祭書簡の題は第39書簡で、サイトでの通し番号25とは区別する。

史書や説教が引用した証言を著者本人の発言として扱わない。特に `mercy-03` は後で反論する相手の意見。`nic-04` は参加者の提出案で、`nic-10` が同じ書簡中の会議の信条。引用文には言いかけの句もあるので、前後の一文を読んでから使う。別表の流布句4件は帰属を疑う手掛かりであり、全著作に該当表現が存在しないと証明したものではない。

## 出どころと利用条件

| 対象 | 参照と扱い |
|---|---|
| 1885–1886年版 Ante-Nicene Fathers | [全集の権利表示](https://en.wikisource.org/w/index.php?oldid=16333089)。旧英訳は public domain。第III・V巻の本文から短い連続部分だけを採録 |
| 1887–1896年版 Nicene and Post-Nicene Fathers | [第一系列の例](https://en.wikisource.org/w/index.php?oldid=10781307)・[第二系列の例](https://en.wikisource.org/w/index.php?oldid=10781349)。旧英訳は public domain。対象各巻の表示が sources の rights 列にある |
| 帰属と書誌 | [疑義を記す訳者序](https://en.wikisource.org/w/index.php?oldid=11394604)と各巻の扉。New Advent の各ページは書誌事項の参照専用。現代の改訂本文や注釈は採録していない |
| 流布句 | [疑義](https://en.wikiquote.org/w/index.php?oldid=4075111#Disputed)・[誤帰属の記録](https://en.wikiquote.org/w/index.php?oldid=4075111#Misattributed)。照合用の短い検索語と自作の訳・注意のみ。現代の解説は収録せず、引用用の英訳に含めない |
| 作成分 | 独自の選択・和文・データ構成・コードを [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) で提供。図版・二次元コードはプログラム生成。書体はシステムの Noto CJK と Liberation（SIL OFL 1.1）を使い、書体ファイルは含めない |

## 確認結果と限界

採用400件、120ページ、最長37語。別表の疑作32件も本文と照合し、流布句4件は注意欄にある書き出しだけを確認。各本文に対して誤字、別の章、開始位置のずれ、先頭空白を試し、1,728件すべてを検出。見本10枚は画像からコードを読み戻しURLと照合した。

1. 照合先は版を固定した電子翻刻。紙の初版や底本のギリシア語・ラテン語との校合はしていない。転写ミスや解釈の誤りが残り得る。
2. 各題は特定の著者・説教に偏る。成立時期の推定や一次証言の伝承経路には異説がある。共同書簡は全員の署名を復元していない。
3. 本文サイトの表示や書誌サイトの構造が変わると再取得に失敗する。通信できるときに全件を保存しておく。
