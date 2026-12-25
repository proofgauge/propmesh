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

for f,h in SOURCE_HASHES.items():assert sha((SRC/f).read_bytes())==h, f
br,bd,bb=load(PARENT/'propmesh-rim-review'/'base.glb');ar,ad,ab=load(PARENT/'propmesh-rim-review'/'axial.glb')
assert sha(br)==BASE_SHA and sha(ar)==AXIAL_SHA
for field in ('materials','images','textures','samplers'):assert bd[field]==ad[field]
for field in ('COLOR_0','TEXCOORD_0','indices'):assert np.array_equal(read(bd,bb,field),read(ad,ab,field))
assert all(digest_image(bd,bb,i)==digest_image(ad,ab,i) for i in range(len(ad['images'])))
m=generate_earthenware_jar(seed=42,segments=160); ch0,uv,ta0,src,_length=_surface_chart(m,160); n=m.vertex_count; f=m.faces.astype(np.int64)
assert n==39682 and len(src)==40252 and len(f)==79360
assert np.array_equal(read(bd,bb,'POSITION'),ch0.vertices) and np.array_equal(read(bd,bb,'NORMAL'),ch0.normals)
assert np.array_equal(read(bd,bb,'TANGENT'),ta0) and np.array_equal(read(bd,bb,'TEXCOORD_0'),uv)
assert np.array_equal(read(bd,bb,'indices').reshape(-1,3),ch0.faces)
cf=ch0.faces.astype(np.int64)
old=read(ad,ab,'POSITION')[:n].copy();oldn=read(ad,ab,'NORMAL');oldt=read(ad,ab,'TANGENT')
assert np.array_equal(old[src],read(ad,ab,'POSITION'));assert np.array_equal(old[:,[0,2]],m.vertices[:,[0,2]])
oldmesh=replace(m,vertices=old,normals=_compute_smooth_normals(old,m.faces),dimensions_m=tuple(float(x) for x in np.ptp(old,axis=0)))
oc,_,ot,os,_=_surface_chart(oldmesh,160)
assert np.array_equal(oc.normals,oldn) and np.array_equal(ot,oldt) and np.array_equal(os,src) and np.array_equal(oc.faces,ch0.faces)

# The only position transform, exactly as declared in PLAN.md.
v=old.astype(np.float64);y=v[:,1];r=np.hypot(v[:,0],v[:,2]);t=np.clip(y/.105,0.,1.);D=.0105*(1-t*t*(3-2*t))
new=v.copy(); rr=r-D*np.minimum(1,r/.025);nz=r>0
new[nz,0]*=rr[nz]/r[nz];new[nz,2]*=rr[nz]/r[nz];new=new.astype(np.float32)
assert np.array_equal(new[:,1],old[:,1]);assert np.array_equal(new[y>=.105],old[y>=.105]);assert np.all(rr>=0)
assert np.min(r[(r>0)&(y<.105)])>.025
assert np.array_equal(new[-2:],old[-2:]);assert np.isfinite(new).all()
newmesh=replace(m,vertices=new,normals=_compute_smooth_normals(new,m.faces),dimensions_m=tuple(float(x) for x in np.ptp(new,axis=0)))
ch,_,tan,src2,_=_surface_chart(newmesh,160)
assert np.array_equal(src2,src) and np.array_equal(ch.faces,ch0.faces)
# Cap chart: material UV stays frozen; recompute actual dP/du/dv with
# triangle-area weighting. No change in any upper chart tangent algorithm.
cap_mask=(f>=n-2).any(axis=1);capf=cf[cap_mask];du,dv,_=derivatives(ch.vertices,capf,uv)
capv=ch.vertices[capf].astype(np.float64);w=np.linalg.norm(np.cross(capv[:,1]-capv[:,0],capv[:,2]-capv[:,0]),axis=1)
au=np.zeros((len(src),3),np.float64);av=np.zeros_like(au)
for k in range(3):np.add.at(au,capf[:,k],du*w[:,None]);np.add.at(av,capf[:,k],dv*w[:,None])
ids=np.unique(capf);norm=ch.normals[ids].astype(np.float64);tv=au[ids]-norm*np.einsum('ij,ij->i',au[ids],norm)[:,None];tv/=np.linalg.norm(tv,axis=1,keepdims=True)
hand=np.where(np.einsum('ij,ij->i',np.cross(norm,tv),av[ids])<0,-1.,1.);tan[ids]=np.c_[tv,hand].astype(np.float32)
for k in (n-2,n-1):
 matching=ids[src[ids]==k];assert len(matching)==1;tan[k]=tan[matching[0]]
upper=old[src,1]>=old[:,1].max()/2
assert np.array_equal(ch.vertices[upper],read(ad,ab,'POSITION')[upper]);assert np.array_equal(ch.normals[upper],oldn[upper]);assert np.array_equal(tan[upper],oldt[upper])

oldcr,olda,oldvol,oldcent=mesh_geom(old,f);cr,a,newvol,cent=mesh_geom(new,f)
cos=np.einsum('ij,ij->i',oldcr,cr)/(np.linalg.norm(oldcr,axis=1)*np.linalg.norm(cr,axis=1))
assert a.min()>0 and cos.min()>0 and .00035<newvol<.0012
edges=np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]);un,inv,ct=np.unique(np.sort(edges,axis=1),axis=0,return_inverse=True,return_counts=True)
bal=np.bincount(inv,weights=np.where(edges[:,0]<edges[:,1],1.,-1.));assert np.all(ct==2) and not np.any(bal) and n-len(un)+len(f)==2
base=new[:160][:,[0,2]].astype(np.float64);base0=old[:160][:,[0,2]].astype(np.float64)
assert np.all(new[:160,1]==0) and new[:,1].min()==0
cross=np.cross(np.c_[base,np.zeros(160)],np.c_[np.roll(base,-1,axis=0),np.zeros(160)])[:,2]
assert np.all(cross>0)
ring_margin=np.min((np.roll(base,-1,axis=0)[:,0]-base[:,0])*(cent[2]-base[:,1])-(np.roll(base,-1,axis=0)[:,1]-base[:,1])*(cent[0]-base[:,0]))
assert ring_margin>0
# Common source ring y levels: compare actual angular radial separation and
# same material correspondence, including axial top where no change occurs.
yo=np.unique(np.r_[np.linspace(0,.225,105),_PROFILE[:,0]])
yi=np.unique(np.r_[np.linspace(.008,.225,100),_PROFILE[(_PROFILE[:,0]>.008)&(_PROFILE[:,0]<.225),0]])[::-1]
assert len(yo)+18+len(yi)==(n-2)//160
pairs=[]
for yy in np.intersect1d(yo,yi):
 a0=int(np.where(yo==yy)[0][0]);b0=len(yo)+18+int(np.where(yi==yy)[0][0]);pairs.append((a0,b0,float(yy)))
rad0=[];rad1=[];eu0=[];eu1=[]
for i,j,yy in pairs:
 oa=old[i*160:(i+1)*160].astype(np.float64);ob=old[j*160:(j+1)*160].astype(np.float64);na=new[i*160:(i+1)*160].astype(np.float64);nb=new[j*160:(j+1)*160].astype(np.float64)
 moved=(oa[:,1]<.105)|(ob[:,1]<.105)
 # Lower actual-y correspondence is exact. Axial history may vary y
 # between paired upper points by ~1um; those points are unchanged.
 assert np.array_equal(oa[moved,1],ob[moved,1])
 assert np.array_equal(na[~moved],oa[~moved]) and np.array_equal(nb[~moved],ob[~moved])
 rad0.extend(np.hypot(oa[:,0],oa[:,2])-np.hypot(ob[:,0],ob[:,2]));rad1.extend(np.hypot(na[:,0],na[:,2])-np.hypot(nb[:,0],nb[:,2]));eu0.extend(np.linalg.norm(oa[:,[0,2]]-ob[:,[0,2]],axis=1));eu1.extend(np.linalg.norm(na[:,[0,2]]-nb[:,[0,2]],axis=1))
rad0=np.array(rad0);rad1=np.array(rad1);eu0=np.array(eu0);eu1=np.array(eu1)
assert rad1.min()>0 and np.max(np.abs(rad1-rad0))<=3e-8
bq0=quality_basis(oc.vertices,cf,uv,oldn,oldt);bq1=quality_basis(ch.vertices,cf,uv,ch.normals,tan)
# Hold a failed candidate without adding another shape. A strict tangent
# gate is a diagnostic criterion, not a claim of measured clay optics.
pass_basis=(bq1['min_tangent_cos']>=.995 and bq1['nonpositive_handedness']==0 and max(bq1['max_normal_unit_error'],bq1['max_tangent_unit_error'],bq1['max_normal_tangent_dot'])<=3e-7)

# Exact binary rewrite of only position/normal/tangent. No glTF exporter
# regeneration of materials, textures, UV, colors, or connectivity.
doc=json.loads(json.dumps(ad));payload=bytearray(ab);ranges=[]
for attr,a0 in [('POSITION',ch.vertices),('NORMAL',ch.normals),('TANGENT',tan)]:
 orig,i,off,nb=accessor(doc,payload,attr);newb=np.ascontiguousarray(a0,dtype='<f4').tobytes();assert len(newb)==nb
 del orig;payload[off:off+nb]=newb;ranges.append((off,off+nb))
 ac=doc['accessors'][i]
 if 'min' in ac:ac['min']=np.min(a0,axis=0).tolist()
 if 'max' in ac:ac['max']=np.max(a0,axis=0).tolist()
for attr in ('COLOR_0','TEXCOORD_0','indices'):assert np.array_equal(read(doc,payload,attr),read(ad,ab,attr))
for field in ('materials','textures','images','samplers'):assert doc[field]==ad[field]
for i in range(len(doc['images'])):assert digest_image(doc,payload,i)==digest_image(ad,ab,i)
prev=0
for s,e in sorted(ranges):assert payload[prev:s]==ab[prev:s];prev=e
assert payload[prev:]==ab[prev:]
bin_blob=_pad4(bytes(payload),b'\0');js=_pad4(json.dumps(doc,separators=(',',':'),allow_nan=False).encode(),b' ')
raw=struct.pack('<4sII',b'glTF',2,12+8+len(js)+8+len(bin_blob))+struct.pack('<II',len(js),0x4e4f534a)+js+struct.pack('<II',len(bin_blob),0x004e4942)+bin_blob
cand=OUT/'lower.glb';assert not cand.exists();cand.write_bytes(raw)
rraw,rd,rb=load(cand);assert rraw==raw
for a0,vv in [('POSITION',ch.vertices),('NORMAL',ch.normals),('TANGENT',tan),('TEXCOORD_0',uv)]:assert np.array_equal(read(rd,rb,a0),vv)
assert np.array_equal(read(rd,rb,'indices').reshape(-1,3),cf)
# Profile sample actual generated rings (not photo-derived knots).
profile=[]
for frac in [.02,.05,.10,.20,.30,.40,.50,.60,.70,.80,.90,.95]:
 i=int(np.argmin(np.abs(yo-frac*old[:,1].max())));p=old[i*160:(i+1)*160];q=new[i*160:(i+1)*160]
 profile.append({'fraction':frac,'nom_y_m':float(yo[i]),'old_width_x_mm':float(np.ptp(p[:,0])*1000),'new_width_x_mm':float(np.ptp(q[:,0])*1000)})
ev={'status':'GEOMETRY_NUMERICAL_PENDING_FINITE_AUDIT' if pass_basis else 'HOLD_TANGENT_BASIS', 'source_sha256':SOURCE_HASHES,'base_sha256':BASE_SHA,'input_axial_sha256':AXIAL_SHA,'output_sha256':sha(rraw),'output_file_bytes':len(rraw),
    'welded_vertices':n,'chart_vertices':len(src),'triangles':len(f),'edges':len(un),'edge_incidence_two':True,'oriented_edge_balance':True,'euler':2,
    'world_map':{'amplitude_m':.0105,'cutoff_y_m':.105,'radial_inner_transition_m':.025,'theoretical_radial_monotonic_derivative_min':.58,'upper_source_y_min':float(old[:,1].max()/2),'upper_chart_count':int(upper.sum()),'upper_position_normal_tangent_exact':True},
    'old_bbox_m':[old.min(0).tolist(),old.max(0).tolist()],'new_bbox_m':[new.min(0).tolist(),new.max(0).tolist()], 'max_displacement_m':float(np.linalg.norm(new.astype(np.float64)-v,axis=1).max()), 'changed_source_vertices':int(np.count_nonzero(np.any(new!=old,axis=1))),
    'ground_cap_min_radial_cross_m2':float(cross.min()),'ground_cap_area_m2_before_after':[float(np.sum(base0[:,0]*np.roll(base0,-1,axis=0)[:,1]-base0[:,1]*np.roll(base0,-1,axis=0)[:,0])/2),float(cross.sum()/2)],'volume_m3_before_after':[oldvol,newvol],'volume_centroid_before_after_m':[oldcent.tolist(),cent.tolist()],'signed_projected_centroid_inside_all_support_edges_min_cross_m2':float(ring_margin),'face_area_min_m2_before_after':[float(olda.min()),float(a.min())],'min_face_normal_cos':float(cos.min()),
    'paired_ring_levels_count':len(pairs),'paired_ring_points_count':len(rad0),'paired_radial_m_before_range':[float(rad0.min()),float(rad0.max())],'paired_radial_m_after_range':[float(rad1.min()),float(rad1.max())],'paired_radial_max_change_m':float(np.max(np.abs(rad1-rad0))),'paired_euclidean_m_before_range':[float(eu0.min()),float(eu0.max())],'paired_euclidean_m_after_range':[float(eu1.min()),float(eu1.max())],'paired_euclidean_max_change_m':float(np.max(np.abs(eu1-eu0))),
    'old_basis':bq0,'new_basis':bq1,'basis_gate_pass':bool(pass_basis),'all_non_position_normal_tangent_binary_bytes_exact':True,'full_index_uv_color_material_image_exact':True,'frozen_uv_material_scale_changes_with_shape':True,'source_profile_samples':profile,
    'embedded_image_sha256':[digest_image(rd,rb,i) for i in range(len(rd['images']))], 'outer_ring_count':len(yo),'lip_ring_count':18,'inner_ring_count':len(yi),'elapsed_build_s':time.perf_counter()-START,'finite_surface_audit':'PENDING; continuous radial injectivity does not prove piecewise triangle nonintersection','rendered':False,'main_changed':False}
(OUT/'build-evidence.json').write_text(json.dumps(ev,indent=2,allow_nan=False)+'\n')
print(json.dumps(ev,indent=2,allow_nan=False))
