# 本文と字形の出典

## 本文

見本の字母は古い本文の抜粋です。配布元の版ごとの権利表示を確認しました。見本を準備する段階で大文字化、読点や母音記号の省略、改行と改ページの指定を行いました。ラテン語の U は古い大文字表記の V にそろえ、Æ は1字として残しています。ギリシャ語の Σ は弓形に書きます。入力後の検査では用意済みの見本を1文字ずつそのまま比較します。

| 見本名 | 範囲 | 本文と条件 |
|---|---|---|
| codex、papyrus、grc | 七十人訳の創世記 1章1〜3節、同2節、同3節の一部 | [ギリシャ語](https://ebible.org/grcbrent/GEN01.htm) · [grcbrent 公有](https://ebible.org/details.php?id=grcbrent) |
| skin、he | 創世記 1章1〜2節、同3節の一部。マケフは保持 | [ヘブライ語](https://ebible.org/hebwlc/GEN01.htm) · [hebwlc 公有](https://ebible.org/details.php?id=hebwlc) |
| sherd | DAN 2章22節の後半 | [アラム語](https://ebible.org/hebwlc/DAN02.htm) · [hebwlc 公有](https://ebible.org/details.php?id=hebwlc) |
| letter、wax、la、nib | 1598年版ウルガタの創世記 1章1節と3節から。nib は3節の短句 | [ラテン語](https://ebible.org/latVUC/GEN01.htm) · [latVUC 公有](https://ebible.org/details.php?id=latVUC) |

## 形を見比べた資料

写本の呼称は通用する略号と所蔵記号を併記しました。リンク先は確認した公開ページの版です。年代には推定幅があります。写真は観察に限り、画像の切り抜き、輪郭の自動取り込み、フォントの変換は行っていません。

| 資料 | 年代の目安 | 観察箇所 | 公開元の表示 |
|---|---|---|---|
| P.Oxy. I 29 | 1世紀末〜2世紀初頭 | 細い筆、傾き、狭い字間 | [公有](https://commons.wikimedia.org/w/index.php?oldid=1305627445) |
| シナイ写本 01 | 4世紀 | 大きく丸い Ε と Σ、太い縦線 | [公有](https://commons.wikimedia.org/w/index.php?oldid=1129145267) |
| 詩編巻物 11Q5 第28欄 | 1世紀前半 | 角文字の横画、右詰め、語末形 | [公有](https://commons.wikimedia.org/w/index.php?oldid=1165118792) |
| 4Q246 | 紀元前1世紀頃 | アラム語の字脚と崩し | [公有](https://commons.wikimedia.org/w/index.php?oldid=974272043) |
| Codex Augusteus、Vat. lat. 3256、農耕詩断片 | 4〜5世紀頃 | ラテン語大文字の字幅、起筆と収筆 | [公有](https://commons.wikimedia.org/w/index.php?oldid=1271898723) |

## 形、面、描画

| 対象 | 作り方と使用条件 |
|---|---|
| 筆画、繊維、皮、木、金属、粘土、ろう | 全てこのコードで生成。外部の素材、書体ファイル、学習済みモデルは不使用 |
| 立体 | 面格子、回転体、らせん、積分した曲線から作成。表と裏の画像もコードから生成 |
| 実行時のソフトウェア | NumPy と SciPy は BSD、Pillow は HPND。必要時だけ Embree 4 は Apache 2.0、FFmpeg はビルド構成により LGPL または GPL。実行ファイルは同梱していません |
