from pathlib import Path
import argparse,sys,json,struct,hashlib
from dataclasses import replace
import numpy as np
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'src'))
from propmesh.earthenware import generate_earthenware_jar
from propmesh.earthenware_pbr import _surface_chart
from propmesh.generator import _compute_smooth_normals
from propmesh.exporter import _pad4
from propmesh.earthenware_weathering import mesh_to_earthenware_weathered_glb
parser=argparse.ArgumentParser(description='Research-only fixed seed rim comparison; no production export changes')
parser.add_argument('--output',type=Path,required=True)
args=parser.parse_args();out=args.output.resolve();out.mkdir(parents=True,exist_ok=False)
raw=mesh_to_earthenware_weathered_glb(seed=42,segments=160,resolution=1024)
assert hashlib.sha256(raw).hexdigest()=='59e72614bbba5702679280845525869614bb5cd48eb61b23468e048b21293814'
js,kind=struct.unpack_from('<II',raw,12);assert kind==0x4e4f534a
doc0=json.loads(raw[20:20+js]);n,kind=struct.unpack_from('<II',raw,20+js);assert kind==0x004e4942
bin0=raw[28+js:28+js+n]
p0=doc0['meshes'][0]['primitives'][0];attrs=p0['attributes']
def rd(doc,bin,i,dtype,dim):
 a=doc['accessors'][i];v=doc['bufferViews'][a['bufferView']]
 return np.frombuffer(bin,dtype=dtype,count=a['count']*dim,offset=v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,dim)
m=generate_earthenware_jar(seed=42,segments=160)
origchart,uv,tang,src,length=_surface_chart(m,160)
assert np.array_equal(rd(doc0,bin0,attrs['POSITION'],'<f4',3),origchart.vertices)
assert np.array_equal(rd(doc0,bin0,attrs['NORMAL'],'<f4',3),origchart.normals)
assert np.array_equal(rd(doc0,bin0,attrs['TEXCOORD_0'],'<f4',2),uv)
(out/'base.glb').write_bytes(raw)
v=m.vertices.astype(np.float64);x,y,z=v.T;theta=np.arctan2(z,x);r=np.hypot(x,z)
t=np.clip((y-.185)/.047,0.,1.);ease=t*t*(3-2*t)
assert np.min(r[ease>0])>.020
outdata={'base_sha256':hashlib.sha256(raw).hexdigest(),'vertices':len(v),'faces':len(m.faces),'seed':42,'methods':{}}
for name in ['axial','radial']:
 q=v.copy()
 if name=='axial':
  dy=ease*(.0012*np.sin(theta+.9)+.0007*np.sin(3*theta-.3)+.0004*np.sin(5*theta+.8))
  q[:,1]+=dy
 else:
  dr=ease*(.0015*np.cos(2*theta-.5)+.0007*np.sin(3*theta+.4)+.0004*np.sin(5*theta-1.1))
  q[:,0]+=dr*np.cos(theta);q[:,2]+=dr*np.sin(theta)
 assert np.array_equal(q[ease==0],v[ease==0])
 q=q.astype(np.float32)
 # Verify oriented face normals preserve direction and support plane.
 f=m.faces.astype(np.int64)
 old_face=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]])
 new_face=np.cross(q[f[:,1]]-q[f[:,0]],q[f[:,2]]-q[f[:,0]])
 assert np.isfinite(q).all() and np.linalg.norm(new_face,axis=1).min()>0
 nd=np.sum(old_face*new_face,axis=1)/(np.linalg.norm(old_face,axis=1)*np.linalg.norm(new_face,axis=1))
 assert nd.min()>0 and q[:,1].min()==0
 n0=np.einsum('ij,ij->i',v[f[:,0]],old_face).sum()/6
 n1=np.einsum('ij,ij->i',q[f[:,0]],new_face).sum()/6
 assert .00035<n1<.0012
 new=replace(m,vertices=q,normals=_compute_smooth_normals(q,m.faces),dimensions_m=tuple(float(z) for z in np.ptp(q,axis=0)))
 chart,new_uv,ta,new_src,_length=_surface_chart(new,160)
 assert np.array_equal(src,new_src) and np.array_equal(chart.faces,origchart.faces)
 doc=json.loads(json.dumps(doc0));payload=bytearray(bin0)
 def wr(attr,a):
  ac=doc['accessors'][attrs[attr]];b=doc['bufferViews'][ac['bufferView']]
  off=b.get('byteOffset',0)+ac.get('byteOffset',0)
  data=np.ascontiguousarray(a,dtype='<f4').tobytes()
  assert len(data)==b['byteLength']
  payload[off:off+len(data)]=data
  if 'min' in ac:ac['min']=np.min(a,axis=0).tolist()
  if 'max' in ac:ac['max']=np.max(a,axis=0).tolist()
 wr('POSITION',chart.vertices);wr('NORMAL',chart.normals);wr('TANGENT',ta)
 assert np.array_equal(rd(doc,payload,attrs['TEXCOORD_0'],'<f4',2),uv)
 # No change to material attributes or embedded textures.
 for image in doc0['images']:
  view=doc0['bufferViews'][image['bufferView']];off=view['byteOffset'];sz=view['byteLength']
  assert payload[off:off+sz]==bin0[off:off+sz]
 bb=_pad4(bytes(payload),b'\0');jb=_pad4(json.dumps(doc,separators=(',',':'),allow_nan=False).encode(),b' ')
 buf=struct.pack('<4sII',b'glTF',2,12+8+len(jb)+8+len(bb))+struct.pack('<II',len(jb),0x4e4f534a)+jb+struct.pack('<II',len(bb),0x004e4942)+bb
 (out/(name+'.glb')).write_bytes(buf)
 outdata['methods'][name]={'sha256':hashlib.sha256(buf).hexdigest(),'max_displacement_m':float(np.linalg.norm(q-v,axis=1).max()),'untouched_vertices':int(np.count_nonzero(np.all(q==v,axis=1))),'min_face_normal_cos':float(nd.min()),'signed_volume_before_after':[float(n0),float(n1)],'uv_and_texture_bytes_equal':True,'full_finite_intersection_not_yet_claimed':True}
(out/'evidence.json').write_text(json.dumps(outdata,indent=2))
print(json.dumps(outdata,indent=2))
