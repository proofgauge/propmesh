# 出典と使用条件

| 入力と道具 | 利用した範囲・条件 |
|---|---|
| [Air and Light v1](https://github.com/proofgauge/propmesh/tree/f114afb1cb42be247ac35564344cf2139419e029/air-and-light-v1) | MIT。元の air.py を読み込み、カメラ、開口、室内境界、粒の生成と運動、前後の光量制限を継承。光路と光量の計算を NumPy に移し、影の濃淡、室内の暗さによる選択と距離制限を追加。room.py、sunmap.py、look.py、検査も同じ版をもとに改修。許諾文は [LICENSE](LICENSE) に保持 |
| [窓のある部屋と丸天井の広間](https://github.com/clarityframework/bible-props/tree/3c2035ed574aad1b4cf810d1ce3cada27e64e806/constantinople) | 権利者の許可のある既存部品。cell/Cell.glb と hall/Hall.glb を読み込んで撮影。元の資料で形、色、筆画をコードによる制作と確認。光とカメラを再設定し、既存の粒は非表示。部品本体は同梱せず、確認絵に関する権利は元の部品の条件に従う |
| 暗い室内 | v1 の形を使い、油灯、卓上、石段、寝台、樽と木枠などを plates.py で生成した。写真、外部音源、外部の素材ファイルを使用しない |
| [Python](https://docs.python.org/3/license.html)・[NumPy](https://numpy.org/doc/stable/license.html) | 合成と検査。PSF License、BSD 3-Clause ほか。依存ライブラリは配布していない |
| [Blender](https://www.blender.org/about/license/)・[Pillow](https://github.com/python-pillow/Pillow/blob/main/LICENSE) | 入力生成と画像の記録。Blender は GPL、Pillow は MIT-CMU 系。スクリプトは MIT |
| [FFmpeg](https://ffmpeg.org/legal.html)・[x264](https://www.videolan.org/developers/x264.html) | 音声なしの符号化と復号。使用した実行環境は GPL 版。実行物の同梱なし |
| [点滅の定義](https://www.w3.org/TR/WCAG22/) | 一般点滅と赤色の変化を検査する v1 の方法を継承。規格全体への適合を判定する検査ではない |
