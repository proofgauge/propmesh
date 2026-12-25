from pathlib import Path
import json,hashlib,struct,numpy as np,math
from PIL import Image
from scipy.ndimage import label
p=Path('propmesh-neck-axis-private-20261225');ref=p.parent/'propmesh-earthenware-combined-research/local-review';ev=json.loads((p/'evaluation.json').read_text());ren=json.loads((p/'evidence.json').read_text())
sha=lambda x:hashlib.sha256(x).hexdigest()
def glb(path,hash0):
 raw=path.read_bytes();assert sha(raw)==hash0;n=struct.unpack_from('<I',raw,12)[0];d=json.loads(raw[20:20+n]);blob=raw[28+n:];pr=d['meshes'][0]['primitives'][0]
 def get(k):
  a=d['accessors'][pr['indices'] if k=='indices' else pr['attributes'][k]];v=d['bufferViews'][a['bufferView']];off=v.get('byteOffset',0)+a.get('byteOffset',0);dim={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[a['type']];dt={5126:'<f4',5125:'<u4'}[a['componentType']];return np.frombuffer(blob,dtype=dt,count=a['count']*dim,offset=off).reshape(-1,dim)
 return {k:get(k) for k in ('POSITION','NORMAL','TANGENT','indices','TEXCOORD_0','COLOR_0')}
a=glb(p.parent/'propmesh-earthenware-lower-form-research/lower.glb',ren['inputs']['lower']);b=glb(p/'neck.glb',ren['inputs']['neck'])
v=a['POSITION'];q=b['POSITION'];f=a['indices'].reshape(-1,3);assert all(a[k].tobytes()==b[k].tobytes() for k in ('indices','TEXCOORD_0','COLOR_0'))
assert v[:,1:].tobytes()==q[:,1:].tobytes()
lo=v[:,1].astype(float)<=.18;assert v[lo].tobytes()==q[lo].tobytes()
affected=np.any(v[f]!=q[f],axis=(1,2));print('actual chart unchanged cutoff count',int(lo.sum()),'strict below cutoff triangles',int(np.count_nonzero(lo[f].all(1))),'all unchanged faces',int((~affected).sum()),'changed min Y m',float(v[f[affected],1].min()),'cut-crossing changed faces',int(np.count_nonzero(affected & np.any(lo[f],axis=1))),'Y/Z bits+UV+color+indices exact',flush=True)
for r in ren['renders']:assert sha((p/r['file']).read_bytes())==r['sha256']
assert sha((ref/'met-reference-1.jpg').read_bytes())=='aa94c6298b14b15eb6c905bd8105ad2c03c89a55d4dc786bcf6c6be343873c97' and sha((ref/'met-reference-2.jpg').read_bytes())=='498199db52faf48eb26574c5e85d91c23906246764a344fcb38d212e451b699f'
def mask(path,t):
 A=np.array(Image.open(path).convert('RGB')).astype(np.int16);z=(A[...,0]-A[...,2]>t)&(A[...,0]-A[...,1]>t*.5);l,n=label(z);c=np.bincount(l.ravel());c[0]=0;z=l==c.argmax();Y,X=np.where(z);H=Y.max()-Y.min()+1;W=X.max()-X.min()+1
 def row(q):
  y=round(Y.max()-q*(H-1));x=np.flatnonzero(z[y]);return (int(y),int(x[0]),int(x[-1]),int(x[-1]-x[0]+1))
 R=[.85,.88,.90,.94,.95,.96,.97];S=[.30,.35,.40,.45,.50,.55,.60];rr=[row(q) for q in R];cen=np.mean([.5*(r[1]+r[2]) for r in map(row,S)])
 return dict(H=int(H),W=int(W),rr=rr,cen=cen,mask=z,rows=[row(q) for q in [.05,.10,.20]])
def project(V,sign):
 # Fixed nominal orthographic render: glTF -> Blender (x,-z,y), view looking ±Y with .15/3.2 pitch.
 mi,ma=np.array(ren['bounds_frozen_from_base']);c=(mi+ma)/2;W=V.astype(float)[:,[0,2,1]]*np.array([1,-1,1]);W-=c
 right=np.array([sign,0.,0.]);up=np.array([0.,sign*.15,3.2])/math.hypot(.15,3.2);scale=320/ren['ortho_scale']
 return np.c_[160+(W@right)*scale,160-(W@up)*scale]
def span(P,Y):
 # exact-in-form projected triangle edges, numeric screen diagnostic; no raster/shading/gate change.
 t=P[f];l=[]
 for k,j in ((0,1),(1,2),(2,0)):
  x=t[:,k];y=t[:,j];dy=y[:,1]-x[:,1];m=(np.minimum(x[:,1],y[:,1])<=Y)&(np.maximum(x[:,1],y[:,1])>=Y)&(dy!=0)
  l.extend((x[m,0]+(Y-x[m,1])*(y[m,0]-x[m,0])/dy[m]).tolist())
  same=(dy==0)&(x[:,1]==Y);l.extend(x[same,0].tolist());l.extend(y[same,0].tolist())
 return max(l)-min(l)
R=[.85,.88,.90,.94,.95,.96,.97]
for sign in (1,-1):
 pp,pq=project(v,sign),project(q,sign);assert np.array_equal(pp[:,1],pq[:,1])
 Htrue=np.ptp(pp[:,1]);zmax=pp[:,1].max()
 ideal=[span(pq,zmax-r*Htrue)-span(pp,zmax-r*Htrue) for r in R]
 print('sign',sign,'analytic normalized true projected widths delta px',np.round(ideal,6).tolist(),'true projected height',Htrue,flush=True)
 for t in (24,30,36):
  a0=mask(p/f'lower-{sign:+d}.png',t);b0=mask(p/f'neck-{sign:+d}.png',t);m=mask(ref/f'met-reference-{1 if sign==1 else 2}.jpg',t)
  ha,hb,hr=[z['H'] for z in (a0,b0,m)];wa=np.array([r[3] for r in a0['rr']]);wb=np.array([r[3] for r in b0['rr']]);wr=np.array([r[3] for r in m['rr']])
  da=(abs(wb/hb-wr/hr)-abs(wa/ha-wr/hr))*ha;mean=float(da.mean());e=next(x for x in ev['cases'] if x['sign']==f'{sign:+d}' and x['threshold']==t);assert abs(mean-(e['width_mean_after']-e['width_mean_before'])*ha)<1e-10
  ya=[r[0] for r in a0['rr']];yb=[r[0] for r in b0['rr']]
  true_change_same=[span(pq,y+.5)-span(pp,y+.5) for y in ya]
  true_change_sample=[span(pq,yb[k]+.5)-span(pp,ya[k]+.5) for k in range(len(ya))]
  print(sign,t,'H',ha,hb,hr,'old widths',wa.tolist(),'new widths',wb.tolist(),'row y diff',(np.array(yb)-ya).tolist(),'new-old width error px',np.round(da,6).tolist(),'mean',round(mean,6),'one-pixel/7',1/7,'analytic true same-row width diff',np.round(true_change_same,6).tolist(),'analytic row-sampling delta',np.round(true_change_sample,6).tolist(),'mask xor',int(np.count_nonzero(a0['mask']!=b0['mask'])),flush=True)
