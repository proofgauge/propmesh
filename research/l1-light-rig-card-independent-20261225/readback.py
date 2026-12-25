"""Independent saved-only L1-C2 actual readback; no renderer/evaluator or original producer."""
from pathlib import Path
from decimal import Decimal
from datetime import datetime
import hashlib,json,time,math,re,zlib,struct,io
import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt,gaussian_filter
t0=time.monotonic();p=Path("propmesh-evaluation-light-rig-card-proxy-private-20261225");old=Path("propmesh-blender-normal-adapter-timing-pair-private-20261225");best=Path("propmesh-shoulder-private-20261225")
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
dig=lambda a:hashlib.sha256(a.tobytes()).hexdigest()
ck=lambda s,m: (None if bool(s) else (_ for _ in ()).throw(AssertionError(m)))
assert sha(p/"raw-per-gate.json")=="dd93b25777901dca00ec1087780e332881aef41d0101e0c0d214ba7a1e8c0352"
assert sha(p/"render-evidence.json")=="c4dfb08eadb7cd39c95d6d6779e39b1a8a1821112f5af87fc734b0426d5927cf"
for l in (p/"SOURCE_SHA256.txt").read_text().splitlines():
 h,n=l.split();assert sha(p/n)==h
s=json.loads((p/"raw-per-gate.json").read_text());r=json.loads((p/"render-evidence.json").read_text());st=json.loads((p/"stage-preflight.json").read_text());phys=json.loads((p/"physical-preflight.json").read_text());o=json.loads((old/"render-evidence.json").read_text())
assert all(sha(p/n)==r[k] for n,k in [('render.py','source_sha'),('physical-preflight.json','preflight_sha'),('stage-preflight.json','stage_preflight_sha'),('mask-preflight.npz','mask_sha')])
assert sha(p/"evaluate.py")==s["source_sha"] and sha(best/"camera.json")==r["camera_sha"]
for n,h in r["after_locks"].items():assert sha(Path(n))==h
assert r["all_pass"] and r["wall_s"]<=120 and not s["all_numeric"] and not s["gates"]["bands_4_8_8_16"]
assert st["all_pass"] and phys["all_pass"] and st["render_count"]==phys["render_count"]==0
for n in ['source_sha','camera_sha','mask_npz_sha']:assert st[n]==r[{'source_sha':'asset_sha','camera_sha':'camera_sha','mask_npz_sha':'mask_sha'}[n]]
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
raw=(best/"shoulder.glb").read_bytes();assert sha(best/"shoulder.glb")=="1ce63031ec96d459b773bd6fb6964687f61707536069a204ca0fb2f3a3eb32ed"
n,tag=struct.unpack_from("<I4s",raw,12);assert tag==b"JSON";doc=json.loads(raw[20:20+n]);nb,tag=struct.unpack_from("<I4s",raw,20+n);assert tag==b"BIN\0" and 28+n+nb==len(raw)
blob=memoryview(raw)[28+n:];prim=doc["meshes"][0]["primitives"][0];a=prim["attributes"]
def ac(ix,size,dt):
 d=doc["accessors"][ix];v=doc["bufferViews"][d["bufferView"]];return np.frombuffer(blob,dtype=dt,offset=v.get("byteOffset",0)+d.get("byteOffset",0),count=d["count"]*size).reshape(-1,size)
P0=ac(a["POSITION"],3,"<f4")[:,[0,2,1]].copy();P0[:,1]*=-1
uv0=ac(a["TEXCOORD_0"],2,"<f4");T0=ac(a["TANGENT"],4,"<f4");ix=ac(prim["indices"],1,"<u4").ravel()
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

# Independent ROI of full raster silhouette, not color segmentation/background.
camera=json.loads((best/"camera.json").read_text());mi,ma=np.array(camera["base_bounds"],dtype=np.float32);t=(mi+ma)*np.float32(.5);h=float((ma-mi).max())
masks=np.load(p/"mask-preflight.npz",allow_pickle=False);Y=np.array([.2126,.7152,.0722])
def roi(m,lo,hi,qlo,qhi,e=0):
 xx=np.arange(m.shape[1])[None,:];yy=np.arange(m.shape[0]);rows=np.where(m.any(axis=1))[0]
 left=np.argmax(m,axis=1);right=m.shape[1]-np.argmax(m[:,::-1],axis=1)-1
 q=(rows[-1]-yy)/(rows[-1]-rows[0]);f=(xx-left[:,None]+.5)/(right-left+1)[:,None]
 x=m&(f>=lo)&(f<=hi)&(q[:,None]>=qlo)&(q[:,None]<qhi)
 if e:x&=distance_transform_edt(m)>e
 return x
def lum(A):return A[:,:,:3].astype(float)@Y/255
def localstats(I,m):
 rows,cols=np.where(m);im=I[rows.min():rows.max()+1,cols.min():cols.max()+1,:3];mask0=m[rows.min():rows.max()+1,cols.min():cols.max()+1]
 nw=round(230*im.shape[1]/im.shape[0]);I2=np.asarray(Image.fromarray(im).resize((nw,230),Image.Resampling.LANCZOS));m2=np.asarray(Image.fromarray(mask0).resize((nw,230),Image.Resampling.NEAREST),bool)
 z=np.log(np.maximum(I2.astype(float)@Y/255,1e-5));idx=distance_transform_edt(~m2,return_distances=False,return_indices=True);z=z[tuple(idx)]
 z=z-gaussian_filter(z,12);a=[gaussian_filter(z,k) for k in [.5,1,2,4,8,16]]
 U=roi(m2,.2,.8,.22,.78,12);rr=lambda x:float(np.sqrt(np.mean(x[U]**2)))
 return np.array([rr(a[0]-a[3])]+[rr(a[j]-a[j+1]) for j in range(5)]),int(U.sum()),[230,nw]
def bandstat(A,m):
 z=lum(A); return [float(np.median(z[roi(m,.3,.7,l,u)])) for l,u in [(.12,.24),(.3,.42),(.48,.6),(.7,.8)]]
def broad_other(A,m,c):
 z=lum(A);U=roi(m,.2,.8,.22,.78,12);far=roi(m,.55,.8,.22,.78,12)
 return np.percentile(z[far],10)/c,(np.percentile(z[U],90)-np.percentile(z[U],10))/np.median(z[U])
def backdrop(sign,roll):
 # Independent frozen strip polyline; actual f32 reconstruction. No candidate production.
 a=np.arange(129,dtype=float)*(np.pi/2)/128
 back=np.column_stack((1+1.5*np.sin(a),1.5*(1-np.cos(a))))
 back[0]=(1,0);back[-1]=(2.5,1.5);back=np.vstack([back,[2.5,4.]])
 if roll:
  x=np.arange(65,dtype=float)/64.;g=10*x**3-15*x**4+6*x**5
  front=np.vstack(([-6.,-.1],np.column_stack((-2.5+1.5*x,-.1+.1*g))));front[-1]=(-1.,0.)
 else:front=np.array([[-6.,0.]])
 C=np.vstack([front,back]);v=np.column_stack((np.tile(t[0]+h*np.array([-4.,4.]),len(C)),np.repeat(t[1]+h*sign*C[:,0],2),np.repeat(h*C[:,1],2))).astype(np.float32)
 j=2*np.arange(len(C)-1);f=np.column_stack([j,j+1,j+3,j+2]).astype(np.int32)
 if sign<0:f=f[:,::-1]
 return v,f
def stage_ray(v,cam,sign):
 # independent solve against projected finite cross-section segments, dot in 2D.
 cw=np.array(cam['camera_world']);axes=cw[:3,:3]/np.linalg.norm(cw[:3,:3],axis=0);x,y=np.meshgrid(np.arange(320)+.5,np.arange(320)+.5);s=cam['ortho_scale']/320
 O=cw[:3,3]+s*((x.ravel()-160)[:,None]*axes[:,0]+(160-y.ravel())[:,None]*axes[:,1]);D=-axes[:,2]
 line=v[::2,1:].astype(float);ds=np.diff(line,axis=0)
 O2=O[:,1:];D2=D[1:];bestt=np.full(len(O),np.inf)
 for j,E in enumerate(ds):
  if abs(D2[0]*E[1]-D2[1]*E[0])<1e-15:continue
  sol=np.linalg.inv(np.column_stack([D2,-E]));t0=(line[j]-O2)@sol.T;u=t0[:,1];tt=t0[:,0];x1=O[:,0]+tt*D[0]
  valid=(tt>.001)&(u>=-1e-10)&(u<=1+1e-10)&(x1>=v[:,0].min()-1e-9)&(x1<=v[:,0].max()+1e-9)
  bestt[valid]=np.minimum(bestt[valid],tt[valid])
 vv=np.isfinite(bestt);return int(vv.sum()),np.where((~vv).reshape(320,320).any(axis=1))[0].tolist(),[float(bestt[vv].min()),float(bestt[vv].max())]
def actual_card(sign):
 # corners in same oriented order, constant -sign x face normal
 c=np.array([[.9,-1.35,-.45],[.9,-1.35,.45],[.9,.65,.45],[.9,.65,-.45]])
 c[:,:2]*=sign;return (t+h*c).astype(np.float32)
results={}
for sign in [1,-1]:
 sig=f"{sign:+d}";cam=camera["cameras"][str(sign)];a,b=[z for z in r['renders'] if z['sign']==sign]
 prior=next(z for z in o['renders'] if z['variant']=='B' and z['sign']==sign)
 assert a['geometry_and_graph']==b['geometry_and_graph'] and a['invariant_scene']==b['invariant_scene']
 # Reuse immutable prior loop arrays, rather than reimport Blender; actual new graph receipt matched same base array hash except tangent repeat if actually different.
 loop=np.load(old/f"loop-source-{sig}.npz",allow_pickle=False)
 data={k:dig(loop[k]) for k in loop.files}
 aa,tma,A=png(p/a['file']);bb,tmb,B=png(p/b['file']);oo,tmo,O=png(old/f'B-{sig}.png')
 assert aa==oo and np.array_equal(A,O) and sha(old/f'B-{sig}.png')==prior['sha'] and a['baseline_old_corrected_B_exact']
 assert a['baseline_timing_values']['actual']==tma and a['baseline_timing_values']['old']==tmo
 for e in (a,b):
  assert sha(p/e['file'])==e['sha'] and e['scene_after_equal'] and e['stage_after_equal']
  for wh in ('before','after'):
   rc=e['cache_'+wh];assert rc==json.loads((p/f'cache-{e["variant"]}-{sig}-{wh}.json').read_text());assert all(rc['array_equal'].values()) and all(rc[x] for x in ('all_pass','world_exact','images_exact','graph_exact'))
   assert rc['array_sha']==e['geometry_and_graph']['geometry_array_sha']
  assert e['cache_before']==e['cache_after']
 assert a['cache_before']==b['cache_after']
 gr=a['geometry_and_graph']['adapter_graph'];assert len(gr['added'])==6 and set(gr['new_nodes'])-set(gr['old_nodes'])=={'BNR1 Separate','BNR1 One minus G','BNR1 Combine'}
 assert gr==prior['geometry_and_graph']['adapter_graph'];assert a['geometry_and_graph']['images']==prior['geometry_and_graph']['images']
 assert all(gr['new_nodes'][k]==gr['old_nodes'][k] for k in gr['old_nodes']) and sorted([e for e in gr['old_edges'] if e!=gr['removed']]+gr['added'])==sorted(gr['new_edges'])
 # geometry independent from frozen GLB
 fa,_=raster(P0,ix.reshape(-1,3),cam);m=fa>=0;assert np.array_equal(m,masks['positive' if sign==1 else 'negative']) and dig(m)==st['geometry'][str(sign)]['mask_sha']
 assert not m[313:].any()
 medA,medB=bandstat(A,m),bandstat(B,m);aa0,bb0=medA[2],medB[2]
 rrA=medA[0]/aa0;rrB=medB[0]/bb0;upper=medB[3]/bb0
 farA,spreadA=broad_other(A,m,aa0);farB,spreadB=broad_other(B,m,bb0)
 sa,na,shA=localstats(A,m);sb,nb,shB=localstats(B,m);ratio=sb/sa
 saved=s['views'][sig];checks={'lower_ratio_A':rrA,'lower_ratio_B':rrB,'lower_gain':rrB-rrA,'mid_ratio':bb0/aa0,'upper_mid_B':upper,'far_ratio':farB/farA,'spread_ratio':spreadB/spreadA,'local_ratio':ratio[0]}
 assert all(abs(saved[k]-v)<1e-13 for k,v in checks.items()) and np.max(abs(ratio[1:]-np.array(saved['bands_ratio'])))<1e-13
 assert na==nb==saved['stats_A']['pixels']==saved['stats_B']['pixels']
 fail=not np.all((ratio[-2:]>=.85)&(ratio[-2:]<=1.25));assert fail== (sign==-1)
 # Frozen stage witness. Physical material is diffuse, nonemitting. Only stage changed.
 stage=b['stage'];v,F=backdrop(sign,True);bad,_=backdrop(sign,False)
 # exact float witness. Values from polynomial may have same exact f32; verify.
 rgeo=st['geometry'][str(sign)]
 assert dig(v)==stage['L1-C Neutral Sweep']['V_sha']==rgeo['shape_sha']['sweep_v'] and dig(F)==stage['L1-C Neutral Sweep']['faces_sha']==rgeo['shape_sha']['sweep_f']
 hit,missing,tr=stage_ray(v,cam,sign);hit0,missing0,tr0=stage_ray(bad,cam,sign)
 assert hit==102400 and missing==[] and hit0==100160 and missing0==list(range(313,320))
 assert np.max(abs(np.array(tr)-rgeo['stage_ray_t_range']))<1e-10
 vtri=v[F[:,:3]].astype(float);cross3=np.cross(vtri[:,1]-vtri[:,0],vtri[:,2]-vtri[:,0]);area=np.linalg.norm(cross3,axis=1)
 assert area.min()>0 and abs(area.min()-rgeo['min_face_area_m2'])<1e-13
 assert np.all(np.diff(v[::2,1])*sign>=0) and np.all(np.diff(v[::2,2])>=0)
 assert np.all(np.linalg.norm(np.diff(v[::2,1:].astype(float),axis=0),axis=1)>0)
 edges={}
 for face in F:
  for i,j in zip(face,np.roll(face,-1)):
   edges.setdefault(tuple(sorted([int(i),int(j)])),[]).append((int(i),int(j)))
 assert all(len(e)==1 or (len(e)==2 and e[0]==e[1][::-1]) for e in edges.values())
 assert np.min(P0[:,2])==0 and max(abs(P0[:,1]-t[1]))<h
 card=actual_card(sign)
 rc=stage['L1-C White Passive Card'];assert dig(card)==rc['V_sha']==rgeo['shape_sha']['card_v']
 k=card.astype(float)
 nv=np.cross(k[1]-k[0],k[2]-k[0]);nv/=np.linalg.norm(nv);assert np.array_equal(nv,np.array([-sign,0,0]))
 assert card[:,2].min()>0 and np.min(sign*(card[:,0]-t[0]))>np.max(sign*(P0[:,0]-t[0]))
 cmat=rc['material'];smat=stage['L1-C Neutral Sweep']['material']
 for mat,v0 in [(cmat,.85),(smat,.24)]:
  assert set(mat)=={'Diffuse BSDF','Material Output'} and mat['Diffuse BSDF']['type']=='ShaderNodeBsdfDiffuse'
  iv=dict(mat['Diffuse BSDF']['inputs']);assert max(abs(np.array(iv['Color'][:3])-v0))<1e-7 and iv['Roughness']==0
 key=stage['L1-C Softbox'];assert key['type']=='AREA' and key['shape']=='SQUARE' and abs(key['size']-h*2.4)<1e-7 and abs(key['energy']-h*h*135)<1e-6
 assert abs(key['energy']-sum(a['stage'][k]['energy'] for k in ('Key','Fill')))<1e-6
 # Pixel grain proxy cannot estimate MC variance, no diagnose as physical loss.
 results[sig]=dict(numeric=checks,bands_ratio=ratio[1:].tolist(),visible_pixels=int(m.sum()),local_pixels=na,old_control_exact_pixel_count=int(A.size),old_control_IDAT_count=sum(k==b'IDAT' for k,v in aa),actual_png_sha=[a['sha'],b['sha']],prior_loop_same_array_keys=[k for k in data if data[k]==a['cache_before']['array_sha'][k]],stage_hit=hit,old_flat_hit=hit0,new_stage_ray_t=tr,old_flat_missing_rows=missing0,body_all_on_plateau=True,card_min_z=float(card[:,2].min()),stage_min_doubled_area=float(area.min()),stage_power_W_ui=key['energy'],old_numeric_HOLD=True)
print(json.dumps(dict(results=results,wall_s=time.monotonic()-t0,actual_render_s=r['wall_s'],scope='Saved-only readback; no new render; one seed without replicate no noise-vs-light attribution'),indent=2,sort_keys=True,allow_nan=False))
