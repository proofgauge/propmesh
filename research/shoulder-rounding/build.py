"""One predeclared local shoulder expansion; fixed source; no repository writes."""
from pathlib import Path
from dataclasses import replace
import sys,json,struct,hashlib,time,numpy as np
START=time.monotonic();out=Path(__file__).resolve().parent;root=out.parent
sha=lambda b:hashlib.sha256(b).hexdigest()
source=root/'propmesh-earthenware-lower-form-research/lower.glb';oldraw=source.read_bytes();assert sha(oldraw)=='58c339c8c5283220029fd8f1a329e20f4b60009d58a708816e803318c61e4114'
SRC=root/'propmesh-weathered-research/src';sys.path.insert(0,str(SRC))
SH={'propmesh/earthenware.py':'59aa308e208d43072081d756b4d72e1240e950ea2dd78e70b04073abaa419940','propmesh/earthenware_pbr.py':'7f88190bd405810226230b76c23c5769be7ea50d05336ecacd7b9b4e58085289','propmesh/earthenware_weathering.py':'6d482d6276dacda3d0c5499cbc7efee3c0498119c17c0fa23dd2d8af7dcf57a3'}
for file,digest in SH.items():assert sha((SRC/file).read_bytes())==digest
from propmesh.earthenware import generate_earthenware_jar
from propmesh.earthenware_pbr import _surface_chart
from propmesh.generator import _compute_smooth_normals

def parse(raw):
 magic,v,l=struct.unpack_from('<4sII',raw);assert magic==b'glTF' and v==2 and l==len(raw)
 n,t=struct.unpack_from('<II',raw,12);assert t==0x4e4f534a;d=json.loads(raw[20:20+n]);m,t=struct.unpack_from('<II',raw,20+n);assert t==0x004e4942 and len(raw)==28+n+m
 return d,raw[28+n:]
def acc(d,b,attr):
 p=d['meshes'][0]['primitives'][0];i=p['indices'] if attr=='indices' else p['attributes'][attr];a=d['accessors'][i];v=d['bufferViews'][a['bufferView']];assert 'sparse' not in a and 'byteStride' not in v
 dt=np.dtype({5126:'<f4',5125:'<u4',5123:'<u2'}[a['componentType']]);k={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[a['type']];off=v.get('byteOffset',0)+a.get('byteOffset',0);nb=a['count']*k*dt.itemsize;assert off+nb<=len(b) and nb<=v['byteLength']
 return np.frombuffer(b,dt,count=a['count']*k,offset=off).reshape(-1,k),i,off,nb
def read(d,b,a):return acc(d,b,a)[0]
def geom(v,f):
 t=v[f].astype(np.float64);c=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);area=np.linalg.norm(c,axis=1)*.5;si=np.einsum('ij,ij->i',t[:,0],c);vol=float(si.sum()/6);cent=(si[:,None]*t.sum(axis=1)).sum(0)/(24*vol);return c,area,vol,cent
def quality(v,f,uv,n,t):
 P=v[f].astype(np.float64);U=uv[f].astype(np.float64);p=P[:,1]-P[:,0];q=P[:,2]-P[:,0];a=U[:,1]-U[:,0];b=U[:,2]-U[:,0];det=a[:,0]*b[:,1]-a[:,1]*b[:,0];assert np.min(abs(det))>1e-10;du=(p*b[:,1,None]-q*a[:,1,None])/det[:,None];dv=(q*a[:,0,None]-p*b[:,0,None])/det[:,None]
 N=n[f].astype(np.float64);T=t[f][...,:3].astype(np.float64);proj=du[:,None,:]-N*np.einsum('fki,fi->fk',N,du)[:,:,None];proj/=np.linalg.norm(proj,axis=2,keepdims=True);cs=np.einsum('fki,fki->fk',proj,T);hand=np.einsum('fki,fi->fk',np.cross(N,T)*t[f][...,3,None],dv)
 return dict(min_abs_uv_det=float(abs(det).min()),min_tangent_cos=float(cs.min()),p01_tangent_cos=float(np.quantile(cs,.01)),nonpositive_handedness=int((hand<=0).sum()),max_normal_unit_error=float(abs(np.linalg.norm(n,axis=1)-1).max()),max_tangent_unit_error=float(abs(np.linalg.norm(t[:,:3],axis=1)-1).max()),max_normal_tangent_dot=float(abs(np.einsum('ij,ij->i',n,t[:,:3])).max()))
old_doc,old_bin=parse(oldraw);orig=read(old_doc,old_bin,'POSITION');no=read(old_doc,old_bin,'NORMAL');to=read(old_doc,old_bin,'TANGENT');uv=read(old_doc,old_bin,'TEXCOORD_0');cf=read(old_doc,old_bin,'indices').reshape(-1,3).astype(np.int64)
m=generate_earthenware_jar(seed=42,segments=160);s0,u0,t0,src,_=_surface_chart(m,160);n=m.vertex_count;f=m.faces.astype(np.int64);assert n==39682 and len(src)==40252 and len(f)==79360 and np.array_equal(s0.faces,cf)
old=orig[:n].copy();assert np.array_equal(orig,old[src]);om=replace(m,vertices=old,normals=_compute_smooth_normals(old,m.faces),dimensions_m=tuple(np.ptp(old,axis=0).astype(float)));oc,_,ot,os,_=_surface_chart(om,160);assert np.array_equal(os,src) and np.array_equal(oc.faces,cf) and np.array_equal(oc.normals,no)
# Exact declared coordinate operation, performed once.
y=old[:,1].astype(float);ss=lambda t:t*t*t*(10.+t*(-15.+6.*t));d=.003*ss(np.clip((y-.183)/.013,0.,1.))*ss(np.clip((.210-y)/.014,0.,1.));rad=np.hypot(old[:,0].astype(float),old[:,2].astype(float));active=d>0;outside=~active;assert np.all(rad[active]>0);new=old.copy();gain=(rad[active]+d[active])/rad[active];new[active,0]=(old[active,0].astype(float)*gain).astype(np.float32);new[active,2]=(old[active,2].astype(float)*gain).astype(np.float32);assert np.array_equal(new[:,1],old[:,1]) and np.array_equal(new[outside],old[outside]) and np.isfinite(new).all();residual=np.hypot(new[:,0].astype(float),new[:,2].astype(float))-rad-d;assert np.max(abs(residual))<=2e-8
assert np.array_equal(new.min(0),old.min(0)) and np.array_equal(new.max(0),old.max(0))
nm=replace(m,vertices=new,normals=_compute_smooth_normals(new,m.faces),dimensions_m=tuple(np.ptp(new,axis=0).astype(float)));nc,_,nt,ns,_=_surface_chart(nm,160);assert np.array_equal(ns,src) and np.array_equal(nc.faces,cf) and np.array_equal(nc.vertices,new[src]);changed=np.any(new!=old,axis=1);affected=np.zeros(n,bool);affected[np.unique(f[np.any(changed[f],axis=1)])]=True
normal_changed=np.any(nc.normals!=no,axis=1);tan_changed=np.any(nt!=ot,axis=1);assert not np.any(normal_changed&~affected[src]);assert not np.any(tan_changed&~affected[src]);assert np.array_equal(to[tan_changed],ot[tan_changed])
# Prior cap basis was custom frozen; no cap has a changed neighbor.
newn=no.copy();newn[normal_changed]=nc.normals[normal_changed];newt=to.copy();newt[tan_changed]=nt[tan_changed];assert np.array_equal(newn[~affected[src]],no[~affected[src]]) and np.array_equal(newt[~affected[src]],to[~affected[src]])
cr0,a0,v0,c0=geom(old,f);cr1,a1,v1,c1=geom(new,f);cos=np.einsum('ij,ij->i',cr0,cr1)/(np.linalg.norm(cr0,axis=1)*np.linalg.norm(cr1,axis=1));ratio=abs(v1-v0)/v0
base=old[:160][:,[0,2]].astype(float);assert np.all(new[:160,1]==0) and new[:,1].min()==0 and np.array_equal(new[:160],old[:160]) and np.array_equal(new[-2:],old[-2:]);next_=np.roll(base,-1,axis=0);cross=base[:,0]*next_[:,1]-base[:,1]*next_[:,0];assert np.all(cross>0);support=(next_[:,0]-base[:,0])*(c1[2]-base[:,1])-(next_[:,1]-base[:,1])*(c1[0]-base[:,0]);
bq0=quality(orig,cf,uv,no,to);bq1=quality(nc.vertices,cf,uv,newn,newt)
gates=dict(volume=bool(.00035<v1<.0012 and 0<=((v1-v0)/v0)<=.02),orientation=bool(a1.min()>0 and cos.min()>0),ground=bool(support.min()>0),basis=bool(bq1['min_tangent_cos']>=.995 and bq1['nonpositive_handedness']==0 and max(bq1['max_normal_unit_error'],bq1['max_tangent_unit_error'],bq1['max_normal_tangent_dot'])<=3e-7))
report=dict(source_sha256=sha(oldraw),coordinate={'amplitude_m':.003,'start_y_m':.183,'peak_y_m':.196,'end_y_m':.210},vertices=n,chart_vertices=len(src),faces=len(f),changed_source=int(changed.sum()),affected_source=int(affected.sum()),below_cut_position_exact=bool(np.array_equal(nc.vertices[orig[:,1]<=.183],orig[orig[:,1]<=.183])),below_cut_count=int((orig[:,1]<=.183).sum()),normal_changed=int(normal_changed.sum()),tangent_changed=int(tan_changed.sum()),lower_basis_changes_neighborhood_only=int(((orig[:,1]<=.183)&(normal_changed|tan_changed)).sum()),max_displacement_m=float(np.max(np.linalg.norm(new.astype(float)-old.astype(float),axis=1))),outside_support_positions_exact=bool(np.array_equal(new[outside],old[outside])),outside_chart_count=int(outside[src].sum()),radial_increment_error_m=float(np.max(abs(residual))),bounds_exact=True,volume_m3=[v0,v1],volume_relative_error=ratio,centroid_m=[c0.tolist(),c1.tolist()],support_min_cross_m2=float(support.min()),foot_area_m2=float(cross.sum()*.5),min_face_area=[float(a0.min()),float(a1.min())],min_face_cos=float(cos.min()),basis_old=bq0,basis_new=bq1,gates=gates,preliminary_pass=all(gates.values()),rendered=False)
(out/'build-evidence.json').write_text(json.dumps(report,indent=2,allow_nan=False));print(json.dumps(report,indent=2,allow_nan=False),flush=True)
if not all(gates.values()):raise SystemExit(2)
# Update exactly three attributes, and their min/max metadata if present.
doc=json.loads(json.dumps(old_doc));payload=bytearray(old_bin);ranges=[]
for name,a in [('POSITION',nc.vertices),('NORMAL',newn),('TANGENT',newt)]:
 o,j,off,nb=acc(doc,payload,name);v=np.ascontiguousarray(a,dtype='<f4').tobytes();assert len(v)==nb;del o;payload[off:off+nb]=v;ranges.append((off,off+nb));ac=doc['accessors'][j]
 if 'min' in ac:ac['min']=a.min(0).tolist()
 if 'max' in ac:ac['max']=a.max(0).tolist()
last=0
for s,e in sorted(ranges):assert payload[last:s]==old_bin[last:s];last=e
assert payload[last:]==old_bin[last:]
for attr in ('indices','TEXCOORD_0','COLOR_0'):assert np.array_equal(read(doc,payload,attr),read(old_doc,old_bin,attr))
for key in ('materials','images','textures','samplers'):assert doc[key]==old_doc[key]
for j,im in enumerate(doc['images']):
 view=doc['bufferViews'][im['bufferView']];s=view.get('byteOffset',0);e=s+view['byteLength'];assert payload[s:e]==old_bin[s:e]
j=json.dumps(doc,separators=(',',':'),allow_nan=False).encode();j+=b' '*((-len(j))%4);payload.extend(b'\0'*((-len(payload))%4));raw=struct.pack('<4sII',b'glTF',2,12+8+len(j)+8+len(payload))+struct.pack('<II',len(j),0x4e4f534a)+j+struct.pack('<II',len(payload),0x004e4942)+payload
file=out/'shoulder.glb';assert not file.exists();file.write_bytes(raw);rr=file.read_bytes();nd,nb=parse(rr);assert np.array_equal(read(nd,nb,'POSITION'),nc.vertices) and np.array_equal(read(nd,nb,'NORMAL'),newn) and np.array_equal(read(nd,nb,'TANGENT'),newt)
report.update(candidate_sha256=sha(rr),non_PNT_binary_exact=True,attributes_and_materials_exact=True,build_s=time.monotonic()-START,finite_audit='pending');(out/'build-evidence.json').write_text(json.dumps(report,indent=2,allow_nan=False));print('CANDIDATE',sha(rr),flush=True)
