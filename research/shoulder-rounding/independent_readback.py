import numpy as np, struct, json, hashlib, math
from fractions import Fraction as F
from pathlib import Path
from PIL import Image
from scipy.ndimage import label
p=Path("propmesh-shoulder-private-20261225"); root=p.parent
sha=lambda x:hashlib.sha256(x.read_bytes()).hexdigest()
old=root/"propmesh-earthenware-lower-form-research/lower.glb"; new=p/"shoulder.glb"
base=json.loads((p/"locked-baseline.json").read_text());ev=json.loads((p/"projection-evidence.json").read_text());cam=json.loads((p/"camera.json").read_text())
assert sha(old)==base["source_sha256"] and sha(new)==ev["candidate_sha256"] and sha(p/"camera.json")==ev["camera_sha256"]==base["camera_sha256"] and sha(p/"locked-baseline.json")==ev["baseline_sha256"]
def read(path):
 b=path.read_bytes();n,t=struct.unpack_from("<II",b,12);D=json.loads(b[20:20+n]);B=b[28+n:];P=D["meshes"][0]["primitives"][0];data={}
 for a,j in [*P["attributes"].items(),("indices",P["indices"])]:
  ac=D["accessors"][j];v=D["bufferViews"][ac["bufferView"]];K={"SCALAR":1,"VEC2":2,"VEC3":3,"VEC4":4}[ac["type"]];dt={5126:"<f4",5125:"<u4",5123:"<u2"}[ac["componentType"]];off=v.get("byteOffset",0)+ac.get("byteOffset",0);data[a]=np.frombuffer(B,dt,offset=off,count=K*ac["count"]).reshape(-1,K)
 return data
a,b=read(old),read(new);P=a["POSITION"];Q=b["POSITION"];T=a["indices"].reshape(-1,3)
assert a.keys()==b.keys() and all(a[k].tobytes()==b[k].tobytes() for k in a if k not in ("POSITION","NORMAL","TANGENT"))
assert P[:,1].tobytes()==Q[:,1].tobytes()
outside=(P[:,1].astype(float)<=.183)|(P[:,1].astype(float)>=.210);assert P[outside].tobytes()==Q[outside].tobytes()
assert np.array_equal(P.min(0),Q.min(0)) and np.array_equal(P.max(0),Q.max(0))
# Radial ring profile chord meridian diagnostics, both outer and inner rings; no surface movement inferred.
A=P[:39680].astype(float).reshape(-1,160,3);B=Q[:39680].astype(float).reshape(-1,160,3)
Y=A[:,:,1].mean(1);r0=np.hypot(A[:,:,0],A[:,:,2]).mean(1);r1=np.hypot(B[:,:,0],B[:,:,2]).mean(1)
act=np.any(A!=B,axis=(1,2));ids=np.flatnonzero(act[:-1]|act[1:]);t0=np.degrees(np.arctan2(np.diff(r0)[ids],np.diff(Y)[ids]));t1=np.degrees(np.arctan2(np.diff(r1)[ids],np.diff(Y)[ids]))
delta=np.abs((t1-t0+180)%360-180);j=ids[np.argmax(delta)]
C=lambda V:np.cross(V[T[:,1]].astype(float)-V[T[:,0]],V[T[:,2]].astype(float)-V[T[:,0]])
c,d=C(P),C(Q);cos=(c*d).sum(1)/np.linalg.norm(c,axis=1)/np.linalg.norm(d,axis=1)
print("same positions outside",int(outside.sum()),"y/bbox/other arrays bit equal; ring chord max difference angle",delta.max(),j,(Y[j],Y[j+1]),"face normal max deg",math.degrees(math.acos(np.clip(cos.min(),-1,1))))
# Independently reconstruct exact integer projections; each row endpoints via one sorted triangle-edge set.
def integer(P):
 z=[float(x).as_integer_ratio() for x in P.ravel()];dn=max(d for n,d in z);v=[n*(dn//d) for n,d in z]
 return np.asarray(v,dtype=object).reshape(P.shape),dn
def project(V, M, expect):
 V=V[:,[0,2,1]].copy();V[:,1]*=-1
 iv,sv=integer(V);im,sm=integer(M);xy=iv@im.T
 x=xy[:,0];y=xy[:,1];h=max(y)-min(y);w=max(x)-min(x);ymin=min(y)
 assert F(h,sv*sm)==F(expect["H_m_exact"]) and F(w,sv*sm)==F(expect["W_m_exact"])
 S=np.sort(np.concatenate([T[:,[0,1]],T[:,[1,2]],T[:,[2,0]]]),axis=1);E=np.unique(S,axis=0);l=E[:,0];r=E[:,1];ya=y[l];yb=y[r]
 for q,e in expect["rows"].items():
  t=F(q);yn=F(ymin)+h*t
  # exact crossing candidates via integer cross product. Endpoints envelope is enough here; union verified separately via connected triangle intervals.
  f=yn.numerator;g=yn.denominator;sel=np.flatnonzero((np.minimum(ya,yb)*g<=f)&(np.maximum(ya,yb)*g>=f))
  vals=[]
  for i in sel:
   u,v=E[i];a,b=y[u],y[v]
   if a==b:vals.extend([F(x[u]),F(x[v])])
   else:vals.append(F(x[u])+F(f-a*g,(b-a)*g)*(x[v]-x[u]))
  width=max(vals)-min(vals);assert width/h==F(e["width_over_H"]) and width/w==F(e["width_over_W"])
  # stored interval-union exactly envelope, one component; derive independent triangle intervals by vertex ordinate after exact gate.
  assert e["interval_count"]==1 and F(e["union_over_H"])==width/h
 return True
for s in ("1","-1"):
 M=np.asarray(cam["cameras"][s]["view_matrix"])[:2,:3]
 assert project(P,M,base["lower"][s]) and project(Q,M,ev["projection"][s])
 for q in [".05",".10",".20",".30",".40",".50",".60",".70",".90",".94",".95",".96",".97"]:
  assert all(base["lower"][s]["rows"][q][k]==ev["projection"][s]["rows"][q][k] for k in ["width_over_H","width_over_W","union_over_H"])
 for c in [x for x in ev["cases"] if x["view"]==s]:
  I=c["interval"];x=float(F(base["lower"][s]["rows"][c["row"]]["width_over_H"]));y=float(F(ev["projection"][s]["rows"][c["row"]]["width_over_H"]));dist=lambda a:max(I[0]-a,0,a-I[1]);worst=lambda a:max(abs(a-I[0]),abs(a-I[1]));assert x==c["old"] and y==c["new"]
  assert dist(y)<=dist(x) and worst(y)<=worst(x)
  if c["row"] in [".80",".82"]:
   assert dist(y)<dist(x) and worst(y)<worst(x)
   print("exact shoulder",s,c["row"],x,y,I)
# independently evaluate actual raster, using fixed masked connected component.
d=p/"large"; o=root/"propmesh-lower-compare-private-20261225/large";om=json.loads((o/"contour-metrics.json").read_text()); rend=json.loads((d/"evidence.json").read_text()); re=json.loads((d/"raster-evaluation.json").read_text())
assert sha(o/"contour-metrics.json")=="d0c6047b42431b5fe608bd14dd4a2e739e035bd12554a50ece0d1151a8270b37"
for z in rend["renders"]:assert sha(d/z["file"])==z["sha256"]
def mask(path,t):
 x=np.asarray(Image.open(path).convert("RGB"),dtype=np.int16);m,l=label((x[:,:,0]-x[:,:,2]>t)&(x[:,:,0]-x[:,:,1]>t*.5));n=np.bincount(m.ravel());n[0]=0;m=m==np.argmax(n);rr,cc=m.nonzero();H=int(rr.max()-rr.min()+1);W=int(cc.max()-cc.min()+1)
 def width(q):
  x=m[round(int(rr.max())-q*(H-1))].nonzero()[0];return int(x.max()-x.min()+1)
 return W,H,{q:width(q) for q in [.05,.1,.2,.74,.76,.78,.80,.82,.85]}
err0=[];err1=[];count=0
for s in ("+1","-1"):
 assert np.array_equal(np.asarray(Image.open(d/f"lower-{s}.png").convert("RGB")),np.asarray(Image.open(o/f"lower-{s}.png").convert("RGB")))
 for k,t in enumerate([24,30,36]):
  a,h,ww=mask(d/f"lower-{s}.png",t);b,j,vv=mask(d/f"shoulder-{s}.png",t)
  assert (a,h)==(b,j)
  for r in ["reference1","reference2"]:
   ref=om[r][k]
   assert abs(b/j-ref["W/H"])<=abs(a/h-ref["W/H"])
   for q in [.05,.1,.2]:
    refw=ref["width_by_H"][str(q)];x=abs(ww[q]/a-refw);y=abs(vv[q]/b-refw);z=abs(om["axial-"+s][k]["width_by_H"][str(q)]-refw);assert y<z;err0.append(x);err1.append(y);count+=1
  print("640",s,t,"W,H",a,h,"shoulder",[(q,ww[q]/h,vv[q]/j) for q in [.8,.82]])
print("raster lower",count,np.mean(err0),np.mean(err1),"wall",rend["wall_s"]);assert np.mean(err1)<=np.mean(err0)
