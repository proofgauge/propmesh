# 判定線と素材の出典

|範囲|根拠・利用条件|使った部分|
|---|---|---|
|明滅の回数・明暗差|[W3C WCAG 2.2 2.3.1](https://www.w3.org/TR/WCAG22/#three-flashes-or-below-threshold) と[定義](https://www.w3.org/TR/WCAG22/#dfn-general-flash-and-red-flash-thresholds)。公開規格の数値を参照。原文・画像の転載なし|1 秒窓の 3 対、一般明滅での相対輝度差 0.10 と暗部上限 0.80|
|その他の線|[全設定](limits.csv) の source 列|brief は機能上の指定値。design はこの実装の判断値。映像の種類、解像度、発話単位で調整する|
|映像と試験音|[生成器](examples.py) と [連結器](overview.py)|オリジナル。人物、棚、箱、図形と変化は全て座標計算。音は生成した雑音、持続する測定音、短い変調音。外部の音源、朗読、画像、学習用データの使用なし|
|時間図の字形|[Noto CJK](https://github.com/notofonts/noto-cjk) の [SIL OFL 1.1](https://github.com/notofonts/noto-cjk/blob/main/Sans/LICENSE)|インストール済みの日本語フォントで文字を描画。フォントファイルは同梱しない|

明滅は簡易な事前検査。各フレームを 16 × 9 区画で測る。一般明滅は相対輝度の増減、赤は赤の優位量の変化で反転を数える。いずれかの対が設定回数を超えた区画の広さを画面全体に対して比較する。赤の色差と画角・占有面積の計算はここでの近似。視距離に基づく視野窓の全探索や規格適合の判定は行わない。3 対と 4 対の境界試験には数値の配列だけを使う。
