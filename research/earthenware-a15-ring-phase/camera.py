from pathlib import Path
import bpy, numpy as np,hashlib,struct,json,sys
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
OUT=Path(__file__).resolve().parent;ROOT=OUT.parent;sys.path.insert(0,str(OUT))
from pngcheck import units
FSH=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert FSH(OUT/'PLAN.md')=='edfc0e9293091421813826722fcca620c6e48757688838bc951ef4491a3e228c'
BASE=ROOT/'propmesh-rim-review/base.glb';BEST=ROOT/'propmesh-shoulder-private-20261225/shoulder.glb';OLD=BEST.parent/'camera.json'
assert FSH(BASE)=='59e72614bbba5702679280845525869614bb5cd48eb61b23468e048b21293814' and FSH(BEST)=='1ce63031ec96d459b773bd6fb6964687f61707536069a204ca0fb2f3a3eb32ed' and FSH(OLD)=='2f548d0a8cbbad8b9053827d894179b5433e66c589bfec7e7a287ac944bb26b8'
assert not (OUT/'camera-evidence.json').exists()
def load(p):
 bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(p));objs=[o for o in bpy.context.scene.objects if o.type=='MESH'];assert len(objs)==1;return objs[0]
o=load(BASE);pts=[o.matrix_world@Vector(b) for b in o.bound_box];mi=Vector(tuple(min(q[i] for q in pts) for i in range(3)));ma=Vector(tuple(max(q[i] for q in pts) for i in range(3)));target=(mi+ma)*.5;sz=max(ma-mi)
old=json.loads(OLD.read_text());assert [list(mi),list(ma)]==old['base_bounds']
o=load(BEST);actual=np.array([o.matrix_world@v.co for v in o.data.vertices],np.float32);raw=BEST.read_bytes();n=struct.unpack_from('<I',raw,12)[0];d=json.loads(raw[20:20+n]);b=raw[28+n:];i=d['meshes'][0]['primitives'][0]['attributes']['POSITION'];a=d['accessors'][i];v=d['bufferViews'][a['bufferView']];P=np.frombuffer(b,'<f4',offset=a.get('byteOffset',0)+v.get('byteOffset',0),count=a['count']*3).reshape(-1,3);pred=P[:,[0,2,1]].copy();pred[:,1]*=-1;assert np.array_equal(np.unique(actual,axis=0),np.unique(pred,axis=0))
sc=bpy.context.scene;records={}
for s in (1,-1):
 bpy.ops.object.camera_add();cam=bpy.context.object;cam.data.clip_start=.001;sc.camera=cam;cam.data.type='ORTHO';cam.data.ortho_scale=1.36*sz;cam.location=target+Vector((0.,-s*3.2,.15))*sz;cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();sc.render.resolution_x=320;sc.render.resolution_y=320;sc.render.resolution_percentage=100;bpy.context.view_layer.update()
 M=np.array(cam.matrix_world.normalized().inverted(),float);prev=old['cameras'][str(s)];assert np.array_equal(M,np.asarray(prev['view_matrix'])) and np.array_equal(np.array(cam.matrix_world,float),np.asarray(prev['camera_world'])) and cam.data.ortho_scale==prev['ortho_scale']
 pts=actual[::max(1,len(actual)//200)];calc=(pts.astype(float)@M[:2,:3].T+M[:2,3])/cam.data.ortho_scale+.5;truth=np.array([list(world_to_camera_view(sc,cam,Vector(v)))[:2] for v in pts]);err=float(np.max(abs(calc-truth)));assert err<1e-6
 # independent signed axis and bad reflected/scaled camera comparator negative
 z=np.array(cam.matrix_world,float)[:3,3];e=np.array([list(world_to_camera_view(sc,cam,Vector(t)))[:2] for t in ((0,0,0),(.001,0,0),(0,0,.001))]);assert np.sign(e[1,0]-e[0,0])==s and e[2,1]>e[0,1]
 wrong=M.copy();wrong[0]*=-1;wrong2=M.copy();wrong2[:2]*=.5
 def cmp(q):return np.max(abs((pts.astype(float)@q[:2,:3].T+q[:2,3])/cam.data.ortho_scale+.5-truth))<1e-6
 assert not cmp(wrong) and not cmp(wrong2)
 records[str(s)]={'view_matrix':M.tolist(),'world_to_camera_max_error':err,'axis_px_delta':((e[1:]-e[0])*320).tolist(),'signed_scale_negative_rejected':True}
u=units((BEST.parent/'shoulder-+1.png').read_bytes());(OUT/'camera-evidence.json').write_text(json.dumps({'pass_all':True,'source_sha256':FSH(Path(__file__)),'pngcheck_sha256':FSH(OUT/'pngcheck.py'),'best_source_sha256':FSH(BEST),'matched_camera_SHA256':FSH(OLD),'records':records,'png_comparator_synthetic':u},indent=2));print('CAMERA_PREFLIGHT_PASS')
