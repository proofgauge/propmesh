"""Frame-by-frame reconstruction, visibility and temporal tests. Does not require bpy."""
from pathlib import Path
import sys
import numpy as np
import time
import json
import csv
import os
import projection
import fusion as f
import passes

# Constant test settings. Independent of rendered reference or image errors.
WIDTH={'chamber':12,'folio':14,'grove':12,'letter':7}
WALL=(slice(242,434),slice(1470,1730))
CROPS={'chamber':(710,727),'folio':(420,365),'letter':(375,350),'grove':(265,181)}
N=96


def atomic(path,data):
    tmp=path.with_suffix('.partial')
    with tmp.open('wb') as out:
        np.save(out,data)
    os.replace(tmp,path)


def process(d,wait=False):
    key=d.name
    width=WIDTH[key]
    root=d/'cache'
    dest=d/'recon'
    dest.mkdir(exist_ok=True)
    while wait and not (root/'setup.json').exists():
        time.sleep(3)
    info=json.loads((root/'setup.json').read_text())
    fixed=f.prepare_reference(root/'fixed.npz',width)
    plate=projection.open_plate(root) if key=='letter' else None
    window={}
    for i in range(1,N+1):
        name=f'{i:03}'
        out=dest/(name+'.npy')
        meta=dest/(name+'.json')
        if out.exists() and meta.exists():
            continue
        start=time.perf_counter()
        window={j:b for j,b in window.items() if abs(j-i)<=1}
        for j in range(max(1,i-1),min(N,i+1)+1):
            if j in window:
                continue
            cache=root/f'raw-{j:06}.npz'
            pause=time.perf_counter()
            while wait and not cache.with_suffix('.json').exists():
                time.sleep(1.5)
            start+=time.perf_counter()-pause
            data=passes.load(cache)
            if plate is not None:
                window[j]=projection.prepare(data,j,plate,width)
            else:
                window[j]=f.prepare(data,fixed,info['moving_ids'],width,sparse=key=='chamber')
        linear,diag=f.resolve(i,window)
        if key in ('chamber','grove'):
            linear=f.silhouettes(linear,window[i])
        result=f.display(linear)
        diag['post_s']=time.perf_counter()-start
        atomic(out,result)
        if i==49:
            f.png(d/'test.png',result)
        if key=='chamber':
            wall=(result[WALL]@f.Y)
            diag['wall_mean']=float(wall.mean())
            if i>1:
                cur=window[i]
                prev=window[i-1]
                # A person has vacated a receiver. No outgoing link at
                # the newly uncovered pixels may refer to that person.
                revealed=cur['receiver']&~prev['receiver']
                dst,valid=f.route(cur,prev,-1)
                stale=valid&revealed&~prev['receiver'].ravel()[dst]
                diag.update(revealed=int(revealed.sum()),stale=int(stale.sum()))
                if stale.any():
                    raise AssertionError('Disocclusion rejected incorrectly')
        passes.write_json(meta,diag)
        if i%8==0:
            print(key,i,diag['post_s'],flush=True)


def errors(out,ref):
    delta=out.astype('f')-ref
    return float(np.abs(delta).mean()),float(np.sqrt((delta**2).mean()))


def check(d):
    dest=d/'recon'
    curr=prev=None
    rows=[]
    wall=[]
    top=[]
    if d.name=='chamber':
        with np.load(d/'cache/fixed.npz') as bg:
            fixed=bg['index']
        visible=np.ones_like(fixed,dtype=bool)
    for i in range(1,N+1):
        result=np.load(dest/f'{i:03}.npy')
        data=json.loads((dest/f'{i:03}.json').read_text())
        assert result.shape==(1080,1920,3) and result.dtype==np.uint8
        if d.name=='chamber':
            wall.append(result[WALL]@f.Y)
            top.append(result[:144]@f.Y)
            with np.load(d/f'cache/raw-{i:06}.npz') as curr_index:
                visible&=curr_index['index']==fixed
        lum=result@f.Y
        delta=np.abs(lum-curr) if i>1 else np.zeros_like(lum)
        r=dict(frame=i,mean=float(lum.mean()),mad=float(delta.mean()),
               large=float((delta>64).mean()),outlier=0.,post_s=data['post_s'],
               history=data['mean_history'],revealed=data.get('revealed',0),
               stale=data.get('stale',0))
        if i>=3:
            spike=(np.abs(curr-prev)>48)&(delta>48)&(np.abs(lum-prev)<4)
            rows[-1]['outlier']=float(spike.mean())
        rows.append(r)
        prev,curr=curr,lum
    out=Path('qa')
    out.mkdir(exist_ok=True)
    with (out/(d.name+'.csv')).open('w') as stream:
        writer=csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    means=np.array([r['mean'] for r in rows])
    transition=np.array([r['mad'] for r in rows])
    unusual=np.flatnonzero((transition[1:]>2.5*np.median(transition[1:])+1)|
                 (np.abs(np.diff(means))>3))+2
    flash=[r['frame'] for r in rows if r['large']>.15 or r['outlier']>.015]
    summary=dict(frames=N,mean_post_s=float(np.mean([r['post_s'] for r in rows])),
                 max_mean_delta=float(np.max(np.abs(np.diff(means)))),
                 peaks=unusual.tolist(),flashes=flash,uncovered=sum(r['revealed'] for r in rows),
                 stale=sum(r['stale'] for r in rows))
    if wall:
        # Keep the original window, including its obstruction report. Only
        # a wall point that stayed visible throughout measures wall noise.
        # Also audit a second, full-width strip with NO allowed occluders.
        original=np.array(wall)
        assert visible[:144].all() and visible[WALL].any()
        summary.update(unmasked_change_including_walker=float(original.mean((1,2)).std()))
        for name,values in [('wall',original[:,visible[WALL]]),
                            ('upper',np.array(top).reshape(N,-1))]:
            sigma=values.std(axis=0)
            summary[name+'_pixels']=int(values.shape[1])
            summary[name+'_mean_std']=float(np.std(values.mean(axis=1)))
            summary[name+'_pixel_std_mean']=float(np.mean(sigma))
            summary[name+'_pixel_std_p95']=float(np.percentile(sigma,95))
    print(d.name,summary,flush=True)
    passes.write_json(out/(d.name+'.json'),summary)
    if summary['peaks'] or flash or summary['stale'] or any(v>.5 for k,v in summary.items() if '_std' in k):
        raise RuntimeError('Temporal test failed')


if __name__=='__main__':
    for name in sys.argv[1:]:
        d=Path('build')/name
        process(d,wait=True)
        check(d)
