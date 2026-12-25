"""Capture actual camera without rendering, frozen old setup."""
from pathlib import Path
import bpy,numpy as np,hashlib,struct,json
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
out=Path(__file__).resolve().parent;root=out.parent
base=root/'propmesh-rim-review/base.glb';src=root/'propmesh-earthenware-lower-form-research/lower.glb'
assert hashlib.sha256(base.read_bytes()).hexdigest()=='59e72614bbba5702679280845525869614bb5cd48eb61b23468e048b21293814';assert hashlib.sha256(src.read_bytes()).hexdigest()=='58c339c8c5283220029fd8f1a329e20f4b60009d58a708816e803318c61e4114'
def load(p):
 bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(p));objs=[o for o in bpy.context.scene.objects if o.type=='MESH'];assert len(objs)==1;return objs[0]
o=load(base);pts=[o.matrix_world@Vector(b) for b in o.bound_box];mi=Vector(tuple(min(q[i] for q in pts) for i in range(3)));ma=Vector(tuple(max(q[i] for q in pts) for i in range(3)));target=(mi+ma)*.5;sz=max(ma-mi)
old=json.loads((root/'propmesh-lower-compare-private-20261225/evidence.json').read_text());assert [list(mi),list(ma)]==old['bounds_frozen_from_base'] and 1.36*sz==old['ortho_scale']
o=load(src);actual=np.array([o.matrix_world@v.co for v in o.data.vertices],np.float32);raw=src.read_bytes();n=struct.unpack_from('<I',raw,12)[0];d=json.loads(raw[20:20+n]);b=raw[28+n:];i=d['meshes'][0]['primitives'][0]['attributes']['POSITION'];a=d['accessors'][i];v=d['bufferViews'][a['bufferView']];P=np.frombuffer(b,'<f4',offset=a.get('byteOffset',0)+v.get('byteOffset',0),count=a['count']*3).reshape(-1,3);pred=P[:,[0,2,1]].copy();pred[:,1]*=-1;assert np.array_equal(np.unique(actual,axis=0),np.unique(pred,axis=0))
sc=bpy.context.scene;records={}
for s in (1,-1):
 bpy.ops.object.camera_add();cam=bpy.context.object;cam.data.clip_start=.001;sc.camera=cam;cam.data.type='ORTHO';cam.data.ortho_scale=1.36*sz;cam.location=target+Vector((0.,-s*3.2,.15))*sz;cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();sc.render.resolution_x=320;sc.render.resolution_y=320;sc.render.resolution_percentage=100;bpy.context.view_layer.update();M=np.array(cam.matrix_world.normalized().inverted(),float);assert np.isfinite(M).all();pts=actual[::max(1,len(actual)//200)];calc=(pts.astype(float)@M[:2,:3].T+M[:2,3])/cam.data.ortho_scale+.5;truth=np.array([list(world_to_camera_view(sc,cam,Vector(v)))[:2] for v in pts]);err=float(np.max(abs(calc-truth)));assert err<1e-6;records[str(s)]={'view_matrix':M.tolist(),'camera_world':np.array(cam.matrix_world,float).tolist(),'ortho_scale':float(cam.data.ortho_scale),'world_to_camera_maxerror':err}
report={'input_sha256':hashlib.sha256(raw).hexdigest(),'base_bounds':[list(mi),list(ma)],'source_vertex_mapping_exact':True,'cameras':records};(out/'camera.json').write_text(json.dumps(report,indent=2,allow_nan=False));print(json.dumps(report,indent=2),flush=True)
