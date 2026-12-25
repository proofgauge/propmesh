"""Single predeclared research geometry transform, no rendering or upstream writes."""
from pathlib import Path
from dataclasses import replace
import hashlib, json, struct, sys, time
import numpy as np

START=time.perf_counter()
OUT=Path(__file__).resolve().parent
PARENT=OUT.parent
SRC=PARENT/'propmesh-weathered-research'/'src'
sys.path.insert(0,str(SRC))
from propmesh.earthenware import generate_earthenware_jar, _PROFILE
from propmesh.earthenware_pbr import _surface_chart
from propmesh.generator import _compute_smooth_normals
from propmesh.exporter import _pad4

BASE_SHA='59e72614bbba5702679280845525869614bb5cd48eb61b23468e048b21293814'
AXIAL_SHA='a5a2189a57ec59bc812eb3694377c311a87a62b5a46df634729b95a079a70f16'
SOURCE_HASHES={
 'propmesh/earthenware.py':'59aa308e208d43072081d756b4d72e1240e950ea2dd78e70b04073abaa419940',
 'propmesh/earthenware_pbr.py':'7f88190bd405810226230b76c23c5769be7ea50d05336ecacd7b9b4e58085289',
 'propmesh/earthenware_weathering.py':'6d482d6276dacda3d0c5499cbc7efee3c0498119c17c0fa23dd2d8af7dcf57a3',
}
def sha(x): return hashlib.sha256(x).hexdigest()
def load(path):
 raw=path.read_bytes();magic,ver,total=struct.unpack_from('<4sII',raw);assert magic==b'glTF' and ver==2 and total==len(raw)
 n,k=struct.unpack_from('<II',raw,12);assert k==0x4e4f534a
 d=json.loads(raw[20:20+n]);m,k=struct.unpack_from('<II',raw,20+n);assert k==0x004e4942
 b=raw[28+n:28+n+m];assert len(b)==m and 28+n+m==len(raw)
 return raw,d,b

def accessor(d,b,attr):
 pr=d['meshes'][0]['primitives'][0];i=pr['indices'] if attr=='indices' else pr['attributes'][attr]
 a=d['accessors'][i];v=d['bufferViews'][a['bufferView']];dt={5126:'<f4',5125:'<u4',5123:'<u2'}[a['componentType']]
 dim={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[a['type']];assert 'byteStride' not in v and 'sparse' not in a
 off=v.get('byteOffset',0)+a.get('byteOffset',0);nb=a['count']*dim*np.dtype(dt).itemsize
 assert off+nb<=len(b) and nb<=v['byteLength']
 return np.frombuffer(b,dtype=dt,count=a['count']*dim,offset=off).reshape(-1,dim),i,off,nb

def read(d,b,a):return accessor(d,b,a)[0]
def digest_image(d,b,i):
 v=d['bufferViews'][d['images'][i]['bufferView']];off=v.get('byteOffset',0);return sha(b[off:off+v['byteLength']])
def mesh_geom(v,f):
 t=v[f].astype(np.float64);cr=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);ar=np.linalg.norm(cr,axis=1)*.5
 six=np.einsum('ij,ij->i',t[:,0],cr);vol=six.sum()/6
 centroid=(six[:,None]*t.sum(axis=1)).sum(axis=0)/(24*vol)
 return cr,ar,float(vol),centroid

def derivatives(v,f,uv):
 t=v[f].astype(np.float64);u=uv[f].astype(np.float64)
 p=t[:,1]-t[:,0];q=t[:,2]-t[:,0];a=u[:,1]-u[:,0];b=u[:,2]-u[:,0]
 det=a[:,0]*b[:,1]-a[:,1]*b[:,0];assert np.min(np.abs(det))>1e-10
 du=(p*b[:,1,None]-q*a[:,1,None])/det[:,None]
 dv=(q*a[:,0,None]-p*b[:,0,None])/det[:,None]
 return du,dv,det

def quality_basis(v,f,uv,n,t):
 du,dv,det=derivatives(v,f,uv)
 N=n[f].astype(np.float64);T=t[f][...,:3].astype(np.float64)
 dp=du[:,None,:]-N*np.einsum('fki,fi->fk',N,du)[:,:,None]
 dp/=np.linalg.norm(dp,axis=2,keepdims=True)
 cs=np.einsum('fki,fki->fk',dp,T)
 B=np.cross(N,T)*t[f][...,3,None]
 hd=np.einsum('fki,fi->fk',B,dv)
 return {'min_abs_uv_det':float(np.min(np.abs(det))), 'min_tangent_cos':float(cs.min()), 'p01_tangent_cos':float(np.quantile(cs,.01)),
         'nonpositive_handedness':int(np.count_nonzero(hd<=0)), 'max_normal_unit_error':float(np.max(np.abs(np.linalg.norm(n,axis=1)-1))),
         'max_tangent_unit_error':float(np.max(np.abs(np.linalg.norm(t[:,:3],axis=1)-1))),
         'max_normal_tangent_dot':float(np.max(np.abs(np.einsum('ij,ij->i',n,t[:,:3]))))}

# Research scope: exact saved lower input; only uniform horizontal scaling.
LOWER_SHA='58c339c8c5283220029fd8f1a329e20f4b60009d58a708816e803318c61e4114'
F=.965
S=np.array([F,1.,F],np.float64)
for path,h in SOURCE_HASHES.items():assert sha((SRC/path).read_bytes())==h,path
raw0,doc0,bin0=load(PARENT/'propmesh-earthenware-lower-form-research'/'lower.glb');assert sha(raw0)==LOWER_SHA
rawA,docA,binA=load(PARENT/'propmesh-rim-review'/'axial.glb');assert sha(rawA)==AXIAL_SHA
for field in ('materials','images','textures','samplers'):assert doc0[field]==docA[field]
for field in ('COLOR_0','TEXCOORD_0','indices'):assert np.array_equal(read(doc0,bin0,field),read(docA,binA,field))
assert all(digest_image(doc0,bin0,i)==digest_image(docA,binA,i) for i in range(len(doc0['images'])))
m=generate_earthenware_jar(seed=42,segments=160);ch0,uv,_,src,_=_surface_chart(m,160);n=m.vertex_count;f=m.faces.astype(np.int64);cf=ch0.faces.astype(np.int64)
assert n==39682 and len(src)==40252 and len(f)==79360
old=read(doc0,bin0,'POSITION')[:n].copy();oldn=read(doc0,bin0,'NORMAL');oldt=read(doc0,bin0,'TANGENT')
assert np.array_equal(old[src],read(doc0,bin0,'POSITION'));assert np.array_equal(read(doc0,bin0,'indices').reshape(-1,3),cf);assert np.array_equal(read(doc0,bin0,'TEXCOORD_0'),uv)
oldmesh=replace(m,vertices=old,normals=_compute_smooth_normals(old,m.faces),dimensions_m=tuple(float(x) for x in np.ptp(old,axis=0)))
oc,_,_,os,_=_surface_chart(oldmesh,160)
assert np.array_equal(oc.normals,oldn) and np.array_equal(os,src) and np.array_equal(oc.faces,ch0.faces)

# The only position operation: diagonal positive affine, y unchanged.
ideal=old.astype(np.float64)*S;new=ideal.astype(np.float32)
assert np.array_equal(new[:,1],old[:,1]) and np.array_equal(new[-2:],old[-2:]) and np.isfinite(new).all()
rounding=np.abs(new.astype(np.float64)-ideal);rounding_limit=5e-9;assert rounding.max()<=rounding_limit
newmesh=replace(m,vertices=new,normals=_compute_smooth_normals(new,m.faces),dimensions_m=tuple(float(x) for x in np.ptp(new,axis=0)))
ch,_,tan,ns,_=_surface_chart(newmesh,160);assert np.array_equal(ns,src) and np.array_equal(ch.faces,ch0.faces)
# The same frozen material-space cap derivative method as lower candidate.
cap_mask=(f>=n-2).any(axis=1);capf=cf[cap_mask];du,dv,_=derivatives(ch.vertices,capf,uv)
capv=ch.vertices[capf].astype(np.float64);w=np.linalg.norm(np.cross(capv[:,1]-capv[:,0],capv[:,2]-capv[:,0]),axis=1)
au=np.zeros((len(src),3),np.float64);av=np.zeros_like(au)
for k in range(3):np.add.at(au,capf[:,k],du*w[:,None]);np.add.at(av,capf[:,k],dv*w[:,None])
ids=np.unique(capf);norm=ch.normals[ids].astype(np.float64);tv=au[ids]-norm*np.einsum('ij,ij->i',au[ids],norm)[:,None];tv/=np.linalg.norm(tv,axis=1,keepdims=True)
hand=np.where(np.einsum('ij,ij->i',np.cross(norm,tv),av[ids])<0,-1.,1.);tan[ids]=np.c_[tv,hand].astype(np.float32)
for k in (n-2,n-1):
 matching=ids[src[ids]==k];assert len(matching)==1;tan[k]=tan[matching[0]]
# Normals of exact affine-transformed oriented faces follow inverse transpose.
expected_n=oldn.astype(np.float64)/S;expected_n/=np.linalg.norm(expected_n,axis=1,keepdims=True)
normal_affine_diff=float(np.max(np.abs(ch.normals-expected_n)))
oldcr,olda,oldvol,oldcent=mesh_geom(old,f);cr,a,newvol,cent=mesh_geom(new,f)
cos=np.einsum('ij,ij->i',oldcr,cr)/(np.linalg.norm(oldcr,axis=1)*np.linalg.norm(cr,axis=1))
assert a.min()>0 and cos.min()>0 and .00035<newvol<.0012
edges=np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]);un,inv,ct=np.unique(np.sort(edges,axis=1),axis=0,return_inverse=True,return_counts=True)
bal=np.bincount(inv,weights=np.where(edges[:,0]<edges[:,1],1.,-1.));assert np.all(ct==2) and not np.any(bal) and n-len(un)+len(f)==2
base=new[:160][:,[0,2]].astype(np.float64);base0=old[:160][:,[0,2]].astype(np.float64)
base_cross=base[:,0]*np.roll(base,-1,axis=0)[:,1]-base[:,1]*np.roll(base,-1,axis=0)[:,0]
base_cross0=base0[:,0]*np.roll(base0,-1,axis=0)[:,1]-base0[:,1]*np.roll(base0,-1,axis=0)[:,0]
assert np.all(base_cross>0) and np.all(new[:160,1]==0) and new[:,1].min()==0
ring_margin=np.min((np.roll(base,-1,axis=0)[:,0]-base[:,0])*(cent[2]-base[:,1])-(np.roll(base,-1,axis=0)[:,1]-base[:,1])*(cent[0]-base[:,0]));assert ring_margin>0
volume_ratio=newvol/oldvol;support_ratio=base_cross.sum()/base_cross0.sum();cent_diff=float(np.max(np.abs(cent-oldcent*S)))
assert abs(volume_ratio-F**2)<2e-7 and abs(support_ratio-F**2)<2e-7 and cent_diff<1e-8
# All sectional width ratios relative to actual global width; no particular
# height or photographic sample is fit individually after the declaration.
rings=(n-2)//160;vr0=old[:-2].astype(np.float64).reshape(rings,160,3);vr1=new[:-2].astype(np.float64).reshape(rings,160,3)
bbox0=np.ptp(old.astype(np.float64),axis=0);bbox1=np.ptp(new.astype(np.float64),axis=0)
w0=np.ptp(vr0,axis=1)[:,[0,2]];w1=np.ptp(vr1,axis=1)[:,[0,2]]
normalized_profile_residual=float(np.max(np.abs(w1/bbox1[[0,2]]-w0/bbox0[[0,2]])));section_width_scaled_err=float(np.max(np.abs(w1-F*w0)))
c0=np.sum(np.linalg.norm(np.roll(vr0[:,:,[0,2]],-1,axis=1)-vr0[:,:,[0,2]],axis=2),axis=1);c1=np.sum(np.linalg.norm(np.roll(vr1[:,:,[0,2]],-1,axis=1)-vr1[:,:,[0,2]],axis=2),axis=1)
assert normalized_profile_residual<1e-7 and section_width_scaled_err<1e-8
# Paired source correspondence, strict .965 horizontal scale within float32.
yo=np.unique(np.r_[np.linspace(0,.225,105),_PROFILE[:,0]]);yi=np.unique(np.r_[np.linspace(.008,.225,100),_PROFILE[(_PROFILE[:,0]>.008)&(_PROFILE[:,0]<.225),0]])[::-1]
assert len(yo)+18+len(yi)==rings
pairs=[(int(np.where(yo==yy)[0][0]),len(yo)+18+int(np.where(yi==yy)[0][0])) for yy in np.intersect1d(yo,yi)]
rad0=[];rad1=[];eu0=[];eu1=[]
for i,j in pairs:
 oa=vr0[i];ob=vr0[j];na=vr1[i];nb=vr1[j]
 rad0.extend(np.hypot(oa[:,0],oa[:,2])-np.hypot(ob[:,0],ob[:,2]));rad1.extend(np.hypot(na[:,0],na[:,2])-np.hypot(nb[:,0],nb[:,2]));eu0.extend(np.linalg.norm(oa[:,[0,2]]-ob[:,[0,2]],axis=1));eu1.extend(np.linalg.norm(na[:,[0,2]]-nb[:,[0,2]],axis=1))
rad0=np.array(rad0);rad1=np.array(rad1);eu0=np.array(eu0);eu1=np.array(eu1)
raderr=float(np.max(np.abs(rad1-F*rad0)));euerr=float(np.max(np.abs(eu1-F*eu0)));assert rad1.min()>0 and max(raderr,euerr)<=3e-8
bq0=quality_basis(oc.vertices,cf,uv,oldn,oldt);bq1=quality_basis(ch.vertices,cf,uv,ch.normals,tan)
pass_basis=(bq1['min_tangent_cos']>=.995 and bq1['nonpositive_handedness']==0 and max(bq1['max_normal_unit_error'],bq1['max_tangent_unit_error'],bq1['max_normal_tangent_dot'])<=3e-7)
# Only three geometry accessor payloads may change; no material/UV rewrite.
doc=json.loads(json.dumps(doc0));payload=bytearray(bin0);ranges=[]
for attr,a0 in [('POSITION',ch.vertices),('NORMAL',ch.normals),('TANGENT',tan)]:
 orig,i,off,nb=accessor(doc,payload,attr);newb=np.ascontiguousarray(a0,dtype='<f4').tobytes();assert len(newb)==nb
 del orig;payload[off:off+nb]=newb;ranges.append((off,off+nb));ac=doc['accessors'][i]
 if 'min' in ac:ac['min']=np.min(a0,axis=0).tolist()
 if 'max' in ac:ac['max']=np.max(a0,axis=0).tolist()
for attr in ('COLOR_0','TEXCOORD_0','indices'):assert np.array_equal(read(doc,payload,attr),read(doc0,bin0,attr))
for field in ('materials','textures','images','samplers'):assert doc[field]==doc0[field]
for i in range(len(doc['images'])):assert digest_image(doc,payload,i)==digest_image(doc0,bin0,i)
prev=0
for s,e in sorted(ranges):assert payload[prev:s]==bin0[prev:s];prev=e
assert payload[prev:]==bin0[prev:]
bin_blob=_pad4(bytes(payload),b'\0');js=_pad4(json.dumps(doc,separators=(',',':'),allow_nan=False).encode(),b' ')
raw=struct.pack('<4sII',b'glTF',2,12+8+len(js)+8+len(bin_blob))+struct.pack('<II',len(js),0x4e4f534a)+js+struct.pack('<II',len(bin_blob),0x004e4942)+bin_blob
cand=OUT/'width.glb';assert not cand.exists();cand.write_bytes(raw)
rraw,rd,rb=load(cand);assert rraw==raw
for a0,vv in [('POSITION',ch.vertices),('NORMAL',ch.normals),('TANGENT',tan),('TEXCOORD_0',uv)]:assert np.array_equal(read(rd,rb,a0),vv)
assert np.array_equal(read(rd,rb,'indices').reshape(-1,3),cf)
ev={'status':'GEOMETRY_NUMERICAL_PENDING_EXACT_FINITE_AUDIT' if pass_basis else 'HOLD_TANGENT_BASIS','source_sha256':SOURCE_HASHES,'input_lower_sha256':LOWER_SHA,'output_sha256':sha(rraw),'output_file_bytes':len(rraw),
 'horizontal_scale':F,'ideal_determinant':F**2,'min_ideal_singular':F,'float32_max_rounding_error_m':float(rounding.max()),'all_y_exact':True,'old_bbox_m':[old.min(0).tolist(),old.max(0).tolist()],'new_bbox_m':[new.min(0).tolist(),new.max(0).tolist()],
 'old_W_over_H_xz':(bbox0[[0,2]]/bbox0[1]).tolist(),'new_W_over_H_xz':(bbox1[[0,2]]/bbox1[1]).tolist(),'all_ring_normalized_section_width_max_residual':normalized_profile_residual,'ring_width_scaled_max_residual_m':section_width_scaled_err,'ring_xz_circumference_scaled_max_residual_m':float(np.max(np.abs(c1-F*c0))), 'max_displacement_m':float(np.linalg.norm(new.astype(np.float64)-old,axis=1).max()),
 'welded_vertices':n,'chart_vertices':len(src),'triangles':len(f),'edges':len(un),'edge_incidence_two':True,'oriented_edge_balance':True,'euler':2,
 'volume_m3_before_after':[oldvol,newvol],'volume_ratio':volume_ratio,'planar_support_area_m2_before_after':[float(base_cross0.sum()/2),float(base_cross.sum()/2)],'support_ratio':float(support_ratio),'ground_y_zero':True,'projected_centroid_inside_support_min_cross_m2':float(ring_margin),'centroid_affine_max_residual_m':cent_diff,'min_face_normal_cos':float(cos.min()),'min_face_area_m2_before_after':[float(olda.min()),float(a.min())],'normal_inverse_transpose_actual_max_component_diff':normal_affine_diff,
 'paired_levels':len(pairs),'paired_points':len(rad0),'radial_m_before_range':[float(rad0.min()),float(rad0.max())],'radial_m_after_range':[float(rad1.min()),float(rad1.max())],'radial_scaled_max_residual_m':raderr,'euclidean_xz_m_before_range':[float(eu0.min()),float(eu0.max())],'euclidean_xz_m_after_range':[float(eu1.min()),float(eu1.max())],'euclidean_xz_scaled_max_residual_m':euerr,
 'old_basis':bq0,'new_basis':bq1,'basis_gate_pass':bool(pass_basis),'all_non_position_normal_tangent_binary_bytes_exact':True,'full_index_uv_color_material_image_exact':True,'frozen_uv_material_scale_changes_with_shape':True,'embedded_image_sha256':[digest_image(rd,rb,i) for i in range(len(rd['images']))],
 'exact_finite_audit':'PENDING; exact ideal affine injectivity and old .5mm gap do not certify stored float32 result','elapsed_build_s':time.perf_counter()-START,'rendered':False,'main_changed':False}
(OUT/'build-evidence.json').write_text(json.dumps(ev,indent=2,allow_nan=False)+'\n');print(json.dumps(ev,indent=2,allow_nan=False))
