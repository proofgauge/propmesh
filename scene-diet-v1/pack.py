"""Export Japanese tables, original pixels, the largest changes, and two movies."""
import json,csv,zipfile,shutil
from bench import ROOT,WORK,NUM,NAMES,SHOW
from motion import MOVIES
from PIL import Image

LABELS=dict(garden='園',hall='広間',crowd='群衆',city='都',sea='海')


def read(key):return json.loads((NUM/(key+'.json')).read_text())


def report():
    lines=['# 5 場面の検査','',
        '位置・画角の違う各 12 枚を CPU だけで計時した。960 × 540、影は 2048 × 2048、1 画素 1 サンプル。各列は秒の中央値。最初の 1 枚は初期化用。保存時間とファイルの読み出しは描画に含めない。各場面の軽量化時間には入力の読込、変換、GLB 保存、読み直し、固定した影の計算と圧縮保存を含む。',
        '', '|場面|入力|GLB 変換後|固定影も再利用|GLB のみ短縮|再利用込み短縮|準備込み短縮¹|軽量化 秒|',
        '|---|---:|---:|---:|---:|---:|---:|---:|']
    for name in NAMES:
        r=read(name)
        assert r['total_s']<30 and r['saving']>.3 and r['including_setup']>.3
        lines.append('|'+LABELS[name]+('|{before_total:.4f}|{after_total:.4f}|{baked_total:.4f}|{plain_saving:.2%}|'
            '{saving:.2%}|{including_setup:.2%}|{total_s:.3f}|').format(**r))
    lines+=['','¹ 96 枚描く場合の試算。入力の描画時間の中央値 × 96 を基準に、再利用の中央値 × 96 に軽量化時間と影ファイル読込時間を一度加えた。両者に共通のアプリ起動や動画圧縮は除く。',
      '',
      'GLB 同士の試験は順を交互に入れ替え、毎回影も描く。再利用の列は別の 12 枚分の計時で、あらかじめ保存した影を読み込んだ後、同じカメラ列で描く。再利用した絵と変換後 GLB で影を毎回描いた絵は 60 枚すべて全画素が一致。固定光の影をもともと保存する環境には、この追加の短縮分は見込めない。マシンの負荷で計時は変動する。',
      '', '## 形と容量','',
      '|場面|三角形 前|後|範囲外|裏側|簡略化で減った数|物体 前→後|元の形 前→後|縮小画像|GLB 前→後 MB|別の影 MB|',
      '|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for name in NAMES:
        r=read(name)
        lines.append('|'+LABELS[name]+('|{tri_before:,}|{tri_after:,}|{removed_offscreen:,}|{backfaces:,}|{lod:,}|'
            '{objects_before}→{objects_after}|{meshes_before}→{meshes_after}|{resized_images}|').format(**r)+
            f"{r['original_bytes']/1e6:.3f}→{r['final_bytes']/1e6:.3f}|{r['shadow_bytes']/1e6:.3f}|")
    lines+=['','三角形は配置ごとに数え、元の形は glTF の meshes の件数。影ファイルは軽量化した GLB とは別に置く CPU 描画用の追加データ。','',
      '## 画面の照合','',
      '8 ビットの圧縮前画像で、大きさ 7 × 7 の窓、標本分散、K1 = 0.01、K2 = 0.03 の SSIM。縁 3 画素を除く。RGB は 3 色の平均、Y は 0.2126 R + 0.7152 G + 0.0722 B の値。各場面で最低の画面平均を掲載した。右端の局所値は意図的に最も差の大きな 96 × 96 の部分を取った。画面全体の値とは別に見る。',
      '', '|場面|RGB 最低|Y 最低|平均絶対差 最大 /255|見本コマ|局所 SSIM|',
      '|---|---:|---:|---:|---:|---:|']
    for name in NAMES:
        r=read(name+'-image')
        assert min(r['rgb'],r['y'])>.995
        lines.append('|'+LABELS[name]+'|{rgb:.6f}|{y:.6f}|{mean_code:.4f}|{worst_frame}|{patch_ssim:.5f}|'.format(**r))
    lines+=['','before と after が元のピクセル。diff では RGB 最大差を赤に 17 倍、緑に 3 倍で加算し上限 255 で止める。detail は 2 倍表示。上段は局所 SSIM の最小地点、下段は同じコマで差が最大の画素付近。','',
      '## 動画の連続性','',
      '|場面|コマ数|形の飛び|RGB 最低|Y 最低|物体の面積差の変化 最大|輝度残差の急変面積 最大|',
      '|---|---:|---:|---:|---:|---:|---:|']
    for name in MOVIES:
        r=read(name+'-motion')
        assert r['jumps']==0 and min(r['min_rgb'],r['min_y'])>.995
        lines.append('|'+LABELS[name]+'|96|{jumps}|{min_rgb:.6f}|{min_y:.6f}|{max_area_step:.5%}|{max_edge_step:.5%}|'.format(**r))
    lines+=['','各 4 秒、24 fps。左は入力、右は軽量化後。最初から最後まで同じ GLB を使う。画素ごとの物体番号を入力の番号に戻し、入力と出力の面積差が隣のコマから画面の 0.05% を超えて変わる物体があるか、または輝度の前後差（出力 − 入力）が隣のコマから 32 を超えて変わった領域が 0.1% 超なら 1 回とする。判定は符号化前の左右各 960 × 540。MP4 は復号、尺、コマ数、時刻も確認。','',
      '## 重い材質と物体','',
      '|場面|透過の候補|毛髪の候補|起毛の候補|両面|描画負荷が最大の入力物体|その平均 秒|',
      '|---|---:|---:|---:|---:|---|---:|']
    for name in NAMES:
        flags=read(name)['material_flags']
        with (NUM/(name+'-objects.csv')).open() as fp:rows=list(csv.DictReader(fp))
        top=rows[0]
        lines.append('|'+LABELS[name]+'|'+''.join(f"{f['objects']}|" for f in flags.values())+
            top['name']+f"|{float(top['before_total_s']):.5f}|")
    lines+=['','候補は物体数で重複を含む。名前、材質の指定、拡張を用いる。毛羽の実在を画像から判別する機能はない。場面別 JSON に三角形数と対策がある。','',
        '各物体の実測は numbers の各 objects.csv に記録した。影とカメラの両方で、頂点の変換から三角形の描画までを計る。フレーム全体の時間には、ほかに空、接触部の暗さ、表示色の換算などが入る。times.csv には各回の秒数を保存。classify_s は物体ごとの選別、shared_reduce_s は共有する形単位の処理なので物体間で合算しない。']
    (ROOT/'検査.md').write_text('\n'.join(lines)+'\n')


def pack():
    report()
    # Standalone lossless comparison sheets in the branch, next to the ZIP.
    direct=ROOT/'compare'
    direct.mkdir(exist_ok=True)
    for name in NAMES:
        page=Image.new('RGB',(1920,1080),(17,20,26))
        for i,tag in enumerate(['before','after','diff','detail']):
            image=Image.open(SHOW/f'{name}-{tag}.png')
            if i==3:
                image=image.resize((960,round(image.height*960/image.width)),Image.Resampling.NEAREST)
            page.paste(image,((i%2)*960,(i//2)*540+(540-image.height)//2))
        page.save(direct/(name+'.png'))
    base=ROOT/'preview'
    base.mkdir(exist_ok=True)
    dest=base/'scene-diet-v1.zip'
    with zipfile.ZipFile(dest,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for name in NAMES:
            for tag in ['before','after','diff','detail']:
                img=f'{name}-{tag}.png'
                with Image.open(SHOW/img) as pic:pic.verify()
                z.write(SHOW/img,img)
        for name in MOVIES:z.write(SHOW/(name+'.mp4'),name+'.mp4')
        for p in sorted(NUM.glob('*')):z.write(p,'numbers/'+p.name)
        for name in ('README.md','検査.md','直し方.md','出典.md'):z.write(ROOT/name,name)
    with zipfile.ZipFile(dest) as z:
        assert z.testzip() is None
        assert sum(k.endswith('.png') for k in z.namelist())==20
        assert sum(k.endswith('.mp4') for k in z.namelist())==2
    print(dest.name,dest.stat().st_size)
    assert dest.stat().st_size<=25000000


if __name__=='__main__':pack()
