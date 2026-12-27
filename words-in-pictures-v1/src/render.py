"""Render a single job, or export and check the complete collection."""
import argparse
import csv
import json
import subprocess as sp
import tempfile
import time
import zipfile
from cards import *

GALLERY=ROOT/'examples/gallery.json'
MOVIES={'1a','1b','2b','3b','7a','8a'}
def encode(p,path):
    size=f'{W*S}x{H*S}'
    cmd=['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',size,'-framerate',str(FPS),
         '-i','-','-an','-c:v','libx264','-threads','2','-preset','ultrafast','-qp','0','-pix_fmt','yuv420p',
         '-movflags','+faststart',str(path)]
    with sp.Popen(cmd,stdin=sp.PIPE) as proc:
        last=None
        for t in range(N):
            state=t if p.animate else tuple(a.start<=t<a.end for a in p.labels)
            if state!=last:buf=p.frame(t).tobytes()
            proc.stdin.write(buf)
            last=state
    if proc.returncode:raise RuntimeError('encode failed')

def readback(p,path):
    # Compare all 720p caption rectangles byte by byte, including antialiased edges.
    # Measure contrast separately on the 360p reconstruction.
    cmd=['ffmpeg','-v','error','-threads','2','-i',str(path),'-f','rawvideo','-pix_fmt','rgb24','-']
    first={};peak=0;drift=0;flicker=0;prev=None
    with sp.Popen(cmd,stdout=sp.PIPE) as proc:
        for t in range(N):
            data=proc.stdout.read(W*H*S*S*3)
            im=Image.frombytes('RGB',(W*S,H*S),data)
            for i,a in enumerate(p.labels):
                if not a.start<=t<a.end:continue
                piece=im.crop(u(a.box))
                if i in first:
                    if piece.tobytes()!=first[i]:
                        flicker+=1
                        if ink_center(piece)!=ink_center(Image.frombytes('RGB',piece.size,first[i])):drift+=1
                else:
                    first[i]=piece.tobytes()
                    a.decoded=a.measure(p.bg,np.array(phone(im)))
            avg=float(np.mean(np.asarray(im.convert('L'))))/255
            if prev is not None:peak=max(peak,abs(avg-prev))
            prev=avg
        if proc.stdout.read(1):raise RuntimeError('extra frame')
    if proc.returncode or len(first)!=len(p.labels) or flicker or drift or peak>.06:
        raise ValueError(f'{path.name} failed {flicker=} {drift=} {peak=}')
    return [N,drift,flicker,round(peak*100,5)]

def ink_center(im):
    a=np.asarray(im.convert('L'),dtype='f')
    weights=np.abs(a-np.median(a))
    return tuple(np.average(np.indices(a.shape),axis=(1,2),weights=weights+.01))

def table(path,cols,rows):
    with path.open('w',newline='',encoding='utf-8') as f:
        out=csv.writer(f,lineterminator='\n')
        out.writerow(cols.split())
        out.writerows(rows)

def render(data,out,clips):
    rows=[];overview=[];zones=[]
    for k,cfg in data.items():
        t0=time.monotonic()
        p=make(cfg)
        out.mkdir(exist_ok=True,parents=True)
        still=p.frame(77)
        still.save(out/(k+'.png'),compress_level=3)
        timing=['','','','']
        if k in clips:
            path=out/(k+'.mp4')
            encode(p,path)
        sec=round(time.monotonic()-t0,4)
        if k in clips:timing=readback(p,path)
        for kind,*box in p.avoid:zones.append([k,kind,*box])
        ratios=[]
        for i,a in enumerate(p.labels):
            dec=getattr(a,'decoded','')
            ratios.append(min(a.ratio,dec or a.ratio))
            rows.append([k,i,a.text,*a.box,a.start,a.limit,a.end,a.words,a.height,
                         round(a.height/H*100,3),round(a.ratio,4),round(dec,4) if dec else ''])
        hits=sum(overlap(v[1:],a.box) for a in p.labels for v in p.avoid)
        result=[k,min(a.height for a in p.labels),round(min(ratios),4),round(p.rate,4),hits,sec,*timing]
        overview.append(result)
        print(*result,flush=True)
    table(out/'summary.csv','id min_px min_contrast max_wps overlaps render_s frames jitter flicker peak_delta_pct',overview)
    table(out/'labels.csv','id n text x0 y0 x1 y1 start deadline end words min_px pct contrast decoded',rows)
    table(out/'protect.csv','id kind x0 y0 x1 y1',zones)
    return overview

def build():
    data=json.loads(GALLERY.read_text())
    with tempfile.TemporaryDirectory() as tmp:
        out=Path(tmp)
        overview=render(data,out,MOVIES)
        if max(row[5] for row in overview)>10:raise RuntimeError('over 10 seconds')
        if sorted(c['kind'] for c in data.values())!=sorted(list(TYPES)*2):raise ValueError('bad sample set')
        if len(list(out.glob('*.mp4')))!=6:raise ValueError('six movies required')
        matrix=[]
        for k in ['1a','1b']:
            for bg in ('paper','sky','earth','wall'):
                for side in ('left','right'):
                    p=make(dict(data[k],bg=bg,reader=side))
                    matrix.append([k,bg,side,p.x,p.y,min(a.height for a in p.labels),min(a.ratio for a in p.labels),
                                   sum(overlap(v[1:],a.box) for a in p.labels for v in p.avoid)])
        table(out/'placements.csv','id bg reader x y min_px min_ratio hits',matrix)
        archive=ROOT/'preview/words.zip'
        archive.parent.mkdir(exist_ok=True)
        with zipfile.ZipFile(archive,'w',compression=zipfile.ZIP_DEFLATED) as z:
            for f in sorted(out.glob('*')):z.write(f,f.name)
            for f in ['README.md','直し方.md','出どころ.md','licenses/OFL.txt']:z.write(ROOT/f,f)
        print(archive.stat().st_size,'bytes')
        if archive.stat().st_size>25000000:raise ValueError('archive too big')

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--gallery',action='store_true')
    ap.add_argument('--input',type=Path,help='one JSON object')
    ap.add_argument('--sample',default='1a')
    ap.add_argument('--out',type=Path,default=ROOT/'work')
    ap.add_argument('--movie',action='store_true')
    args=ap.parse_args()
    if args.gallery:return build()
    if args.input:k='custom';cfg=json.loads(args.input.read_text())
    else:k=args.sample;cfg=json.loads(GALLERY.read_text())[k]
    render({k:cfg},args.out,{k} if args.movie else set())

if __name__=='__main__':main()
