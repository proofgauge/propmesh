"""Independent saved-only BNR1 final timing pair proof, no renderer/original evaluator."""
from pathlib import Path
from decimal import Decimal
from datetime import datetime
import hashlib,json,time,math,re,zlib,struct,io
import numpy as np
from PIL import Image
from scipy.ndimage import label,distance_transform_edt,gaussian_filter
t0=time.monotonic();p=Path("propmesh-blender-normal-adapter-timing-pair-private-20261225");q=Path("propmesh-blender-normal-adapter-timing-pair-evaluation-readback-private-20261225");best=Path("propmesh-shoulder-private-20261225")
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
dig=lambda a:hashlib.sha256(a.tobytes()).hexdigest()
pins={p/"render-evidence.json":"33dff75ca791a91034c86eab7a382cebf744c29d343a41abada4b100957fd266",q/"raw-per-gate.json":"91d82e1e2714000143f8dda51b3647b5d17e7a532cb9c825a618ac448d04cfff",q/"summary.json":"b86d6b3b646fb9a713cfcdafb504ef0e539b28a0ca1f2b3446c0ecd0fd2db6e6",p/"SOURCE_SHA256.txt":"312de736f4ae166e472fc9944e6ba5784f27817560188ec8693391f9522da0f5",q/"SOURCE_SHA256.txt":"b80d817063132015babc483c7913f381290bb1eba3cc7dfe53ce32e3b5d12162"}
for a,h in pins.items():assert sha(a)==h
for root in (p,q):
 for line in (root/"SOURCE_SHA256.txt").read_text().splitlines():
  h,f=line.split();assert sha(root/f)==h
v=json.loads((q/"raw-per-gate.json").read_text());sumry=json.loads((q/"summary.json").read_text());rep=json.loads((p/"render-evidence.json").read_text());m=v["raw_numeric"]
for n,h in v["immutable_inputs"].items():assert sha(p/n)==h
for n,h in rep["inputs"].items():assert sha(Path(n))==h
assert rep["inputs"]==rep["after_locks"] and rep["all_pass"] and rep["wall_s"]<=120 and rep["source_sha"]==sha(p/"render.py")
assert v["original_evaluator_failure_retained"] and v["render_count"]==0 and sumry["original_evaluator_failure_retained"] and sumry["render_count"]==0 and sumry["raw_sha256"]==pins[q/"raw-per-gate.json"]
assert not (p/"evaluation.json").exists() and all(v["schema_checks"].values())
assert all(sumry[k]==m[k] for k in ("gates","all_numeric","lower_mean_A_B","views"))
a=(p/"evaluate.py").read_text().splitlines();b=(q/"evaluate.py").read_text().splitlines()
assert b[5:-1]==a[:-1] and b[-1].endswith(";report(rep,Aerr,Berr)")
# Independent raw PNG parser, strict telemetry key/record preservation.
allowed={b"Date",b"RenderTime",b"cycles.ViewLayer.total_time",b"cycles.ViewLayer.render_time",b"cycles.ViewLayer.synchronization_time"}
def png(path):
 source=path.read_bytes();assert source[:8]==b"\x89PNG\r\n\x1a\n";i=8;cs=[];tm={};keys=set()
 while i<len(source):
  n,t=struct.unpack_from(">I4s",source,i);assert i+n+12<=len(source);r=source[i+8:i+8+n]
  assert zlib.crc32(t+r)==struct.unpack_from(">I",source,i+8+n)[0];i+=n+12
  key=None
  if t==b"tEXt":
   assert r.count(b"\0")==1;key,val=r.split(b"\0");assert key not in keys;keys.add(key)
   if key in allowed:
    if key==b"Date":datetime.strptime(val.decode(),"%Y/%m/%d %H:%M:%S");tm[key]=val.decode()
    else:
     assert re.fullmatch(rb"[0-9]{2}:[0-5][0-9]\.[0-9]{2}",val)
     a,b=val.decode().split(":");T=60*Decimal(a)+Decimal(b);assert 0<=T<=120;tm[key]=T
    cs.append((t,key));continue
  assert t!=b"tIME" # actual files contain none
  cs.append((t,r))
  if t==b"IEND":assert i==len(source)
 assert set(tm)==allowed and cs[0][0]==b"IHDR" and cs[-1][0]==b"IEND"
 assert struct.unpack(">IIBBBBB",cs[0][1])==(320,320,8,6,0,0,0)
 rt,tot,rend,sync=[tm[z] for z in (b"RenderTime",b"cycles.ViewLayer.total_time",b"cycles.ViewLayer.render_time",b"cycles.ViewLayer.synchronization_time")]
 assert min(rt,tot,rend)>0 and sync>=0 and abs(rt-tot)<=Decimal(".03") and abs(tot-rend-sync)<=Decimal(".03")
 with Image.open(io.BytesIO(source)) as img:assert img.mode=="RGBA";arr=np.asarray(img).copy()
 assert arr.shape==(320,320,4)
 return cs,{k.decode():str(v) for k,v in tm.items()},arr
# GLB source locked. Decode original normal PNG and source indexed positions/UV/bitangent.
raw=(best/"shoulder.glb").read_bytes();assert sha(best/"shoulder.glb")=="1ce63031ec96d459b773bd6fb6964687f61707536069a204ca0fb2f3a3eb32ed"
n,tag=struct.unpack_from("<I4s",raw,12);assert tag==b"JSON";doc=json.loads(raw[20:20+n]);nb,tag=struct.unpack_from("<I4s",raw,20+n);assert tag==b"BIN\0" and 28+n+nb==len(raw)
blob=memoryview(raw)[28+n:];prim=doc["meshes"][0]["primitives"][0];a=prim["attributes"]
def ac(ix,size,dt):
 d=doc["accessors"][ix];v=doc["bufferViews"][d["bufferView"]];return np.frombuffer(blob,dtype=dt,offset=v.get("byteOffset",0)+d.get("byteOffset",0),count=d["count"]*size).reshape(-1,size)
P0=ac(a["POSITION"],3,"<f4")[:,[0,2,1]].copy();P0[:,1]*=-1
uv0=ac(a["TEXCOORD_0"],2,"<f4");T0=ac(a["TANGENT"],4,"<f4");ix=ac(prim["indices"],1,"<u4").ravel()
image=next(i for i in doc["images"] if i["name"]=="procedural_clay_normal_ours");view=doc["bufferViews"][image["bufferView"]];b=bytes(blob[view["byteOffset"]:view["byteOffset"]+view["byteLength"]])
assert hashlib.sha256(b).hexdigest()=="9d13cd653b31ce0a7e9611908265cf88f3231e8abebf296b64a057964ee8848e"
with Image.open(io.BytesIO(b)) as im:rgb=np.asarray(im.convert("RGB"),dtype=float)/127.5-1
camera=json.loads((best/"camera.json").read_text());oldmetrics=json.loads(Path("propmesh-lower-compare-private-20261225/contour-metrics.json").read_text())
assert rep["bounds_frozen_from_base"]==camera["base_bounds"]
assert [(r["sign"],r["variant"],r["file"]) for r in rep["renders"]]==[(1,"A","A-+1.png"),(1,"B","B-+1.png"),(-1,"A","A--1.png"),(-1,"B","B--1.png")]
Y=np.array([.2126,.7152,.0722]);ma=lambda x:float(np.max(np.abs(x)))
unit=lambda v:v/np.linalg.norm(v,axis=-1,keepdims=True)
def max_component(a,k):
 a=a.astype(np.int16);m=(a[...,0]-a[...,2]>k)&(a[...,0]-a[...,1]>k*.5)
 lab,num=label(m);counts=np.bincount(lab.ravel(),minlength=num+1);counts[0]=0;assert counts.max()>0
 return lab==np.argmax(counts)
def contour(img,t):
 a=max_component(img,t);rows,cols=np.nonzero(a);width=int(cols.max()-cols.min()+1);height=int(rows.max()-rows.min()+1)
 def one(frac):
  x=np.flatnonzero(a[round(rows.max()-frac*(height-1))]);assert len(x)>0
  return (x[-1]-x[0]+1)/width
 return width/height,[one(z) for z in (.05,.1,.2)]
def interior_mask(mask,frac,lo,hi,edge):
 y,x=np.where(mask);assert y.max()>y.min();qs=(y.max()-np.arange(mask.shape[0]))/(y.max()-y.min());a=np.zeros_like(mask)
 for j in range(y.min(),y.max()+1):
  c=np.flatnonzero(mask[j])
  if len(c):a[j]=mask[j]&(abs(np.arange(mask.shape[1])-(c[0]+c[-1])/2)<=(c[-1]-c[0]+1)*frac/2)
 qgate=(qs[:,None]>=lo)&(qs[:,None]<(hi if edge is None else hi+np.finfo(float).eps))
 if edge is not None:a&=distance_transform_edt(mask)>edge
 return a&qgate
def extend(a,mask):
 # Existing definition: extend only undefined proxy samples via exact nearest index map.
 idx=distance_transform_edt(~mask,return_distances=False,return_indices=True)
 return a[tuple(idx)]
def local(z):return gaussian_filter(z,.5)-gaussian_filter(z,4)
def lum(im):return im[:,:,:3].astype(float)@Y/255
def corr(a,b):
 a=a-a.mean();b=b-b.mean();return float((a@b)/math.sqrt((a@a)*(b@b)))
def stats(img):
 m=max_component(img,30);y,x=np.where(m);c=img[y.min():y.max()+1,x.min():x.max()+1,:3];h,w=c.shape[:2];nw=round(w*230/h)
 z=np.asarray(Image.fromarray(c,"RGB").resize((nw,230),Image.Resampling.LANCZOS));m=max_component(z,30);use=interior_mask(m,.6,.22,.78,12)
 log=np.log(np.maximum(z.astype(float)@Y/255,1e-5));z=extend(log,m);z-=gaussian_filter(z,12)
 filters=[gaussian_filter(z,i) for i in (.5,1,2,4,8,16)]
 f=filters[0]-filters[3];rr=lambda a:float(np.sqrt(np.mean(a*a)))
 return rr(f[use]),[rr((a-b)[use]) for a,b in zip(filters[:-1],filters[1:])],int(use.sum())
# Independent vectorized orthographic raster: enumerate candidate pixel centers then choose closest
# by stable pixel/depth/face sort, rather than original incremental per-triangle depth buffer.
def raster(P,L,cam):
 W=np.array(cam["view_matrix"]);v=P.astype(float)@W[:3,:3].T+W[:3,3]
 xy=np.column_stack([160+v[:,0]*320/cam["ortho_scale"],160-v[:,1]*320/cam["ortho_scale"]]);q=xy[L]
 lo=np.maximum(np.ceil(q.min(axis=1)-.5).astype(int),0);hi=np.minimum(np.floor(q.max(axis=1)-.5).astype(int),319)
 sz=np.maximum(hi-lo+1,0);count=sz[:,0]*sz[:,1];fi=np.repeat(np.arange(len(L)),count)
 idx=np.arange(len(fi))-np.repeat(np.cumsum(count)-count,count)
 px=lo[fi,0]+idx%sz[fi,0];py=lo[fi,1]+idx//sz[fi,0]
 d1=q[fi,1]-q[fi,0];d2=q[fi,2]-q[fi,0];r=np.column_stack([px+.5,py+.5])-q[fi,0]
 det=d1[:,0]*d2[:,1]-d1[:,1]*d2[:,0];ok=abs(det)>=1e-14
 fi,px,py,det,d1,d2,r=[z[ok] for z in (fi,px,py,det,d1,d2,r)]
 u=(r[:,0]*d2[:,1]-r[:,1]*d2[:,0])/det;t=(d1[:,0]*r[:,1]-d1[:,1]*r[:,0])/det;b=np.stack([1-u-t,u,t],axis=1)
 ok=b.min(axis=1)>=-1e-10;fi,px,py,b=[z[ok] for z in (fi,px,py,b)]
 dep=np.einsum("ij,ij->i",b,v[L[fi],2]);pi=py*320+px
 order=np.lexsort((fi,-dep,pi));ii=order[np.r_[True,np.diff(pi[order])!=0]]
 faces=np.full(320*320,-1,int);weights=np.zeros((320*320,3));faces[pi[ii]]=fi[ii];weights[pi[ii]]=b[ii]
 return faces.reshape(320,320),weights.reshape(320,320,3)
def mip(level):
 k=1<<level
 return rgb.reshape(1024//k,k,1024//k,k,3).mean(axis=(1,3))
def bilinear(im,uv):
 h,w=im.shape[:2];x=uv[:,0]*w-.5;y=uv[:,1]*h-.5;ix=np.floor(x).astype(int);iy=np.floor(y).astype(int);a=x-ix;b=y-iy
 return unit(sum((wa*wb)[:,None]*im[(iy+j)%h,(ix+i)%w] for i,wa in ((0,1-a),(1,a)) for j,wb in ((0,1-b),(1,b))))
cacheinfo={};results={};allA=[];allB=[];cases=[]
for sign in (1,-1):
 txt=f"{sign:+d}";rA,rB=[z for z in rep["renders"] if z["sign"]==sign]
 assert rA["scene"]==rB["scene"] and rA["scene"]["camera"]==camera["cameras"][str(sign)]
 dpath=p/f"loop-source-{txt}.npz";assert sha(dpath)==rep["loop_source_sha"][str(sign)]
 with np.load(dpath,allow_pickle=False) as z:d={k:z[k] for k in z.files}
 L=d["L"].reshape(-1,3);P=d["P"];uv=d["UV"];assert np.array_equal(P[L.ravel()],P0[ix]) and np.array_equal(d["W"],-T0[ix,3])
 U0=uv0[ix].copy();U0[:,1]=1-U0[:,1];assert np.array_equal(uv,U0)
 ds={k:dig(a) for k,a in d.items()}
 for r in (rA,rB):
  assert sha(p/r["file"])==r["sha"] and ds==r["geometry_and_graph"]["geometry_array_sha"] and r["scene_after_equal"]
  for where in ("before","after"):
   z=r["cache_"+where];assert z==json.loads((p/f"cache-{r['variant']}-{txt}-{where}.json").read_text())
   assert z["all_pass"] and z["array_sha"]==ds and all(z["array_equal"].values()) and z["world_exact"] and z["images_exact"] and z["graph_exact"]
  assert r["cache_before"]==r["cache_after"]
 assert rA["cache_before"]["pointers"]==rB["cache_before"]["pointers"] and rA["geometry_and_graph"]["images"]==rB["geometry_and_graph"]["images"]
 gr=rB["geometry_and_graph"]["adapter_graph"];assert rA["geometry_and_graph"]["adapter_graph"] is None and rA["geometry_and_graph"]["base_graph"]=={"nodes":gr["old_nodes"],"edges":gr["old_edges"]}
 assert set(gr["new_nodes"])-set(gr["old_nodes"])=={"BNR1 Separate","BNR1 One minus G","BNR1 Combine"} and all(gr["old_nodes"][k]==gr["new_nodes"][k] for k in gr["old_nodes"]) and len(gr["added"])==6
 assert sorted([z for z in gr["old_edges"] if z!=gr["removed"]]+gr["added"])==sorted(gr["new_edges"])
 old,told,ref=png(best/f"shoulder-{txt}.png");aa,ta,A=png(p/f"A-{txt}.png");bb,tb,B=png(p/f"B-{txt}.png")
 assert aa==old and np.array_equal(A,ref) and rA["baseline_non_time_IDAT_exact"] and rA["baseline_timing_values"]=={"actual":ta,"old":told,"helper_sha":sha(p/"png_time_gate.py")}
 assert A.shape==B.shape==(320,320,4)
 cacheinfo[txt]={"A_RGBA_sha":dig(A),"IDAT_payload_sha":hashlib.sha256(b"".join(v for k,v in aa if k==b"IDAT")).hexdigest(),"cache_arrays":ds,"changed_AB_pixels":int(np.count_nonzero(np.any(A!=B,axis=2))),"old_A_exact":True}
 for j,k in enumerate((24,30,36)):
  a,wa=contour(A,k);b,wb=contour(B,k);contacts=[];aspect=True
  for l in (oldmetrics["reference1"][j],oldmetrics["reference2"][j]):aspect&=abs(b-l["W/H"])<=abs(a-l["W/H"])
  for i,q0 in enumerate(("0.05","0.1","0.2")):
   for l in (oldmetrics["reference1"][j],oldmetrics["reference2"][j]):
    v0=l["width_by_H"][q0];aa0=abs(wa[i]-v0);bb0=abs(wb[i]-v0);ax=abs(oldmetrics["axial-"+txt][j]["width_by_H"][q0]-v0)
    allA.append(float(aa0));allB.append(float(bb0));contacts.append(bb0<ax)
  assert aspect and all(contacts)
  cases.append(dict(sign=sign,threshold=k,A_aspect=a,B_aspect=b,aspect_nonregression=bool(aspect),lower_closer=int(sum(contacts)),all_lower_closer=bool(all(contacts))))
 face,weights=raster(P,L,camera["cameras"][str(sign)]);mask=face>=0;I=face[mask];w=weights[mask]
 assert mask.sum()==m["views"][txt]["source_visible_pixels"]
 def inter(a):return np.einsum("ij,ijk->ik",w,a[I])
 pos=inter(P[L]);N=unit(inter(d["N"].reshape(-1,3,3)));T=unit(inter(d["T"].reshape(-1,3,3)));T=unit(T-N*(T*N).sum(axis=1,keepdims=True))
 W=np.sign(np.sum(w*d["W"].reshape(-1,3)[I],axis=1));assert np.all(abs(W)==1);Bv=unit(np.cross(N,T))*W[:,None]
 U=uv.reshape(-1,3,2).astype(float);U[:,:,1]=1-U[:,:,1];uv=inter(U)
 lamps=[rA["scene"]["lights"][k] for k in ("Key","Fill")];imgA=lum(A);imgB=lum(B);act=local((imgB-imgA)/np.maximum(gaussian_filter(imgA,8),1e-8))
 def light(n):
  z=np.zeros(len(pos))
  for lamp in lamps:
   V=np.asarray(lamp["matrix"])[:3,3]-pos;dist=np.linalg.norm(V,axis=1);assert dist.min()>0
   z+=lamp["energy"]*np.maximum(np.sum(n*V,axis=1)/dist,0)/dist**2
  return z
 use=interior_mask(mask,.6,.22,.78,12);levels={}
 for level in (0,1,2):
  nm=bilinear(mip(level),uv);na=unit(T*nm[:,0,None]+Bv*nm[:,1,None]+N*nm[:,2,None]);nb=unit(T*nm[:,0,None]-Bv*nm[:,1,None]+N*nm[:,2,None])
  a=light(na);b=light(nb);scale=np.median(a[a>0]);z=np.zeros(mask.shape);z[mask]=(b-a)/scale
  delta=local(extend(z,mask));j=use&(abs(delta)>1e-12);a0=delta[j];b0=act[j]
  k=max(1,int(np.ceil(len(a0)*.30)));order=np.argsort(-abs(a0),kind="stable")[:k]
  cc=corr(a0,b0);ss=float(np.mean(np.sign(a0[order])==np.sign(b0[order])));assert cc>=.2 and ss>=.6
  stored=m["views"][txt]["proxy_levels"][str(level)]
  assert len(a0)==stored["pixels"] and abs(cc-stored["r"])<1e-10 and ss==stored["top30_sign"]
  levels[str(level)]={"correlation":cc,"sign":ss,"pixels":int(len(a0)),"proxy_rms":float(np.sqrt(np.mean(a0*a0))),"actual_rms":float(np.sqrt(np.mean(b0*b0)))}
 broad={}
 for lo,hi in ((.12,.24),(.30,.42),(.48,.60),(.70,.80)):
  j=interior_mask(mask,.4,lo,hi,None);a=float(np.median(imgA[j]));b=float(np.median(imgB[j]));key=f"{lo}-{hi}";r0=m["views"][txt]["broad"][key]
  assert abs(a-b)<=1/255 and abs(a-r0["A"])<1e-14 and abs(b-r0["B"])<1e-14
  broad[key]=abs(a-b)
 la,ba,pa=stats(A);lb,bb,pb=stats(B);ratio=lb/la;br=np.asarray(bb)/ba
 assert .95<=ratio<=1.25 and np.all((br[3:]>=.85)&(br[3:]<=1.15))
 stored=m["views"][txt];assert abs(ratio-stored["local_ratio"])<1e-13 and ma(br-stored["bands_ratio"])<1e-13 and pa==stored["stats_A"]["pixels"] and pb==stored["stats_B"]["pixels"]
 rgb_rms=float(np.sqrt(np.mean(((A[:,:,:3].astype(float)-B[:,:,:3])/255)**2)));assert abs(rgb_rms-stored["rgb_diff_RMS"])<1e-14
 results[txt]={"levels":levels,"broad_median_deltas":broad,"local_RMS_ratio":ratio,"band_ratio":br.tolist(),"rgb_diff_RMS":rgb_rms,"visible_pixels":int(mask.sum())}
assert np.array_equal(allA,v["all_36_contour_errors_A"]) and np.array_equal(allB,v["all_36_contour_errors_B"]) and cases==m["raster_cases"] and len(allA)==36 and np.mean(allB)<=np.mean(allA)
assert all(m["gates"].values()) and m["all_numeric"]
print(json.dumps(dict(scope="four saved native320 renders and technical direction comparison PASS, art HOLD; no original evaluator/renderer execution",all_locks_verified=True,render_wall_s=rep["wall_s"],cache=cacheinfo,results=results,lower_mean=[float(np.mean(allA)),float(np.mean(allB))],shape_cases=len(cases),all36_nonregression_source_axial=True,elapsed_s=time.monotonic()-t0),indent=2,allow_nan=False))
