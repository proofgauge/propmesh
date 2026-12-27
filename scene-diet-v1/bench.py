"""Time independent still renders and record all object passes, in seconds."""
import sys,json,time,csv,math
from statistics import median
from draw import ROOT,WORK,Render,np,Image
from diet import optimize,save_rows

NAMES=['garden','hall','crowd','city','sea']
NUM=ROOT/'numbers'
OUT=ROOT/'output'
IN=ROOT/'input'
FRAMES=[0,12,24,36,48,60,72,84,95,42,68,19]
SHOW=WORK/'show'
for folder in (SHOW,NUM,OUT):folder.mkdir(parents=True,exist_ok=True)


def pair(name):
    track=IN/(name+'.json')
    return tuple(Render(d/(name+'.glb'),track) for d in (IN,OUT))


def bench(name):
    path=name+'.glb'
    start=time.perf_counter()
    stats=optimize(IN/path,IN/(name+'.json'),OUT/path,bake=True)
    stats['total_s']=time.perf_counter()-start
    print(name,'optimize',round(stats['total_s'],4),'triangles',stats['tri_before'],stats['tri_after'],flush=True)
    assert stats['total_s']<30
    rigs=pair(name)
    measurements=[]
    timings=[[],[],[]]
    for r in rigs:r.frame(6)
    labels=['before','after','baked']
    for k,frame in enumerate(FRAMES):
        for group in ([0,1] if k%2==0 else [1,0]):
            r=rigs[group]
            img=r.frame(frame)
            t=r.seconds
            a,b=r.timer.sum(0)
            measurements.append(dict(frame=frame,version=labels[group],shadow_s=a,camera_s=b,other_s=t-a-b,total_s=t))
            timings[group].append(r.timer.copy())
            np.save(WORK/f'{name}-{group}-{frame}.npy',img)
    r=rigs[1]
    start=time.perf_counter()
    r.load(OUT/(name+'.shadow.npz'))
    stats['map_read_s']=time.perf_counter()-start
    for frame in FRAMES:
        img=r.frame(frame,reuse=True)
        assert np.array_equal(img,np.load(WORK/f'{name}-1-{frame}.npy'))
        a,b=r.timer.sum(0)
        assert a==0
        measurements.append(dict(frame=frame,version='baked',shadow_s=a,camera_s=b,other_s=r.seconds-b,total_s=r.seconds))
        timings[2].append(r.timer.copy())
    save_rows(NUM/f'{name}-times.csv',measurements)
    with (OUT/f'{name}.items.csv').open() as fp:items=list(csv.DictReader(fp))
    for i,label in enumerate(labels):
        means=np.asarray(timings[i]).mean(0)
        bynode={idx:means[k] for k,(idx,_) in enumerate(rigs[min(i,1)].nodes)}
        for row in items:
            key=int(row['node' if i==0 else 'node_after'])
            a,b=bynode.get(key,(0.,0.))
            row[label+'_shadow_s']=float(a)
            row[label+'_camera_s']=float(b)
            row[label+'_total_s']=float(a+b)
        for stage in ('total','shadow','camera'):
            stats[label+'_'+stage]=median(q[stage+'_s'] for q in measurements if q['version']==label)
    items.sort(key=lambda x:x['before_total_s'],reverse=True)
    save_rows(NUM/f'{name}-objects.csv',items)
    for ext in ('images','lod','bake'):
        src=OUT/f'{name}.{ext}.csv'
        if src.is_file():(NUM/f'{name}-{ext}.csv').write_bytes(src.read_bytes())
    stats['saving']=1-stats['baked_total']/stats['before_total']
    stats['plain_saving']=1-stats['after_total']/stats['before_total']
    stats['both_warm_saving']=1-stats['after_camera']/stats['before_camera']
    stats['including_setup']=1-(stats['baked_total']+(stats['total_s']+stats['map_read_s'])/96)/stats['before_total']
    (NUM/f'{name}.json').write_text(json.dumps(stats,indent=2,ensure_ascii=False)+'\n')
    print(name,stats['before_total'],stats['after_total'],stats['baked_total'],stats['plain_saving'],stats['saving'],stats['including_setup'],flush=True)


if __name__=='__main__':
    for name in sys.argv[1:] or NAMES:bench(name)
