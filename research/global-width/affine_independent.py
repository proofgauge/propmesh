import numpy as np,struct,json,hashlib,copy,time
from pathlib import Path
from fractions import Fraction as F
def load(p,sha):
 b=Path(p).read_bytes();assert hashlib.sha256(b).hexdigest()==sha
 mag,ver,sz=struct.unpack_from('<4sII',b);assert mag==b'glTF' and ver==2 and sz==len(b)
 n,k=struct.unpack_from('<II',b,12);assert k==0x4e4f534a
 d=json.loads(b[20:20+n]);m,k=struct.unpack_from('<II',b,20+n);assert k==0x004e4942 and len(b)==28+n+m
 z=b[28+n:];pr=d['meshes'][0]['primitives'][0]
 def read(attr,k,dtype,typ,cp):
  i=pr['indices'] if attr=='indices' else pr['attributes'][attr];a=d['accessors'][i];v=d['bufferViews'][a['bufferView']]
  assert a['componentType']==cp and a['type']==typ and a.get('byteOffset',0)==0 and not a.get('sparse') and not v.get('byteStride')
  off=v.get('byteOffset',0);sz=v['byteLength'];assert len(z)>=off+sz and sz==a['count']*k*np.dtype(dtype).itemsize
  q=np.frombuffer(z,dtype=dtype,count=a['count']*k,offset=off).reshape(-1,k)
  return q,i,off,sz
 specs={'POSITION':(3,'<f4','VEC3',5126),'NORMAL':(3,'<f4','VEC3',5126),'TANGENT':(4,'<f4','VEC4',5126),'TEXCOORD_0':(2,'<f4','VEC2',5126),'COLOR_0':(3,'<f4','VEC3',5126),'indices':(1,'<u4','SCALAR',5125)}
 rr={k:read(k,*s) for k,s in specs.items()}
 for k,(q,idx,off,sz) in rr.items():
  assert np.isfinite(q).all()
  if 'min' in d['accessors'][idx]:
   assert d['accessors'][idx]['min']==q.min(0).tolist() and d['accessors'][idx]['max']==q.max(0).tolist()
 return d,z,rr
start=time.monotonic()
a,b,ar=load('propmesh-earthenware-lower-form-research/lower.glb','58c339c8c5283220029fd8f1a329e20f4b60009d58a708816e803318c61e4114')
c,d,cr=load('propmesh-earthenware-global-width-research/width.glb','d55926c82f5dfae4f9a42850ae5b2f8c4137a69f5f2beaee59b5acb7e77363bb')
aa,cc=copy.deepcopy(a),copy.deepcopy(c);ranges=[]
for k in ar:
 v,i,o,n=ar[k];w,j,p,m=cr[k];assert (i,o,n)==(j,p,m)
 if k in ('POSITION','NORMAL','TANGENT'):
  ranges.append((o,o+n))
  for x in ('min','max'):
   aa['accessors'][i].pop(x,None);cc['accessors'][i].pop(x,None)
 else:assert v.tobytes()==w.tobytes()
assert aa==cc and len(b)==len(d)
last=0
for lo,hi in sorted(ranges):assert last<=lo and b[last:lo]==d[last:lo];last=hi
assert b[last:]==d[last:]
print('all other JSON+binary bytes exact; image SHA', [hashlib.sha256(d[c['bufferViews'][i['bufferView']]['byteOffset']:c['bufferViews'][i['bufferView']]['byteOffset']+c['bufferViews'][i['bufferView']]['byteLength']]).hexdigest() for i in c['images']],flush=True)
P=ar['POSITION'][0];Q=cr['POSITION'][0];N0=ar['NORMAL'][0];N1=cr['NORMAL'][0];T0=ar['TANGENT'][0];T1=cr['TANGENT'][0];UV=cr['TEXCOORD_0'][0];f=cr['indices'][0].reshape(-1,3).astype(int)
scale=np.array([.965,1.,.965],float);assert np.array_equal((P.astype(float)*scale).astype(np.float32).view(np.uint32),Q.view(np.uint32));assert np.array_equal(P[:,1].view(np.uint32),Q[:,1].view(np.uint32))
p=P[:,[0,2]].ravel();q=Q[:,[0,2]].ravel();lo=np.nextafter(q,np.float32(-np.inf));hi=np.nextafter(q,np.float32(np.inf))
mx=F(0);r=F(193,200);ties=0
for w,y,l,h,word in zip(p,q,lo,hi,q.view(np.uint32)):
 exact=F(float(w))*r;stored=F(float(y));low=(F(float(l))+stored)/2;high=(F(float(h))+stored)/2
 assert low<=exact<=high
 if exact==low or exact==high:assert int(word)&1==0;ties+=1
 mx=max(mx,abs(exact-stored))
# Verify exact width ratios on rounded global extrema and original source rings.
def width(q):
 return [F(float(q[:,i].max()))-F(float(q[:,i].min())) for i in range(3)]
wp,wq=width(P),width(Q);width_res=[float(abs(wq[i]-r*wp[i])) for i in (0,2)]
assert wq[1]==wp[1] and max(width_res)<=2*float(mx)
pp=P[:39680].reshape(248,160,3).astype(float);qq=Q[:39680].reshape(248,160,3).astype(float)
rwp=np.ptp(pp,axis=1)[:,[0,2]];rwq=np.ptp(qq,axis=1)[:,[0,2]]
rat=rwq/rwp;wrerr=abs(rwq-.965*rwp).max()
assert wrerr<=2*float(mx)+1e-15
cp=np.linalg.norm(np.roll(pp,[1],axis=1)[..., [0,2]]-pp[..., [0,2]],axis=2).sum(1)
cq=np.linalg.norm(np.roll(qq,[1],axis=1)[..., [0,2]]-qq[..., [0,2]],axis=2).sum(1)
print('exact nearest-even horizontal coords',len(p),'ties',ties,'max exact rounding m',float(mx),'all y bits exact','global XZ ratios',[float(wq[i]/wp[i]) for i in (0,2)],'global width residual m',width_res,'ring ratio range',[float(rat.min()),float(rat.max())],'max ring width/circum residual m',float(wrerr),float(abs(cq-.965*cp).max()),flush=True)
# Independent welded normal accumulation entirely from stored chart faces.
V,wix=np.unique(Q.astype(float),axis=0,return_inverse=True);Fv=wix[f]
z=V[Fv];fn=np.cross(z[:,1]-z[:,0],z[:,2]-z[:,0]);acc=np.zeros_like(V)
for i in range(3):np.add.at(acc,Fv[:,i],fn)
acc/=np.linalg.norm(acc,axis=1,keepdims=True);ref=acc[wix];nn=N1.astype(float)
err=np.max(np.abs(nn-ref));assert err<3e-6
inv=N0.astype(float)/scale;inv/=np.linalg.norm(inv,axis=1,keepdims=True)
print('normal max component fresh independent f64',float(err),'inverse transpose',float(abs(inv-nn).max()),flush=True)
# Frozen-UV differential per triangle, using independent direct determinant formula.
p=Q[f].astype(float);uv=UV[f].astype(float);X=p[:,1]-p[:,0];Y=p[:,2]-p[:,0];u=uv[:,1]-uv[:,0];v=uv[:,2]-uv[:,0]
det=u[:,0]*v[:,1]-u[:,1]*v[:,0];assert np.all(det!=0)
du=(v[:,1,None]*X-u[:,1,None]*Y)/det[:,None];dv=(-v[:,0,None]*X+u[:,0,None]*Y)/det[:,None]
n=nn[f];t=T1[f,:3].astype(float)
dp=du[:,None,:]-n*np.sum(n*du[:,None,:],axis=2,keepdims=True);dp/=np.linalg.norm(dp,axis=2,keepdims=True)
cos=np.sum(dp*t,axis=2);hand=np.sum(np.cross(n,t)*T1[f,3,None]*dv[:,None,:],axis=2)
un=float(np.max(abs(np.linalg.norm(nn,axis=1)-1)));ut=float(np.max(abs(np.linalg.norm(T1[:,:3].astype(float),axis=1)-1)));ortho=float(np.max(abs(np.sum(nn*T1[:,:3],axis=1))))
assert cos.min()>=.995 and np.all(hand>0) and np.all(np.isin(T1[:,3],[-1,1])) and max(un,ut,ortho)<=3e-7
# Side material tangent central difference recomputed directly from 248 ring samples.
side=qq.reshape(248,160,3);norm=nn[:39680].reshape(side.shape)
st=np.roll(side,-1,axis=1)-np.roll(side,1,axis=1);st-=norm*np.sum(st*norm,axis=2,keepdims=True);st/=np.linalg.norm(st,axis=2,keepdims=True)
refT=T1[:39680,:3].reshape(st.shape);ste=float(abs(st-refT).max());assert ste<3e-7
# Cap chart tangent uses original UV, triangle-area-weighted dP/du, then projected.
cf=f[79040:];cu=du[79040:];cv=dv[79040:];areas=np.linalg.norm(np.cross(X[79040:],Y[79040:]),axis=1)
acu=np.zeros((len(Q),3));acv=np.zeros_like(acu)
for i in range(3):np.add.at(acu,cf[:,i],cu*areas[:,None]);np.add.at(acv,cf[:,i],cv*areas[:,None])
ids=np.unique(cf);n=nn[ids];cap=acu[ids]-n*np.sum(n*acu[ids],axis=1,keepdims=True);cap/=np.linalg.norm(cap,axis=1,keepdims=True);ce=float(abs(cap-T1[ids,:3]).max());assert ce<3e-7
chw=np.where(np.sum(np.cross(n,cap)*acv[ids],1)<0,-1,1);assert np.array_equal(chw,T1[ids,3])
print('UV det min',float(abs(det).min()),'min tangent cos',float(cos.min()),'p01',float(np.quantile(cos,.01)),'bad hand',int((hand<=0).sum()),'norm/T norm/N dot',[un,ut,ortho],'side and cap fresh component maxima',[ste,ce],flush=True)
def geom(q):
 q=q.astype(np.longdouble);z=q[f];nn=np.cross(z[:,1]-z[:,0],z[:,2]-z[:,0]);volume=np.sum(np.sum(z[:,0]*nn,axis=1))/6;bb=q[:160]
 support=np.sum(bb[:,0]*np.roll(bb[:,2],-1)-bb[:,2]*np.roll(bb[:,0],-1))/2
 return nn,volume,support
n0,v0,s0=geom(P);n1,v1,s1=geom(Q);facecos=np.sum(n0*n1,axis=1)/(np.linalg.norm(n0,axis=1)*np.linalg.norm(n1,axis=1));assert min(v0,v1,s0,s1)>0 and facecos.min()>0
print('volume/support ratio',[float(v1/v0),float(s1/s0)],'min face normal cos',float(facecos.min()),'support ground exact',bool(Q[:,1].min()==0 and np.all(Q[:160,1]==0)),'wall s',time.monotonic()-start,flush=True)
