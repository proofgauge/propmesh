"""Local shot-table diagnostics. No data leaves the process."""
from __future__ import annotations
import argparse
import json
import math
from pathlib import Path, PureWindowsPath

SIZES=['wide','medium','close','detail']
JP=['全景','中景','寄り','細部']
ACTIONS=['scale','axis','gaze','light','hold']
LIMITS={'run':3,'heading':12,'jump':.35,'pause':10.,'match':.89}
REQUIRED='id place person scale angle gaze light seconds words action'.split()
TEXT='id place person words action looks_at motif prop sound'.split()
FLAGS='cutaway deliberate reset cross adapt'.split()

def read_thumb(folder,name):
    from PIL import Image
    if not isinstance(name,str) or PureWindowsPath(name).name!=name or ':' in name:
        raise ValueError('thumbnail must be a local filename')
    p=folder/name
    if p.is_symlink() or p.suffix.lower() not in ('.jpg','.jpeg','.png'):
        raise ValueError('expected an ordinary PNG or JPEG')
    with Image.open(p,formats=['PNG','JPEG']) as im:
        if max(im.size)>2048:raise ValueError('thumbnail too large')
        rgb=im.convert('RGB').resize((12,8),Image.Resampling.BOX)
        px=[(.2126*r+.7152*g+.0722*b)/255 for r,g,b in rgb.get_flattened_data()]
    centre=sum(px)/len(px)
    v=[x-centre for x in px]
    norm=max(.01,math.sqrt(sum(t*t for t in v)))
    return centre,[t/norm for t in v]

def number(x):
    return type(x) in (int,float) and math.isfinite(x)

def prepare(data,folder):
    if not isinstance(data,list) or not data:raise ValueError('empty or invalid list')
    seen=set()
    rows=[]
    for n,row in enumerate(data,1):
        def check(test,field):
            if not test:raise ValueError(f'row {n} invalid {field}')
        check(isinstance(row,dict) and all(k in row for k in REQUIRED),'fields')
        r=dict(row)
        for k in TEXT:check(isinstance(r.get(k,''),str),k)
        for k in FLAGS:check(type(r.get(k,False))==bool,k)
        check(r['id'].strip() and r['id'] not in seen,'id')
        seen.add(r['id'])
        check(r['place'].strip(),'place')
        check(r['scale'] in SIZES,'scale')
        check(number(r['angle']),'angle')
        check(type(r['gaze'])==int and r['gaze'] in [-1,0,1],'gaze')
        check(number(r['seconds']) and r['seconds']>0,'seconds')
        check(number(r['light']) and 0<=r['light']<=1,'light')
        check(isinstance(r.get('events',[]),list),'events')
        prev=0.
        for t in r.get('events',[]):
            check(number(t) and prev<t<r['seconds'],'events')
            prev=t
        r['_l']=r['light']
        r['_v']=[]
        if 'thumb' in r:
            check(folder is not None,'thumbnail directory')
            r['_l'],r['_v']=read_thumb(Path(folder),r['thumb'])
        rows.append(r)
    return rows

def links(a,b):
    same=bool(a.get('motif')) and a.get('motif')==b.get('motif')
    corr=sum(x*y for x,y in zip(a['_v'],b['_v']))
    return same or corr>=LIMITS['match'],round(corr,3)

def size(r):
    i=SIZES.index(r['scale'])
    if i==0:return 2
    if i==1:return 3 if r.get('prop') else 0
    return i-2

def proposal(code,note,patch,extra=0):
    return dict(method=code,description=note,added_shots=extra,change=patch)

def ideas(a,r,issues,span,offset=0.):
    # Each suggestion describes an alternative, never an automatic edit.
    k=size(r)
    if 'axis' in issues:
        before=SIZES.index(a['scale'])
        k=before+2 if before<2 else before-2
    obj=r.get('prop') or r.get('motif') or ('手元' if r['person'] else '場所を示す物')
    a=a or r
    shape,score=links(a,r)
    start=offset+min(span*.42,4.2)
    clip=min(1.8,span*.25)
    purpose=f'{obj}の動きを見せる' if k>=2 else f'{obj}と周囲の関係を見せる'
    shift=proposal('scale',f'同じ位置で{JP[k]}に切り替え、{purpose}。',{'scale':SIZES[k]})
    detail=proposal('insert',f'{obj}の細部を{clip:g}秒切り出して戻す。前後の音は残す。',
                    {'insert':obj,'at_s':round(start,6),'duration_s':round(clip,6),'scale':'detail'},2)
    # A replacement counts zero. A cut-in with a return becomes three shots.
    if 'gaze' in issues:
        peers=r['person']!=a['person']
        sign=-a['gaze'] if peers else a['gaze']
        side='右' if sign>0 else '左'
        match=proposal('eyeline',f'目線を画面{side}へ向け、前の視線と対応させる。',{'gaze':sign})
        other=proposal('insert',f'{obj}の寄りを間に挟み、戻りで目線を{side}へ向ける。',
                       {'insert':obj,'scale':'detail','duration_s':clip,'at_s':0,'gaze':sign},1)
        return [match,other]
    if 'light' in issues:
        target=round((r['_l']+a['_l'])/2,3)
        first=proposal('light-match',f'切り際の明部を同じ位置に置き、前の終端と次の冒頭の明るさを{target:.2f}に寄せる。',
                       {'out_luma':target,'in_luma':target})
        if a['place']!=r['place'] or r.get('reset'):
            second=proposal('fade','区切りが分かるように前の末尾を暗くし、次の冒頭で光を戻す。',
                            {'fade_out_in_s':round(min(.6,a['seconds']*.4,r['seconds']*.4),3)})
        else:
            second=proposal('balance','次の絵の明るさを前に合わせ、明暗差の小さな同じ物で切る。',{'light':round(a['_l'],3)})
        return [first,second]
    if 'hold' in issues:
        return [detail,proposal('reframe',f'{start:g}秒で{JP[k]}に切り替え、残りは{obj}に注目させる。',
                                {'split_at_s':round(start,6),'scale':SIZES[k]},1)]
    if shape:
        feature=r.get('motif') or '明暗の輪郭'
        second=proposal('shape-match',f'前後の「{feature}」を同じ画面位置に重ね、{JP[k]}へつなぐ。',{'match':feature,'scale':SIZES[k]})
    elif (r.get('sound') or r['words']) and a['seconds']>=.6:
        second=proposal('sound-lead',f'次の音を0.3秒先に出し、その後に{JP[k]}へつなぐ。',
                        {'sound_lead_s':.3,'scale':SIZES[k]})
    else:
        second=detail
    return [shift,second]

def analyse(data,folder=None):
    rows=prepare(data,folder)
    warnings=[]
    uniform=0
    locked=False
    still=clock=0.
    overdue=False
    for i,r in enumerate(rows):
        a=rows[i-1] if i else None
        issues={}
        pair=bool(a and not r.get('reset') and not r.get('cutaway') and not a.get('cutaway'))
        uniform=uniform+1 if pair and a['scale']==r['scale'] else 1
        if uniform==LIMITS['run']:
            issues['scale']=f"{JP[SIZES.index(r['scale'])]}が{uniform}枚連続。"
        same=pair and a['place']==r['place']
        delta=abs((r['angle']-a['angle']+180)%360-180) if pair else None
        repeated=same and delta<=LIMITS['heading'] and abs(SIZES.index(a['scale'])-SIZES.index(r['scale']))<2
        if repeated and not locked:
            issues['axis']=f"同じ場所で向きの差は{delta:g}°。画角差も小さい。"
        locked=repeated
        if same and a['gaze'] and r['gaze'] and not r.get('cross') and r['person'] and a['person']:
            peers=r['person']!=a['person']
            mutual=a.get('looks_at')==r['person'] and r.get('looks_at')==a['person']
            if peers and mutual and a['gaze']==r['gaze']:
                issues['gaze']='向かい合う2人の視線が画面の同じ側を向く。'
            if not peers and a['gaze']!=r['gaze'] and r['action']==a['action']:
                issues['gaze']='同じ人の視線だけが反転。向き直る動作の記録がない。'
        if pair and not r.get('adapt'):
            diff=abs(r['_l']-a['_l'])
            if diff>=LIMITS['jump']-1.e-9:
                issues['light']=f"明るさが{a['_l']:.2f}から{r['_l']:.2f}へ変化。差は{diff:.2f}。"
        change=not pair or delta>LIMITS['heading'] or any(r.get(f,'')!=a.get(f,'') for f in
              ('place','person','scale','action','words','prop','motif','sound','gaze'))
        if change or r.get('deliberate'):still=0.;overdue=False
        last=0.
        span=r['seconds']
        offset=0.
        if not r.get('deliberate'):
            for t in [*r.get('events',[]),r['seconds']]:
                still+=t-last
                if still>LIMITS['pause']+1.e-9 and not overdue:
                    span=t-last
                    offset=last
                    issues['hold']=f'新しい手掛かりなしで{still:g}秒。'
                    overdue=True
                if t!=r['seconds']:still=0.;overdue=False
                last=t
        if issues:
            options=ideas(a,r,issues,span,offset)
            warnings.append(dict(id=r['id'],previous=a['id'] if a else None,at_s=round(clock,4),
                reasons=issues,correlation=links(a,r)[1] if a and a['_v'] and r['_v'] else None,
                proposals=options))
        clock+=r['seconds']
    return dict(shots=len(rows),seconds=round(clock,4),issues=warnings)

def save(path,data):
    path.write_text(json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('table',type=Path)
    p.add_argument('report',type=Path)
    p.add_argument('--images',type=Path)
    args=p.parse_args()
    if args.table.resolve()==args.report.resolve():p.error('choose a separate output')
    try:
        result=analyse(json.loads(args.table.read_text(encoding='utf-8')),args.images)
        save(args.report,result)
    except (OSError,ValueError) as exc:p.error(str(exc))
    print(result['shots'],len(result['issues']))
