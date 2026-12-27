"""Check the effect of the cut on every camera pose, including object ownership."""
import csv,json,sys,subprocess
from PIL import ImageDraw,ImageFont
from metrics import *

MOVIES=['hall','sea']


def render(name):
    with (NUM/(name+'-objects.csv')).open() as fp:rows=list(csv.DictReader(fp))
    remap={int(r['node_after']):int(r['node']) for r in rows if int(r['node_after'])>=0}
    rigs=pair(name)
    # Both use fixed geometry and a single shadow array across all frames.
    for group,r in enumerate(rigs):
        table=np.array([0]+[1+(node if group==0 else remap[node]) for node,_ in r.nodes],'u4')
        if group:r.load(OUT/(name+'.shadow.npz'))
        count=len(r.path.eye)
        assert count==96
        with (WORK/f'{name}-{group}.rgb').open('wb') as images,(WORK/f'{name}-{group}.id').open('wb') as ids:
            for i in range(count):
                frame=r.frame(i,reuse=True)
                images.write(frame)
                ids.write(table[r.id])
                if i%24==23:print(name,group,i+1,flush=True)


def check(name):
    n,h,w=96,540,960
    def mem(group,typ):
        return np.memmap(WORK/f'{name}-{group}.{typ}',mode='r',
            dtype='u1' if typ=='rgb' else 'u4',shape=(n,h,w,3) if typ=='rgb' else (n,h,w))
    a,b=[mem(i,'rgb') for i in range(2)]
    ia,ib=[mem(i,'id') for i in range(2)]
    maxid=int(max(ia.max(),ib.max()))+1
    rows=[]
    for f,(source,result,x,y) in enumerate(zip(a,b,ia,ib)):
        q,local=quality(source,result)
        signs=[np.bincount(v.ravel(),minlength=maxid) for v in (x,y)]
        difference=signs[1]-signs[0]
        area_step=0 if not f else np.max(abs(difference-last))/(h*w)
        residual=gray(result)-gray(source)
        edge_step=0 if not f else float((abs(residual-prev)>32).mean())
        q.update(frame=f,owner_error=(x!=y).mean(),area_step=area_step,edge_step=edge_step,
                 jumps=int(area_step>.0005 or edge_step>.001))
        rows.append(q)
        last=difference
        prev=residual
    save_rows(NUM/(name+'-motion.csv'),rows)
    stats=dict(min_rgb=float(min(r['rgb'] for r in rows)),min_y=float(min(r['y'] for r in rows)),
               max_area_step=float(max(r['area_step'] for r in rows)),max_owner_diff=float(max(r['owner_error'] for r in rows)),
               max_edge_step=float(max(r['edge_step'] for r in rows)),jumps=sum(r['jumps'] for r in rows))
    print(name,stats,flush=True)
    (NUM/(name+'-motion.json')).write_text(json.dumps(stats,indent=2)+'\n')
    assert min(stats['min_rgb'],stats['min_y'])>.995 and not stats['jumps']
    encode(name,a,b)


def encode(name,a,b):
    path=SHOW/(name+'.mp4')
    n,h,w,_=a.shape
    ind=Image.new('RGB',(2*w,34),(23,26,32))
    dr=ImageDraw.Draw(ind)
    dr.text((13,7),'01    BEFORE',font=ImageFont.load_default(16),fill=(243,226,189))
    dr.text((w+13,7),'02    AFTER',font=ImageFont.load_default(16),fill=(243,226,189))
    top=np.asarray(ind)
    cmd=['ffmpeg','-v','error','-y','-f','rawvideo','-framerate','24','-s',f'{2*w}x{h+34}',
         '-pix_fmt','rgb24','-i','-','-an','-c:v','libx264','-pix_fmt','yuv420p',
         '-threads','2','-crf','18','-preset','medium','-movflags','+faststart',str(path)]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
        for x,y in zip(a,b):
            proc.stdin.write(top)
            proc.stdin.write(np.concatenate((x,y),axis=1))
        proc.stdin.close()
        assert proc.wait()==0
    metadata=json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_entries',
                'frame=pts_time:stream=width,height,duration,avg_frame_rate','-of','json',str(path)]))
    v=metadata['streams'][0]
    assert v['avg_frame_rate']=='24/1' and float(v['duration'])==4 and (v['width'],v['height'])==(1920,574)
    times=np.array([float(t['pts_time']) for t in metadata['frames']])
    assert len(times)==96 and abs(times-np.arange(96)/24).max()<1e-6
    subprocess.run(['ffmpeg','-v','error','-xerror','-threads','1','-i',str(path),'-f','null','-'],check=True)
    print(path.name,path.stat().st_size,flush=True)


if __name__=='__main__':
    for name in sys.argv[1:] or MOVIES:
        render(name)
        check(name)
