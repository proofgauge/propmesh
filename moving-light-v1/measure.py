"""24 Hz checks on linear-track exports, raw frames and decoded movies."""
from pathlib import Path
import csv,argparse,json,subprocess
import numpy as np
from base.fire import measure
from films import WORK,ROOT,WIDTH,QA,DEST,MOVIES
H=WIDTH*9//16
COUNT=192


def encode(name,q):
    path=DEST/(name+'.mp4')
    subprocess.run(['ffmpeg','-y','-v','error','-f','rawvideo','-framerate','24','-s',f'{WIDTH}x{H}',
          '-pixel_format','rgb24','-i',str(WORK/(name+'.rgb')),'-an','-c:v','libx264','-pix_fmt','yuv420p',
          '-threads','2','-preset','medium','-crf',str(q),'-g','192','-movflags','+faststart',str(path)],check=True)
    print(name,path.stat().st_size,flush=True)


def decoded(name):
    path=DEST/(name+'.mp4')
    info=json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_entries',
        'stream=width,height,avg_frame_rate,duration:frame=pts_time','-of','json',str(path)]))
    v=info['streams'][0]
    assert v['avg_frame_rate']=='24/1' and int(v['width'])==WIDTH and int(v['height'])==H
    assert float(v['duration'])==8
    times=np.array([float(t['pts_time']) for t in info['frames']])
    assert len(times)==COUNT and np.max(abs(times-np.arange(COUNT)/24))<1.e-6
    with subprocess.Popen(['ffmpeg','-v','error','-threads','1','-i',str(path),'-f','rawvideo',
                         '-pix_fmt','gray','-threads','1','-'],stdout=subprocess.PIPE) as p:
        for i in range(COUNT):yield np.frombuffer(p.stdout.read(WIDTH*H),dtype='B').reshape(H,WIDTH).astype('i2')
        assert not p.stdout.read(1) and p.wait()==0


def raw(name):
    file=WORK/(name+'.rgb')
    assert file.stat().st_size==COUNT*WIDTH*H*3
    src=np.memmap(file,mode='r',dtype='B',shape=(COUNT,H,WIDTH,3))
    for x in src:
        a,b,c=x.astype('i4').transpose(2,0,1)
        yield ((54*a+183*b+19*c+128)//256).astype('i2')


def inspect(name,pre):
    tags=np.load(WORK/(name+'-regions.npy'))
    result=[]
    past=prev=None
    for i,frame in enumerate(raw(name) if pre else decoded(name)):
        if not i:first=frame
        diff=abs(frame-prev) if i else np.zeros_like(frame)
        mean=frame.mean()
        # Single-frame brightness jumps, high-area reversals and local edge shimmer.
        row=dict(index=i,Y=mean,black=(frame<=15).mean(),delta=diff.mean(),mean_step=abs(mean-prev.mean()) if i else 0,
                 spike88=0,edge16=0,flash32=0)
        if name=='lamps':
            row.update(face=np.mean(frame[tags==3]),hands=np.mean(frame[tags==4]))
        if past is not None:
            back=abs(prev-past)
            same=abs(frame-past)
            turn=(prev-past).astype('i4')*(frame-prev)<0
            result[-1]['edge16']=float(((back>16)&(diff>16)&(same<5)).mean())
            result[-1]['spike88']=float(((back>88)&(diff>88)&(same<24)).mean())
            result[-1]['flash32']=float(((back>32)&(diff>32)&turn).mean())
        result.append(row)
        past,prev=prev,frame
    assert len(result)==COUNT
    label='raw' if pre else 'decoded'
    with (QA/(name+'-'+label+'.csv')).open('w',newline='') as fp:
        wr=csv.DictWriter(fp,fieldnames=result[0],lineterminator='\n')
        wr.writeheader()
        wr.writerows(result)
    def peak(k):return float(max(x[k] for x in result))
    def events(k,limit):return sum(int(x[k]>limit) for x in result)
    stats=dict(name=name,kind=label,mean_delta=peak('delta'),mean_step=peak('mean_step'),
               jumps=events('delta',4),flashes=events('flash32',.001),shimmer=events('edge16',.0001),
               spike88=peak('spike88'),edge16=peak('edge16'),black=peak('black'),
               change=float(abs(frame-first).mean()))
    if name=='lamps':
        stats['face']=float(min(r['face'] for r in result))
        stats['hands']=float(min(r['hands'] for r in result))
        stats['scene_Y_range']=measure([r['Y'] for r in result])[0]['range_pct']
    print(json.dumps(stats),flush=True)
    return stats


def guard(r):
    assert not r['jumps'] and not r['flashes'] and not r['shimmer'] and r['spike88']<=.005,r
    assert r['black']<=.2,r
    if r['name']=='lamps':assert min(r['face'],r['hands'])>38 and r['scene_Y_range']<=6
    else:assert r['change']>2


def sources(name):
    with (QA/(name+'-lights.csv')).open() as f:rows=list(csv.DictReader(f))
    assert [int(r['frame']) for r in rows]==list(range(COUNT))
    report={}
    for k in rows[0]:
        if k.endswith('_cd'):
            v,_=measure([float(r[k]) for r in rows])
            report[k]=v
            assert v['range_pct']<=6 and v['fastest_hz']<3
    return report


def run(name,quality):
    DEST.mkdir(exist_ok=True,parents=True)
    if quality:encode(name,quality)
    summary=dict(sources=sources(name),runs=[inspect(name,True),inspect(name,False)])
    (WORK/(name+'-result.json')).write_text(json.dumps(summary,indent=2)+'\n')
    for result in summary['runs']:guard(result)


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('names',nargs='*')
    p.add_argument('--quality',type=int,default=16)
    args=p.parse_args()
    for key in args.names or MOVIES:run(key,args.quality)
