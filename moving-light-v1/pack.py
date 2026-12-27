"""Collect measured results and the portable offline preview."""
import csv,json,statistics as stats,zipfile
import numpy as np
from PIL import Image
from measure import guard,MOVIES,DEST,WORK,ROOT,QA
from examples import CLOCK


def table(file):
    with file.open() as fp:return list(csv.DictReader(fp))


def summary():
    lines=['# 光と影の検査','',
      '動画は 864 × 486、24 fps、各 192 コマ。CPU 版で作成した全コマと、MP4 から復号した全コマを検査した。Blender の実測は別表に示す。',
      '', '## 方向の照合','',
      '北を 0°、東を 90° とし、大気差を含めない。古い日付は地方平均時 0 時から 23 時半まで 30 分おき、現代は 4 地点 × 7 時刻。数値は最大絶対誤差（度）。',
      '', '|基準|光源|点数|方位|高度|ベクトルのなす角|','|---|---|---:|---:|---:|---:|']
    angle=table(QA/'angles.csv')
    for ref,name,expected in [('DE441','sun',48),('DE441','moon',48),('USNO','sun',28)]:
        rows=[r for r in angle if r['ref']==ref and r['body']==name]
        err=[max(float(r[key]) for r in rows) for key in ('err_az_deg','err_alt_deg','sep_deg')]
        assert max(err)<.5 and len(rows)==expected
        lines.append(f'|{ref}|{name}|{len(rows)}|'+''.join(f'{e:.6f}|' for e in err))
    lines+=['','個別の時刻、基準と計算の角度は numeric/angles.csv。季節や緯度・経度による傾向もここで確認できる。',
      '', '## 映像の変化','',
      '|場面|入力|飛び|点滅|縁|最大差|縁の最大面積 %|黒の最大面積 %|始終差|',
      '|---|---|---:|---:|---:|---:|---:|---:|---:|']
    fire=[]
    people=[]
    speed=[]
    for name in MOVIES:
        out=json.loads((WORK/(name+'-result.json')).read_text())
        for r in out['runs']:
            guard(r)
            fmt='|{name}|{kind}|{jumps}|{flashes}|{shimmer}|{mean_delta:.3f}|'
            lines.append(fmt.format(**r)+f"{r['edge16']*100:.5f}|{r['black']*100:.3f}|{r['change']:.2f}|")
            if name=='lamps':
                people.append(f"|{r['kind']}|{r['face']:.2f}|{r['hands']:.2f}|{r['scene_Y_range']:.3f}|")
        for label,r in out['sources'].items():
            fire.append(f"|{name}|{label}|{r['range_pct']:.3f}|{r['fastest_hz']:.2f}|{r['largest_step_pct']:.3f}|")
            assert r['range_pct']<=6 and r['fastest_hz']<3
        timers=table(QA/('cycles-'+name+'.csv'))
        assert len(timers)==32
        held,move=[stats.median(float(r['seconds']) for r in timers if r['mode']==m) for m in ('held','move')]
        assert move<=held*1.15,(name,move/held)
        err=float((WORK/('keys-'+name+'.txt')).read_text())
        assert err<.001
        speed.append(f'|{name}|{held:.5f}|{move:.5f}|{move/held:.5f}|{err:.7f}|')
    lines+=['',
      '8 ビットの輝度で集計。raw は RGB の加重和、decoded は復号後のグレー。最大差は隣接する画面の画素ごとの絶対差を平均した値の最大。始終差は最初と最後で同じ量を計算。',
      '',
      '- 飛びは隣接画面の平均絶対差が 4 を超えた回数。黒は 15 以下の画素の割合で上限 20%。',
      '- 点滅は前後で逆向きに 32 を超えて変わる画素が同時に 0.1% を超えたコマ数。',
      '- 縁は前後との差が両方 16 超、前と後は差 5 未満の画素が 0.01% を超えたコマ数。同様に 88 超、差 24 未満の画素が 0.5% 以下かも検査。',
      '- 0 回でも小面積の変化は残る。点滅の医学的な安全性やすべての表示機器での再現を保証する検査ではない。前後を要する判定は両端を除く 190 コマ。数値の詳細は numeric/ の各 CSV に収録。',
      '', '## 夜の見え方と発光の変化','',
      '顔と手は材質 ID で領域を固定し、各コマの平均輝度の最低値を記載した。輝度の範囲と光度の振幅は最大値と最小値の差を最小値で割ったもの。周波数は 24 コマの移動窓の中で増減が逆になる回数の半分。',
      '', '|lamps|顔|手|画面輝度の範囲 %|','|---|---:|---:|---:|',*people,'',
      '|場面|光度列|振幅 %|最大 Hz|最大 1 コマ差 %|','|---|---|---:|---:|---:|',*fire,
      '', '## Blender 4.3.2 の検査','',
      'Cycles CPU、3 スレッド、384 × 216、各 5 サンプル。カメラ・物体・反射回数・固定乱数・キャッシュ条件は共通。コマ 96 の状態でアニメーションを切った場合と、動かした場合を交互に先にし、4 組。各設定の初回は準備に使い、コマ 22、71、130、172 への移動開始から描画終了までの 16 回ずつの中央値を比較。初回の読み込みとファイル出力は含めていない。方向誤差は各 192 コマの太陽と月のキーから復元した値と入力方向の最大差。',
      '', '|場面|固定 秒|移動 秒|倍率|方向誤差 °|','|---|---:|---:|---:|---:|',*speed,
      '', '空と太陽と月を固定し、影だけを動かした Cycles の描画も検査。表は 480 × 270 の 2 画面間の輝度の平均絶対差。','',
      '|場面|1 → 96|96 → 192|1 → 192|','|---|---:|---:|---:|']
    for name in ('coast','moon','leaves'):
        a,b,c=[np.asarray(Image.open(WORK/f'{name}-card-{j}.jpg').convert('L'),dtype='i') for j in (1,96,192)]
        vals=[abs(x-y).mean() for x,y in ((a,b),(b,c),(a,c))]
        assert min(vals)>1.
        lines.append('|'+name+'|'+''.join(f'{v:.3f}|' for v in vals))
    lines+=['','## 中庭の時刻','',
        '静止画は 1440 × 810。同じ場所・同じカメラで時刻のみ変更。order.html は並びを無作為にして、選んだ順を後から照合する。初見の参加者による結果は未取得。','',
        '|画像|地方平均時|太陽高度 °|太陽方位 °|平均輝度|黒 %|','|---|---:|---:|---:|---:|---:|']
    for i,hour in enumerate(CLOCK):
        f=json.loads((WORK/f'clock{i}.json').read_text())['frames'][0]
        assert f['hour']==hour
        gray=np.asarray(Image.open(DEST/f'court-{i+1}.jpg').convert('L'))
        assert gray.shape==(810,1440) and (gray<=15).mean()<=.2
        lines.append(f"|court-{i+1}|{hour:.2f}|{f['sun']['altitude']:.3f}|{f['sun']['azimuth']:.3f}|{gray.mean():.2f}|{(gray<=15).mean()*100:.3f}|")
    (ROOT/'検査.md').write_text('\n'.join(lines)+'\n')


def bundle():
    out=ROOT/'preview/moving-light-v1.zip'
    with zipfile.ZipFile(out,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=7) as z:
        for name in MOVIES:z.write(DEST/(name+'.mp4'),name+'.mp4')
        for i in range(5):z.write(DEST/f'court-{i+1}.jpg',f'court-{i+1}.jpg')
        for p in sorted(QA.glob('*.csv')):z.write(p,'numeric/'+p.name)
        for name in ('order.html','検査.md','出典.md','README.md','直し方.md'):z.write(ROOT/name,name)
    with zipfile.ZipFile(out) as z:
        assert z.testzip() is None
        assert sum(f.endswith('.mp4') for f in z.namelist())==7
        assert sum(f.endswith('.jpg') for f in z.namelist())==5
    print(out.name,out.stat().st_size)
    assert out.stat().st_size<=25000000


if __name__=='__main__':
    summary()
    bundle()
