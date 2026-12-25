"""Preserve predeclared actual-raster lower/global aspect controls, shoulder measured in exact projection."""
from pathlib import Path
import numpy as np,json,hashlib
from PIL import Image
from scipy.ndimage import label
p=Path(__file__).resolve().parent;old=p.parent.parent/'propmesh-lower-compare-private-20261225/large';r=p.parent.parent/'propmesh-earthenware-combined-research/local-review';D=lambda q:hashlib.sha256(q.read_bytes()).hexdigest();assert D(old/'contour-metrics.json')=='d0c6047b42431b5fe608bd14dd4a2e739e035bd12554a50ece0d1151a8270b37';om=json.loads((old/'contour-metrics.json').read_text());rend=json.loads((p/'evidence.json').read_text());assert len(rend['renders'])==4 and all(D(p/z['file'])==z['sha256'] for z in rend['renders']);assert rend['inputs']=={'lower':'58c339c8c5283220029fd8f1a329e20f4b60009d58a708816e803318c61e4114','shoulder':'1ce63031ec96d459b773bd6fb6964687f61707536069a204ca0fb2f3a3eb32ed'}
pix=lambda q:np.asarray(Image.open(q).convert('RGB'))
def calc(a,t):
 x=a.astype(np.int16);L,n=label((x[:,:,0]-x[:,:,2]>t)&(x[:,:,0]-x[:,:,1]>t*.5));c=np.bincount(L.ravel());c[0]=0;m=L==np.argmax(c);Y,X=np.where(m);H=Y.max()-Y.min()+1;W=X.max()-X.min()+1
 def row(q):
  v=np.where(m[round(Y.max()-q*(H-1))])[0];return (v[-1]-v[0]+1)/W
 return W/H,[row(q) for q in (.05,.10,.20)],[row(q)*W/H for q in (.74,.76,.78,.80,.82,.85)]
controls=[];cases=[];Aerr=[];Berr=[]
for s in ('+1','-1'):
 A=pix(p/f'lower-{s}.png');B=pix(p/f'shoulder-{s}.png');controls.append(bool(np.array_equal(A,pix(old/f'lower-{s}.png'))))
 for k,t in enumerate((24,30,36)):
  a,aw,as_=calc(A,t);b,bw,bs_=calc(B,t);g=[];rr=[om[name][k] for name in ('reference1','reference2')];wh=[ref['W/H'] for ref in rr];aspect=all(abs(b-x)<=abs(a-x) for x in wh)
  for i,q in enumerate(('0.05','0.1','0.2')):
   for ref in rr:
    v=ref['width_by_H'][q];er0=abs(aw[i]-v);er1=abs(bw[i]-v);ax=abs(om['axial-'+s][k]['width_by_H'][q]-v);g.append(bool(er1<ax));Aerr.append(er0);Berr.append(er1)
  cases.append(dict(sign=s,threshold=t,old_W_H=a,new_W_H=b,aspect_nonregression=aspect,all_lower_closer=all(g),shoulder_widthH_descriptive={'q':[.74,.76,.78,.80,.82,.85],'before':as_,'after':bs_}))
result={'controls':controls,'lower_error_mean':[float(np.mean(Aerr)),float(np.mean(Berr))],'cases':cases,'pass_all':all(controls) and np.mean(Berr)<=np.mean(Aerr) and all(c['aspect_nonregression'] and c['all_lower_closer'] for c in cases),'art':'unreviewed'};result['pass_all']=bool(result['pass_all']);(p/'raster-evaluation.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2),flush=True)
