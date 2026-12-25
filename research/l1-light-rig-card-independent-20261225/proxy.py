"""Independent fixed quadrature of L1-C2 mathematical illumination surrogate, no ray tracing or render."""
import numpy as np, math, json, time
from pathlib import Path
st=time.monotonic();P=Path("propmesh-evaluation-light-rig-card-proxy-private-20261225/stage-preflight.json")
old=json.loads(P.read_text())["irradiance_proxy"]
def unit(a):
 a=np.asarray(a,float);return a/np.linalg.norm(a)
def grid(n):
 i=np.arange(n);return np.column_stack([np.tile((i+.5)/n,n),np.repeat((i+.5)/n,n)])
def source(c,power,size,disk):
 c=np.asarray(c,float);normal=-unit(c);side=unit(np.cross(normal,[0,0,1]));v=np.cross(side,normal)
 samp=grid(64)
 if disk:
  r=np.sqrt(samp[:,0])*size/2;ang=2*np.pi*samp[:,1];uv=np.column_stack((r*np.cos(ang),r*np.sin(ang)))
 else:uv=(samp-.5)*size
 return c+uv[:,0,None]*side+uv[:,1,None]*v,normal,power
def ir(e,points,normal):
 Q,N,p=e;pts=np.atleast_2d(points);normal=np.asarray(normal)
 # Dot of unnormalized displacement / length² for each cosine; total inverse r^4.
 out=[]
 for i in range(0,len(pts),16):
  d=Q[None,:,:]-pts[i:i+16,None,:];r2=np.sum(d*d,axis=-1)
  c0=np.maximum(-np.einsum('bqi,i->bq',d,N),0);c1=np.maximum(np.einsum('bqi,i->bq',d,normal),0)
  out.extend(p*np.mean(c0*c1/(r2*r2),axis=1))
 return np.array(out)
results={}
for sign in [1,-1]:
 m=np.array([sign,sign,1.])
 A=[source(np.array([-1.2,-1.6,2.1])*m,105,.95,True),source(np.array([1.45,-.5,1.1])*m,30,1.2,True)];B=source(np.array([-1.4,-1.8,1.75])*m,135,2.4,False)
 cp=grid(32);card=np.c_[np.full(len(cp),.9),-.35+(cp[:,0]-.5)*2.,(cp[:,1]-.5)*.90]*m
 inward=np.array([-sign,0.,0.]);e=ir(B,card,inward)
 rs={}
 for k,p,n in [('front_center',[0,0,0],[0,-1,0]),('up_center',[0,0,0],[0,0,1]),('lower_front',[0,-.3,-.25],unit([0,-1,-.45])),('opposite_side',[0,0,0],[1,0,0])]:
  p=np.array(p)*m;n=np.array(n)*m
  a=sum(ir(x,p,n)[0] for x in A);b=ir(B,p,n)[0]
  v=card-p;r2=(v*v).sum(1)
  c=(.85/math.pi)*1.8*np.mean(e*np.maximum(v@(-inward),0)*np.maximum(v@n,0)/(r2*r2))
  d={'A':float(a),'B_key':float(b),'B_card':float(c),'ratio':float((b+c)/a)}
  assert max(abs(d[k1]-old[str(sign)][k][k1]) for k1 in d)<1e-12
  rs[k]=d
 v=card;wrong_normal=np.array([0,-sign,0]);c0=np.maximum(v@(-wrong_normal),0)*np.maximum(v@wrong_normal,0);assert not np.any(c0)
 results[str(sign)]=rs
print(json.dumps(dict(results=results,wall_s=time.monotonic()-st,scope='Unoccluded fixed quadrature proxy only; not true Cycles energy, spectral transport, or real object surface.'),indent=2,sort_keys=True))
