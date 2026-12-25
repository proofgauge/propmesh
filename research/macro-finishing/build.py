from pathlib import Path
import hashlib,struct,json,io,sys,time,resource
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
out=Path(__file__).resolve().parent;root=out.parent;start=time.monotonic();sha=lambda b:hashlib.sha256(b).hexdigest();source=root/'propmesh-shoulder-private-20261225/shoulder.glb';raw=source.read_bytes();assert sha(raw)=='1ce63031ec96d459b773bd6fb6964687f61707536069a204ca0fb2f3a3eb32ed'
SRC=root/'propmesh-weathered-research/src';sys.path.insert(0,str(SRC));SH={'propmesh/earthenware.py':'59aa308e208d43072081d756b4d72e1240e950ea2dd78e70b04073abaa419940','propmesh/earthenware_pbr.py':'7f88190bd405810226230b76c23c5769be7ea50d05336ecacd7b9b4e58085289'}
for k,v in SH.items():assert sha((SRC/k).read_bytes())==v
from propmesh.earthenware import generate_earthenware_jar
from propmesh.earthenware_pbr import _surface_chart,_normal_texture
n,k=struct.unpack_from('<II',raw,12);assert k==0x4e4f534a;doc=json.loads(raw[20:20+n]);m,k=struct.unpack_from('<II',raw,20+n);assert k==0x004e4942 and len(raw)==28+n+m;payload=raw[28+n:];mat=doc['materials'][0]['normalTexture'];idx=mat['index'];im=doc['images'][doc['textures'][idx]['source']];v=doc['bufferViews'][im['bufferView']];old_png=payload[v['byteOffset']:v['byteOffset']+v['byteLength']];assert sha(old_png)=='9d13cd653b31ce0a7e9611908265cf88f3231e8abebf296b64a057964ee8848e'
mesh=generate_earthenware_jar(seed=42,segments=160);chart,uv,tan,src,L=_surface_chart(mesh,160);png,h0,normal=_normal_texture(42,L,1024,desert_finish=True);I0=np.asarray(Image.open(io.BytesIO(old_png)));assert png==old_png and np.array_equal(np.asarray(Image.open(io.BytesIO(png))),I0);assert h0.shape==(1024,1024) and I0.shape==(1024,1024,3)
N=1024;g=doc['meshes'][0]['primitives'][0]
def attr(name,d):
 a=doc['accessors'][g['attributes'][name]];vv=doc['bufferViews'][a['bufferView']];return np.frombuffer(payload,'<f4',offset=vv.get('byteOffset',0)+a.get('byteOffset',0),count=a['count']*d).reshape(-1,d)
P=attr('POSITION',3)[:118*160].reshape(118,160,3).astype(float);V=attr('TEXCOORD_0',2)[:118*160].reshape(118,160,2).astype(float);rv=V[:,:,1].mean(1);assert np.all(V[:,:,1]==rv[:,None]);ry=P[:,:,1].mean(1);rc=np.linalg.norm(np.roll(P,-1,axis=1)-P,axis=2).sum(1);rs=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=2).mean(1))];assert np.all(np.diff(rv)>0) and np.all(np.diff(rs)>0)
vcent=(np.arange(N)+.5)/N;vedge=np.arange(N+1)/N;cy=np.interp(vcent,rv,ry);C=np.interp(vcent,rv,rc);ds=np.diff(np.interp(vedge,rv,rs));good=(vedge[:-1]>=rv[0])&(vedge[1:]<=rv[-1])&(ds>0);ds=np.where(good,ds,L/N);du=np.where(good,C/N,.58/N);area=ds*du;assert np.all(area>0)
# Fixed continuous contact field, nominal metric as declared. No geometric stamps.
rng=np.random.default_rng(20261225);z=gaussian_filter(rng.standard_normal((N,N)),sigma=(.012/(L/N),.004/(.58/N)),mode='wrap');phase=.006*np.sin(2*np.pi*vcent*L/.080)/(.58/N);zt=np.empty_like(z)
for j,phi in enumerate(phase):
 k=int(np.floor(phi));a=phi-k;zt[j]=(1-a)*np.roll(z[j],k)+a*np.roll(z[j],k+1)
zt=(zt-zt.mean())/zt.std();ss=lambda t:t*t*(3-2*t);M=ss(np.clip((zt+.2)/.8,0.,1.))*ss(np.clip((cy-.04)/.015,0.,1.))[:,None]*ss(np.clip((.18-cy)/.015,0.,1.))[:,None];M[~good]=0.
active=M>0;treated=M>=.75;assert np.any(treated) and np.any(M==0);body=(good&(cy>=.04)&(cy<=.18))[:,None]&np.ones((1,N),bool);assert not np.any(active&~body)
# Symmetric finite volume conductance. U wrap; V never wraps.
ku=np.minimum(M,np.roll(M,-1,axis=1))*.25*(ds/du)[:,None]
kv=np.minimum(M[:-1],M[1:])*((du[:-1]+du[1:])/(ds[:-1]+ds[1:]))[:,None]
sumK=ku+np.roll(ku,1,axis=1);sumK[:-1]+=kv;sumK[1:]+=kv;dt=.2/float(np.max(sumK/area[:,None]));assert np.all(dt*sumK/area[:,None]<=.2000000000001)
h=h0.copy();A=np.broadcast_to(area[:,None],h.shape);mass0=float(np.sum((A*h0)[active]));den=float(np.sum((A*np.abs(h0))[active]));assert den>0;lo0=float(h.min());hi0=float(h.max());log=[]
for step in range(12):
 U=ku*(np.roll(h,-1,axis=1)-h);W=kv*(h[1:]-h[:-1]);F=U-np.roll(U,1,axis=1);F[:-1]+=W;F[1:]-=W;hh=h+dt*F/A
 rel=abs(float(np.sum((A*hh)[active]))-mass0)/den;log.append(dict(step=step+1,mass_rel=rel,minimum=float(hh.min()),maximum=float(hh.max()),outside_exact=bool(np.array_equal(hh[~active],h0[~active])),finite=bool(np.isfinite(hh).all())))
 h=hh
halo=np.roll(active,1,axis=1)|np.roll(active,-1,axis=1);halo[1:]|=active[:-1];halo[:-1]|=active[1:];allowed=active|halo;halo=allowed&~active
assert np.any(halo);assert not np.any(allowed&~(good[:,None]&np.ones((1,N),bool)))
# Actual-metric gradient diagnostics (only valid outer body/halo), using center-to-center distances.
def phys(Z):
 u=(np.roll(Z,-1,axis=1)-np.roll(Z,1,axis=1))/(2*du[:,None]);v=np.zeros_like(Z);cen=np.r_[0.,np.cumsum((ds[:-1]+ds[1:])*.5)];v[1:-1]=(Z[2:]-Z[:-2])/(cen[2:]-cen[:-2])[:,None];return u,v
def nominal(Z):
 u=(np.roll(Z,-1,axis=1)-np.roll(Z,1,axis=1))*(N/(2*.58));v=(np.roll(Z,-1,axis=0)-np.roll(Z,1,axis=0))*(N/(2*L));return u,v
def en(u,v,mask):
 a=A[mask];eu=float(np.dot(a,u[mask]**2)/a.sum());ev=float(np.dot(a,v[mask]**2)/a.sum());return dict(U=eu,V=ev,total=eu+ev,dir_ratio=ev/max(eu,1e-300))
u0,v0=phys(h0);u1,v1=phys(h);B0=en(u0,v0,body);B1=en(u1,v1,body);T0=en(u0,v0,treated);T1=en(u1,v1,treated);reduc=1-T1['total']/T0['total'];dirreduc=1-T1['dir_ratio']/T0['dir_ratio'];H0=np.hypot(u0,v0)[halo];H1=np.hypot(u1,v1)[halo];nd0,nv0=nominal(h0);nd1,nv1=nominal(h);G0=np.hypot(nd0,nv0);G1=np.hypot(nd1,nv1)
vec=np.stack((-nd1,-nv1,np.ones_like(h)),axis=2);vec/=np.linalg.norm(vec,axis=2,keepdims=True);rgb=np.rint(np.clip(vec*.5+.5,0.,1.)*255).astype(np.uint8);dec=rgb.astype(float)/255*2-1;dec0=I0.astype(float)/255*2-1
# Source generator exact packing must also equal source image through our nominal derivative code.
vec0=np.stack((-nd0,-nv0,np.ones_like(h0)),axis=2);vec0/=np.linalg.norm(vec0,axis=2,keepdims=True);rgb0=np.rint(np.clip(vec0*.5+.5,0.,1.)*255).astype(np.uint8);assert np.array_equal(rgb0,I0)
normerr=lambda a:float(np.max(abs(np.linalg.norm(a,axis=2)-1)))
gates=dict(own_source_exact=True,mass=all(x['mass_rel']<=1e-10 for x in log),extrema=all(x['minimum']>=lo0-1e-12 and x['maximum']<=hi0+1e-12 for x in log),outside_h=all(x['outside_exact'] for x in log),finite=all(x['finite'] for x in log),PNGoutside=bool(np.array_equal(rgb[~allowed],I0[~allowed])),normal_valid=bool(np.all(dec[:,:,2]>0) and normerr(dec)<=normerr(dec0)+1e-6),body_energy_nonincrease=B1['total']<=B0['total'],treated_energy_10_40=.10<=reduc<=.40,treated_direction_decrease=dirreduc>=.10,nominal_global_nonincrease=bool(np.mean(G1**2)<=np.mean(G0**2) and np.percentile(G1,99)<=np.percentile(G0,99)),halo_nonincrease=bool(np.percentile(H1,99)<=np.percentile(H0,99)+1e-12 and H1.max()<=H0.max()+1e-12))
np.savez_compressed(out/'fields.npz',h0=h0,h1=h,M=M,area_per_texel_row_m2=area,du_m=du,ds_m=ds,old_rgb=I0,new_rgb=rgb,allowed=allowed,active=active,treated=treated)
rep=dict(input_sha256=sha(raw),source_normal_png_sha256=sha(old_png),source_normal_png_byte_exact=True,original_arc_m=L,seed=20261225,step_dt_surrogate=dt,shape=(N,N),active_texels=int(active.sum()),treated_texels=int(treated.sum()),halo_texels=int(halo.sum()),body_texels=int(body.sum()),changed_texels=int(np.any(rgb!=I0,axis=2).sum()),mass0_m3=mass0,active_mass_scale_m3=den,step_log=log,body_energy_old=B0,body_energy_new=B1,treated_old=T0,treated_new=T1,treated_energy_reduction=reduc,treated_direction_ratio_reduction=dirreduc,halo_p99_before_after=[float(np.percentile(H0,99)),float(np.percentile(H1,99))],halo_max_before_after=[float(H0.max()),float(H1.max())],nominal_slope_RMS=[float(np.sqrt(np.mean(G0**2))),float(np.sqrt(np.mean(G1**2)))],nominal_slope_p99=[float(np.percentile(G0,99)),float(np.percentile(G1,99))],normal_decode_unit_error=[normerr(dec0),normerr(dec)],gates={k:bool(v) for k,v in gates.items()},preflight_pass=all(gates.values()),fields_sha256=sha((out/'fields.npz').read_bytes()),wall_s=time.monotonic()-start,rss_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
(out/'build-evidence.json').write_text(json.dumps(rep,indent=2,allow_nan=False));print(json.dumps(rep,indent=2,allow_nan=False),flush=True)
if not rep['preflight_pass']:raise SystemExit(2)
f=io.BytesIO();Image.fromarray(rgb,'RGB').save(f,format='PNG',compress_level=5);new=f.getvalue();data=bytearray(payload);data.extend(b'\0'*((-len(data))%4));off=len(data);data.extend(new);doc['bufferViews'].append({'buffer':0,'byteOffset':off,'byteLength':len(new)});doc['images'].append({'bufferView':len(doc['bufferViews'])-1,'mimeType':'image/png','name':'local_finish_conservative_normal_ours'});doc['textures'].append({'source':len(doc['images'])-1,'sampler':doc['textures'][idx]['sampler']});mat['index']=len(doc['textures'])-1;data.extend(b'\0'*((-len(data))%4));doc['buffers'][0]['byteLength']=len(data);assert bytes(data[:len(payload)])==payload
j=json.dumps(doc,separators=(',',':'),allow_nan=False).encode();j+=b' '*((-len(j))%4);out_raw=struct.pack('<4sII',b'glTF',2,12+8+len(j)+8+len(data))+struct.pack('<II',len(j),0x4e4f534a)+j+struct.pack('<II',len(data),0x004e4942)+data
path=out/'finish.glb';assert not path.exists();path.write_bytes(out_raw);rep.update(candidate_sha256=sha(out_raw),new_normal_png_sha256=sha(new),all_old_binary_exact=True);(out/'build-evidence.json').write_text(json.dumps(rep,indent=2,allow_nan=False));print('CANDIDATE',sha(out_raw),flush=True)
