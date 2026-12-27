"""Measure light and colour, compare approved references, issue one grade per shot."""
import argparse,csv,re,shutil,math,json
from pathlib import Path
from itertools import groupby
from collections import defaultdict
from scipy.optimize import least_squares
from pixels import *

KEY=['place','hour','light','intent']
PATCH=['skin','white','sky']
LEVEL=['shadow','mid','highlight']
NAMES=['mean_r','mean_g','mean_b',*LEVEL,*(k+'_'+c for k in PATCH for c in 'rgb'),'background']
BANDS=[slice(i,i+3) for i in (6,9,12)]
LIMITS=np.array([.57,.020,.26])
MINIMUM=np.array([.127,.004,.068])
ZERO=np.zeros(3)
LABEL={'keep':'そのまま','grade':'補正','review':'基準を確認','redraw':'描き直し'}

def table(path,fields,rows):
    with Path(path).open('w',encoding='utf8',newline='') as f:
        w=csv.writer(f,lineterminator='\n');w.writerow(fields)
        for row in rows:w.writerow(['' if isinstance(x,float) and not np.isfinite(x) else x for x in row])

def region(box,shape):
    x,y,w,h=map(float,box.split())
    if not (0<=x<x+w<=1.000001 and 0<=y<y+h<=1.000001):raise ValueError('Invalid ROI')
    u,v=np.meshgrid((np.arange(shape[1])+.5)/shape[1],(np.arange(shape[0])+.5)/shape[0])
    return (x<=u)&(u<x+w)&(y<=v)&(v<y+h)

def measure(path,row):
    rgb,alpha,_=read(path)
    peak=float(rgb.max())
    step=max(1,math.ceil(max(rgb.shape[:2])/256))
    a=np.maximum(rgb[::step,::step],0)
    valid=np.ones(a.shape[:2],bool) if alpha is None else alpha[::step,::step,0]>.97
    if valid.sum()<24:raise ValueError('Not enough opaque pixels')
    lum=a @ Y
    r,g,b=np.moveaxis(encode(a),2,0)
    # Optional marks are preferable in mixed lighting. Fallbacks do not identify people.
    candidates=[(r>g*1.075)&(g>b*1.075)&(r-b>.085)&(r<.98)&(g>.095),
                (np.minimum(r,np.minimum(g,b))>.42)&(np.ptp(encode(a),axis=2)<.16),
                (b>r+.037)&(b>g)&(g>.17)&(np.arange(a.shape[0])[:,None]<.49*a.shape[0])]
    values=[*np.mean(a[valid],0,dtype=float),*np.quantile(lum[valid],[.05,.5,.95])]
    bg=valid.copy()
    for i,k in enumerate(PATCH):
        mark=row.get(k,'').strip()
        auto=not mark
        mask=valid&(candidates[i] if auto else False if mark=='-' else region(mark,valid.shape))
        if k=='skin':bg&=~mask
        if mask.sum()<(max(16,.008*valid.sum()) if auto else 4):values.extend([np.nan]*3)
        else:values.extend(np.median(a[mask],0))
    return np.array(values+[np.mean(lum[bg]) if bg.any() else np.nan],float),peak

def median(v):
    return np.array([np.median(col[np.isfinite(col)]) if np.isfinite(col).any() else np.nan for col in np.array(v).T])

def shots(sheet):
    sheet=Path(sheet)
    with sheet.open(encoding='utf-8-sig',newline='') as f:
        reader=csv.DictReader(f)
        if not set(['id','file',*KEY])<=set(reader.fieldnames or []):raise ValueError('Missing columns')
        rows=list(reader)
    if not rows:raise ValueError('Empty table')
    seen=set()
    for sid,items in groupby(rows,key=lambda r:r['id']):
        if not re.fullmatch('[a-zA-Z0-9][a-zA-Z0-9_-]{0,60}',sid) or sid in seen:raise ValueError('Invalid or repeated id')
        seen.add(sid)
        group=list(items)
        keys={tuple(r[k].strip() for k in KEY) for r in group}
        if len(keys)!=1 or not all(next(iter(keys))):raise ValueError('Inconsistent lighting group')
        files=[sheet.parent/r['file'] for r in group]
        data,peak=zip(*(measure(path,r) for path,r in zip(files,group)))
        yield dict(id=sid,key=keys.pop(),v=median(data),files=files,peak=max(peak))

def learn(sheet,rules):
    base=defaultdict(list)
    for s in shots(sheet):base[s['key']].append(s['v'])
    rows=[]
    for key,items in base.items():
        ref=median(items)
        variation=np.array([fit(x,ref)[0] for x in items])
        dead=np.maximum(MINIMUM,3.5*np.median(np.abs(variation),axis=0))
        dead=np.minimum(dead,LIMITS*.65)
        rows.append([*key,len(items),*ref,*dead])
    table(rules,[*KEY,'samples',*NAMES,'ev_tolerance','lift_tolerance','warm_tolerance'],rows)

def profiles(path):
    d={}
    with Path(path).open(encoding='utf-8-sig',newline='') as f:
        for row in csv.DictReader(f):
            key=tuple(row[k] for k in KEY)
            v=np.array([float(row[n]) if row[n] else np.nan for n in NAMES])
            tol=np.array([float(row[k+'_tolerance']) for k in ['ev','lift','warm']])
            if key in d or not np.isfinite(v[:6]).all() or not np.all((0<tol)&(tol<LIMITS)):
                raise ValueError('Duplicate or invalid colour rule')
            d[key]=(v,tol)
    return d

def predict(v,p):
    gain,lift=coeffs(*p)
    q=v.copy()
    for s in [slice(0,3),*BANDS]:q[s]=np.maximum(v[s]*gain+lift,0)
    ratio=np.dot(v[:3]*gain,Y)/max(.001,np.dot(v[:3],Y))
    q[3:6]=np.maximum(v[3:6]*ratio+lift,0)
    q[-1]=max(0,v[-1]*ratio+lift)
    return q

def fit(v,ref):
    good=np.isfinite(v)&np.isfinite(ref)
    weights=np.array([.68]*3+[.79,.39,.59]+[.63]*3+[1.13]*3+[.88]*3+[.21])
    def residual(p):
        a=predict(v,p)[good]
        scale=ref[good]+.027
        return (a-ref[good])/scale*weights[good]
    result=least_squares(residual,[0.,0.,0.],bounds=([-3,-.12,-1],[3,.12,1]),loss='soft_l1',f_scale=.041)
    return result.x,float(np.median(np.abs(result.fun)))

def mean(v):return float(v[:3] @ Y)
def ratio(a,b):return float(np.log2((max(0,a)+.002)/(max(0,b)+.002)))
def analyse(v,rule,prev=None):
    if rule is None:return 'review',['unknown_group'],ZERO,0.
    ref,tol=rule
    raw,error=fit(v,ref)
    flags=[]
    if abs(raw[0])>=tol[0]:flags.append('level')
    if abs(raw[1])>=tol[1]:flags.append('shadows')
    if abs(raw[2])>=tol[2]:flags.append('temperature')
    face=ref[6:9] @ Y
    current=v[6:9] @ Y
    if np.isfinite(face+current+v[-1]+ref[-1]):
        if current<.72*v[-1] and ratio(current,v[-1])<ratio(face,ref[-1])-.54:
            flags.append('face')
    if prev is not None:
        actual=ratio(mean(v),mean(prev[0]))
        wanted=ratio(mean(ref),mean(prev[1]))
        if actual>.49 and actual-wanted>.36 and ratio(mean(v),mean(ref))>.124:flags.append('rise')
    if abs(ratio(mean(v),mean(ref)))>.77:flags.append('range')
    if error>.095:flags.append('mismatch')
    if not flags:return 'keep',[],ZERO,error
    excessive=(np.abs(raw)>LIMITS).any() or error>.095 or 'range' in flags
    if 'face' in flags:
        corrected=predict(v,raw)
        if ratio(corrected[6:9] @ Y,corrected[-1])<ratio(face,ref[-1])-.4:excessive=True
    if excessive:return 'redraw',flags,ZERO,error
    return 'grade',flags,raw.round(7),error

def run(sheet,rules,out,write_images=False):
    out=Path(out)
    library=profiles(rules)
    data=list(shots(sheet))
    if out.resolve() in {p.resolve().parent for s in data for p in s['files']}:
        raise ValueError('Use a distinct output directory')
    for s in data:
        if any(p.resolve().is_relative_to(out.resolve()) for p in s['files']):
            raise ValueError('Keep inputs outside the output directory')
    for sub in ['lut','blender']+(['corrected'] if write_images else []):(out/sub).mkdir(exist_ok=True,parents=True)
    prev=None
    measures=[];results=[]
    for s in data:
        v,key,sid=s['v'],s['key'],s['id']
        row=library.get(key)
        status,flags,p,err=analyse(v,row,prev)
        prev=(v,row[0]) if row else None
        if key[1] in ['night','夜'] and status=='grade' and mean(predict(v,p))>mean(row[0])*1.15+.004:
            status,flags,p='redraw',flags+['night_limit'],ZERO
        gain,lift=coeffs(*p)
        lut=out/'lut'/(sid+'.cube')
        settings=out/'blender'/(sid+'.json')
        limit=max(1,math.ceil(s['peak']))
        if status=='grade':
            cube(lut,p,limit)
            settings.write_text(json.dumps(dict(id=sid,ev=p[0],shadows=p[1],warmth=p[2],
                multiply=gain.tolist(),offset=lift,input_max=limit),indent=2)+'\n')
        else:
            for f in [lut,settings]:
                if f.is_file():f.unlink()
        if write_images:
            for j,f in enumerate(s['files']):
                target=out/'corrected'/f'{sid}-{j:04d}{f.suffix.lower()}'
                if target.resolve()==f.resolve():raise ValueError('Output would replace input')
                if status=='grade':
                    rgb,a,bits=read(f)
                    write(target,grade(rgb,p),a,bits)
                else:shutil.copyfile(f,target)
        s.update(result=status,why=flags,controls=p,after=predict(v,p))
        measures.append([sid,*key,*v,mean(v),mean(s['after'])])
        results.append([sid,len(s['files']),status,'+'.join(flags),*p,*gain,lift,round(err,6),LABEL[status]])
    table(out/'levels.csv',['id',*KEY,*NAMES,'linear_y','estimated_y'],measures)
    table(out/'decisions.csv','id frames result reason ev lift warmth red green blue offset residual label'.split(),results)
    from plots import graph
    graph(data,out/'curve.png')
    return data

if __name__=='__main__':
    p=argparse.ArgumentParser()
    sub=p.add_subparsers(dest='action',required=True)
    for cmd in ['learn','run']:
        task=sub.add_parser(cmd)
        task.add_argument('sheet',type=Path);task.add_argument('rules',type=Path)
        if cmd=='run':
            task.add_argument('out',type=Path);task.add_argument('--write-images',action='store_true')
    args=vars(p.parse_args())
    {'learn':learn,'run':run}[args.pop('action')](**args)
