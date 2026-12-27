"""Generate references and independent test variations, then evaluate the written files."""
from pathlib import Path
import csv,json,shutil,time
from collections import Counter
from scipy.ndimage import map_coordinates
from samples import samples,picture,changed,GROUPS
from continuity import *
from plots import plate

D=Path('work/inputs')
OUT=Path('work/out')
def get(path):
    with open(path,encoding='utf8',newline='') as f:return list(csv.DictReader(f))

def evaluate(cases,truth):
    measures=[];seen=normal=0;missed=[]
    chosen=set()
    for s,t in zip(cases[:70],truth):
        key=s['id']
        before=s['files'][0]
        p=OUT/'corrected'/(key+'-0000'+before.suffix)
        a=read(before)[0];b=read(p)[0]
        master=read(before.with_name('target'+before.name))[0]
        errors=[float(delta(q,master).mean()) for q in (a,b)]
        keep=t['tag']=='ok'
        if keep:
            normal+=1
            assert s['result']=='keep'
            assert before.read_bytes()==p.read_bytes()
            assert not (OUT/'lut'/(key+'.cube')).exists()
        else:
            seen+=s['result']=='grade'
            if s['result']!='grade':missed.append(key)
            assert s['result']!='redraw'
            # One pair in each light, selected by preassigned id in order of appearance.
            if s['key'][1] not in chosen and t['tag'] in ['drop','mix','rise','tint']:
                plate(s,errors,OUT/(s['key'][1]+'.png'));chosen.add(s['key'][1])
        if s['key'][1]=='night':
            assert np.mean(b @ Y)<.090 and np.mean(b @ Y)<=1.19*np.mean(master @ Y)
        measures.append([key,t['tag'],s['key'][1],s['result'],*map(lambda v:round(v,6),errors)])
    assert len(chosen)==3
    table('colours.csv','id variation hour decision before_dE76 after_dE76'.split(),measures)
    stats=np.array([q[-2:] for q in measures if q[1]!='ok'])
    print('corrected',seen,'kept',normal,'mean',stats.mean(0),'max',stats[:,1].max(),'missed',missed,flush=True)
    assert seen>36 and normal==30 and len(stats)==40 and stats[:,1].mean()<3
    assert all(s['result']=='redraw' for s in cases[70:72])
    assert 'face' in cases[70]['why'] and 'rise' in cases[71]['why']
    return stats.mean(0),seen,normal

def luts():
    worst=0;n=0
    rng=np.random.default_rng(551)
    for path in (OUT/'lut').glob('s*.cube'):
        settings=json.loads((OUT/'blender'/(path.stem+'.json')).read_text())
        dim=int(path.open().readline().split()[-1])
        limits=settings['input_max']
        grid=np.loadtxt(path,skiprows=3).reshape(dim,dim,dim,3)
        values=rng.random((200,3))*limits
        coords=values.T[::-1]*(dim-1)/limits
        actual=np.column_stack([map_coordinates(grid[...,i],coords,order=1) for i in range(3)])
        via_nodes=values*np.array(settings['multiply'])+settings['offset']
        err=float(np.abs(actual-via_nodes).max())
        worst=max(worst,err);n+=len(values)
    assert n>7000 and worst<1e-7
    return n,worst

def stream():
    folder=Path('work/move')
    folder.mkdir(exist_ok=True)
    fields=['id','file',*KEY,*PATCH]
    a,boxes=picture(1,461,320)
    frames=[]
    for j in range(120):
        # Moving foreground on constant lighting. Fixed background meter at upper left.
        b=a.copy()
        x=55+int(75*(1+math.sin(j*math.pi/60)))
        b[150:167,x:x+17]=[.14,.064,.023]
        b*=.788
        f=f'f{j:03d}.png'
        write(folder/f,b,None,8)
        frames.append(['pass1',f,*GROUPS[1],*boxes])
    table(folder/'sequence.csv',fields,frames)
    shots_out=run(folder/'sequence.csv','rules.csv','work/clip',True)
    assert len(shots_out)==1 and shots_out[0]['result']=='grade'
    y=[];errors=[]
    for j,r in enumerate(frames):
        raw=read(folder/r[1])[0]
        actual=read(Path('work/clip/corrected')/f'pass1-{j:04d}.png')[0]
        pred=grade(raw,shots_out[0]['controls'])
        errors.append(float(np.abs(encode(actual)-encode(pred)).max()))
        y.append(float((actual[:33,:29] @ Y).mean()))
    assert max(errors)<=.501/255 and np.ptp(y)==0
    return len(y),float(np.ptp(y)),max(errors)

def fallback():
    for sheet in ['anchors','sequence']:
        rows=get(D/(sheet+'.csv'))
        fields=['id','file',*KEY]
        table(D/(sheet+'-auto.csv'),fields,[[r[k] for k in fields] for r in rows[:70]])
    learn(D/'anchors-auto.csv','work/auto.csv')
    out=run(D/'sequence-auto.csv','work/auto.csv','work/automatic')
    auto=[]
    for s,truth in zip(out,get(D/'truth.csv')):
        a=s['files'][0]
        tag=truth['tag']
        origin=read(a.with_name('target'+a.name))[0]
        adjusted=grade(read(a)[0],s['controls'])
        auto.append([s['id'],tag,s['result'],round(float(delta(adjusted,origin).mean()),6)])
    table('automatic.csv','id variation decision after_dE76'.split(),auto)
    a=[r for r in auto if r[1]!='ok']
    n=sum(r[2]=='grade' for r in a);false=sum(r[2]!='keep' for r in auto if r[1]=='ok')
    print('No marks',n,false,np.mean([r[3] for r in a]))
    de=float(np.mean([r[3] for r in a]))
    assert n>36 and false==0 and de<3
    return n,false,de

def formats():
    d=Path('work');rng=np.random.default_rng(56)
    for bits in [8,16,32]:
        a=rng.random((57,63,3)).astype('f')*(3 if bits==32 else 1)
        alpha=rng.random((57,63,1)).astype('f')
        path=d/('channels'+('.png' if bits!=32 else '.exr'))
        write(path,a,alpha,bits)
        rgb,op,depth=read(path)
        lim=0 if bits==32 else 1.16/((1<<bits)-1)
        assert depth==bits and abs(a-rgb).max()<=lim and abs(op-alpha).max()<=lim
    assert np.linalg.norm(lab(np.ones(3))-[100,0,0])<.001
    assert np.linalg.norm(lab(np.array([1.,0.,0.]))-[53.241,80.092,67.203])<.003
    assert analyse(np.zeros(16),None)[0]=='review'

def test():
    if not (D/'sequence.csv').is_file():samples()
    formats()
    learn(D/'anchors.csv','rules.csv')
    start=time.perf_counter()
    shots_out=run(D/'sequence.csv','rules.csv',OUT,True)
    duration=time.perf_counter()-start
    assert len(shots_out)==190 and duration<180
    means,seen,normal=evaluate(shots_out,get(D/'truth.csv'))
    count,err=luts()
    frames,flat,peak=stream()
    n,false,de=fallback()
    rows=[['cpu_wall_s',round(duration,4)],['shots',len(shots_out)],['changed_found',seen],
        ['correct_kept',normal],['before_dE76',means[0]],['after_dE76',means[1]],['lut_points',count],
        ['lut_max_error',err],['clip_frames',frames],['constant_patch_range',flat],['clip_peak_code_error',peak*255],
        ['unmarked_found',n],['unmarked_false',false],['unmarked_dE76',de]]
    table('results.csv',['test','value'],rows)
    print('Finished',len(rows),'checks')

if __name__=='__main__':test()
