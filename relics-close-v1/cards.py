from build import *
from studio import reset,place,view,decode
from poses import define
import csv
def card(name,raw):
    i=names.index(name)
    k,title,mm,world,words,reading,number=spec[i]
    origin=('Met Open Access CC0 '+number if k!='mite' else 'Widowsmite.png CC0 / diameter measured by ANS '+number)
    p=np.vstack([v for v,f in raw])
    shots=[]
    for j in range(2 if k in ('mite','solidus','denarius') else 3):
        eye,target,fov,S=view(k,j,p)
        shots.append(dict(eye=eye.tolist(),look=target.tolist(),lens=float(18/np.tan(fov*np.pi/360)),
                          hour='day',says=title+['の全体','を斜めから','の細部'][j]))
    a=np.deg2rad(-37)
    solar=V([sin(a),-.74*cos(a),.67260687*cos(a)])
    light={'sun':unit(solar).tolist()}
    if name=='tapers':
        from burn import flames
        for k0,v0,_ in decode(ROOT/'models/tapers.glb'):
            if k0==14:light['lamps']=(flames(v0[:,:3])[1]+[0,-.017,.014]).tolist()
    return dict(name=k,ja=title,kind='prop',words=words.split(),module='build.py',call=f"make('{k}', seed=17)",
                world=world,hours=['day'],size_m=np.ptp(p,axis=0).tolist(),views=shots,
                light=light,never=['出土原品の同定、鑑定または全文転写'],**{'from':origin+' / code geometry, details in 資料.md'})
def load(k):
    reset()
    return [(v[:,:3].copy(),f) for _,v,f in decode(ROOT/'models'/(k+'.glb'))]
def write_json(name,obj):
    (ROOT/name).write_text(json.dumps(obj,indent=2,ensure_ascii=False,allow_nan=False)+'\n')
if __name__=='__main__':
    poses={}
    for k in names:
        parts=load(k)
        poses[k]=define(k,parts)
        write_json(k+'.part.json',card(k,parts))
        print(k,np.round(np.array(poses[k]['grasp']['contacts_m'])*1000,2),flush=True)
    write_json('poses.json',poses)
