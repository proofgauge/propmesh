from pathlib import Path
import hashlib,json,numpy as np
from PIL import Image
from scipy.ndimage import label
p=Path(__file__).resolve().parent;ref=p.parent/'propmesh-earthenware-combined-research/local-review';old=p.parent/'propmesh-lower-compare-private-20261225';D=lambda q:hashlib.sha256(q.read_bytes()).hexdigest()
assert D(ref/'met-reference-1.jpg')=='aa94c6298b14b15eb6c905bd8105ad2c03c89a55d4dc786bcf6c6be343873c97' and D(ref/'met-reference-2.jpg')=='498199db52faf48eb26574c5e85d91c23906246764a344fcb38d212e451b699f'
assert D(old/'contour-metrics.json')=='3b9ce664e5ebb82b04cef42f804416000999aa72291983a782b44fd5fa1d8ecc';om=json.loads((old/'contour-metrics.json').read_text())
r=json.loads((p/'evidence.json').read_text());assert len(r['renders'])==4 and all(D(p/a['file'])==a['sha256'] for a in r['renders'])
Rneck=(.85,.88,.90);Rrim=(.94,.95,.96,.97);R=Rneck+Rrim;S=(.30,.35,.40,.45,.50,.55,.60);low=(.05,.10,.20)
def pix(q):return np.array(Image.open(q).convert('RGB'))
def measure(im,t):
 I=im.astype(np.int16);m=(I[:,:,0]-I[:,:,2]>t)&(I[:,:,0]-I[:,:,1]>t*.5);L,n=label(m);c=np.bincount(L.ravel());c[0]=0;m=L==np.argmax(c);Y,X=np.where(m);H=int(Y.max()-Y.min()+1);W=int(X.max()-X.min()+1)
 def row(q):
  x=np.where(m[round(Y.max()-q*(H-1))])[0];assert len(x);return .5*(x[0]+x[-1]),int(x[-1]-x[0]+1)
 cen=np.mean([row(q)[0] for q in S]);z=np.array([(row(q)[0]-cen)/H for q in R]);w=np.array([row(q)[1]/H for q in R]);return dict(H=H,W=W,aspect=W/H,center=z.tolist(),widthH=w.tolist(),lower=[row(q)[1]/W for q in low],bbox=[int(X.min()),int(Y.min()),int(X.max()),int(Y.max())])
results=[];allold=[];allnew=[];controls=[]
for sign,j in [('+1',1),('-1',2)]:
 A=p/f'lower-{sign}.png';B=p/f'neck-{sign}.png';AA=pix(A);BB=pix(B);C=pix(old/f'lower-{sign}.png');controls.append(bool(np.array_equal(AA,C)))
 refs=[pix(ref/f'met-reference-{i}.jpg') for i in (1,2)]
 for ti,t in enumerate((24,30,36)):
  a,b=measure(AA,t),measure(BB,t);rr=[measure(z,t) for z in refs];z=rr[j-1];ca,cb,cz=map(np.array,(a['center'],b['center'],z['center']));wa,wb,wz=map(np.array,(a['widthH'],b['widthH'],z['widthH']));e0=abs(ca-cz);e1=abs(cb-cz)
  group0=[abs(ca[:3].mean()-cz[:3].mean()),abs(ca[3:].mean()-cz[3:].mean())];group1=[abs(cb[:3].mean()-cz[:3].mean()),abs(cb[3:].mean()-cz[3:].mean())]
  prior=om['axial-'+sign][ti]['width_by_H'];lows=[]
  for k,q in enumerate(low):
   for tar in rr:
    o=abs(a['lower'][k]-tar['lower'][k]);n=abs(b['lower'][k]-tar['lower'][k]);x=abs(prior[str(q)]-tar['lower'][k]);allold.append(o);allnew.append(n);lows.append(dict(row=q,old_err=o,new_err=n,axial_err=x,pass_closer=bool(n<x)))
  G=dict(neck_mean=bool(group1[0]<group0[0]),rim_mean=bool(group1[1]<group0[1]),center_worst=bool(e1.max()<=e0.max()),width_mean=bool(np.mean(abs(wb-wz))<=np.mean(abs(wa-wz))),width_worst=bool(abs(wb-wz).max()<=abs(wa-wz).max()),aspect=all(abs(b['aspect']-v['aspect'])<=abs(a['aspect']-v['aspect']) for v in rr),lower_all36=all(v['pass_closer'] for v in lows))
  results.append(dict(sign=sign,threshold=t,old=a,new=b,reference=z,center_group_before=group0,center_group_after=group1,center_worst_before=float(e0.max()),center_worst_after=float(e1.max()),width_mean_before=float(np.mean(abs(wa-wz))),width_mean_after=float(np.mean(abs(wb-wz))),width_worst_before=float(abs(wa-wz).max()),width_worst_after=float(abs(wb-wz).max()),lower=lows,gates=G))
global_gate=bool(np.mean(allnew)<=np.mean(allold));R=dict(controls_pixel_exact=controls,lower_all36_mean_before=float(np.mean(allold)),lower_all36_mean_after=float(np.mean(allnew)),lower_global_gate=global_gate,cases=results,all_numeric_pass=all(controls) and global_gate and all(all(x['gates'].values()) for x in results),art='unreviewed');(p/'evaluation.json').write_text(json.dumps(R,indent=2,allow_nan=False));print('numeric',R['all_numeric_pass'],'lower means',R['lower_all36_mean_before'],R['lower_all36_mean_after'],flush=True);print(json.dumps([{'sign':x['sign'],'threshold':x['threshold'],'center_before':x['center_group_before'],'center_after':x['center_group_after'],'gates':x['gates']} for x in results],indent=2),flush=True)
