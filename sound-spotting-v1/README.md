# 動きと効果音

接触候補と採用した音を同じ表で追うための小さな道具です。時刻決定には Python 3.10 以降の標準ライブラリだけを使います。機材や外部サービスの設定は不要です。

## すぐ試す

このフォルダで実行します。出力先の同名表は更新されます。元の座標、音声、音源のファイルは変更しません。

```sh
python3 spot.py examples/earth.json --bank examples/bank --out work/stone
python3 spot.py examples/notes.json --table examples/events.csv --bank examples/bank --out work/table
python3 spot.py examples/garden.json --stretch 1.25 --offset 0.4 --bank examples/bank --out work/slower
```

- 1行目は点の動きと声の WAV を読みます。2行目は手で書いた表の例で、音源不足と足音の指定も試せます。3行目は尺を1.25倍にし、先頭に0.4秒を加えます。
- `cues.csv` と `cues.json` の cues が同じ採否表です。status が play の行だけを鳴らします。skip は明示した規則で省いた音、missing はファイルが無い音です。欠品名は標準出力と JSON にも出ます。
- `levels.csv` は1/24秒ごとの音量予測。音源は名前でだけ選びます。無音の代替、別素材への置換、音源の取得はしません。
- `preview/sound-spotting-v1.zip` は展開後に index.html を開くと4場面を比較できます。映像は MP4 で直接再生もできます。ヘッドホンで左右、残響の長さ、すり鉢の1回目と声が入る2回目を聴き比べてください。

## 入力

1回の処理で1場面を扱います。JSON の scene は識別子、fps は元の毎秒コマ数、frames は総コマ数。座標は m、Y が上、カメラは eye から look を見ます。左右はカメラに対して決まります。

| 入力 | 規約 |
|---|---|
| tracks | actor、target、materials、samples を含む配列。1軌道は1組の接触面。順序は時間の昇順 |
| samples | 固定面なら [frame,x,y,z]。plane に origin と normal を与え、法線は物のある側へ向けます。固定点なら plane の代わりに target_point を与えます。動く相手なら [frame,x,y,z,tx,ty,tz] とし、固定点も面も指定しません |
| 半径と質量 | radius_m、target_radius_m は既定0。中心間の距離から両半径を引きます。mass_kg は既定1。hinged は閉じる可動部、foot は足を表す真偽値。free 省略時は降下加速度を推定し、投げた物などでは true で落下を明示できます |
| events または --table | 既知の動きは actor、target、materials、action、frame または time_s のいずれか一方を指定。動作名は hit / place / release / scrape / drop / close / step。任意で x,y,z、speed_m_s、strength（0–1）、distance_m、pan、duration_s を指定。JSON と CSV の両方を指定した場合は行を追加します |
| 材料とファイル | JSON では2要素の配列、CSV では wood+stone のように記入。小文字に直し材料名を昇順に並べ、動作名から hit__stone__wood.wav のように決めます。素材名は英数字、下線、ハイフン。bank 直下の同名の空でないファイルだけを候補にします |
| 足音 | 初期値はオフです。場面か行で footsteps を JSON の true または「出す」にすると採用対象です。CSV の例では2つ目の足音のみを指定 |
| room | preset は tomb、earth、hall、garden。size_m は幅・奥行き・高さ。walls は共通の材料名か幅側の2面・奥行き側の2面。floor と ceiling は別に指定できます。acoustics.py の ABSORB の材料名か、0より大きく1以下の吸音率を使います |
| 声 | voice は元の秒で [開始,終了,RMSのdBFS] の配列。voice_wav は場面ファイルから見た独立の声の WAV（非圧縮16 bit PCM）。両方を使うと区間を統合します。混合音からの話者分離は含みません |
| 時間変更 | 新しい座標か表で再実行。区間ごとに変える場合は retime を [[0,0],[72,96],[168,174]] のように元と先のコマの組で指定。両列とも単調増加で原点から元の最終境界まで含めます。その後で --stretch、--offset（秒）を適用します |

## 出力の読み方

time_s が基準時刻、source_frame は元の位置、frame24 は24 fps換算で小数を残します。strength は相対的な強さ。level_db は乾いた音の目標値で、試聴器では音源を50 ms単位で見た最大 RMS に対する dBFS。focus は場面内で目立つ音です。左右の pan は −1 から1、left と right は等パワーの係数です。rt60_s は残響が60 dB減る目安、predelay_ms は初期反射までの目安、wet_db は残響への送り量です。時間合わせは映像の接触を優先し直達音の伝搬遅延を加えていません。

声の重なりは voice_overlap_s と voice_db、下げ幅は負の duck_db。すでに level_db に含まれます。全体の予測は estimate_db、推奨補正は trim_db、補正後は limited_db。異なる音源を使った最終音量は実際に混ぜて再測定してください。

## 検査

```sh
python3 -m unittest -v
python3 trial.py
```

判断の範囲は [弱い所](弱い所.md)、実測は [検査](検査.md)、計算式と動画再生成は [直し方](直し方.md)、利用条件は [資料](SOURCES.md) を参照してください。
