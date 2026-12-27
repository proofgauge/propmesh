"""Report wall time per node for custom static shots and write the A/B pair."""
from pathlib import Path
from collections import defaultdict
import csv,argparse
from draw import Render,np,Image
from diet import save_rows


def profile(source,track,optimized,frames,cache):
    out=Path(optimized)
    with out.with_suffix('.items.csv').open() as fp:
        rows=list(csv.DictReader(fp))
    rigs=[Render(source,track),Render(out,track)]
    if not frames:
        n=len(rigs[0].path.eye)
        frames=sorted(set([0,n//2,n-1]))
    if min(frames)<0 or max(frames)>=len(rigs[0].path.eye):
        raise ValueError('Use zero-based camera indices')
    totals=[]
    for k,r in enumerate(rigs):
        label=['before','after'][k]
        r.bind()
        if k and cache:r.load(out.with_suffix('.shadow.npz'))
        timed=[]
        for i in frames:
            img=r.frame(i,reuse=bool(k and cache))
            timed.append(r.timer.copy())
            a,b=r.timer.sum(0)
            totals.append(dict(version=label,frame=i,shadow_s=a,camera_s=b,other_s=r.seconds-a-b,total_s=r.seconds))
            Image.fromarray(img).save(out.with_suffix(f'.{label}-{i:04d}.png'))
        means=np.mean(timed,axis=0)
        table={idx:means[j] for j,(idx,_) in enumerate(r.nodes)}
        for item in rows:
            idx=int(item['node_after' if k else 'node'])
            a,b=table.get(idx,(0,0))
            item.update({label+'_shadow_s':a,label+'_camera_s':b,label+'_total_s':a+b})
    save_rows(out.with_suffix('.objects.csv'),sorted(rows,key=lambda r:-r['before_total_s']))
    save_rows(out.with_suffix('.frames.csv'),totals)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('source')
    p.add_argument('camera')
    p.add_argument('optimized')
    p.add_argument('--frames',nargs='+',type=int)
    p.add_argument('--cached',action='store_true')
    args=p.parse_args()
    profile(args.source,args.camera,args.optimized,args.frames,args.cached)
