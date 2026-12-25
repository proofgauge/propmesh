from pathlib import Path
import sys,json,time,hashlib
import bpy
from mathutils import Vector
out=Path(__file__).resolve().parent;root=out.parent;sys.path.insert(0,str(out))
from pngcheck import equal
SHA=lambda q:hashlib.sha256(q.read_bytes()).hexdigest()
files={'A':root/'propmesh-shoulder-private-20261225/shoulder.glb','B':out/'phase.glb'}
base=root/'propmesh-rim-review/base.glb';oldcam=json.loads((files['A'].parent/'camera.json').read_text())
assert SHA(files['A'])=='1ce63031ec96d459b773bd6fb6964687f61707536069a204ca0fb2f3a3eb32ed' and SHA(files['B'])==json.loads((out/'build-evidence.json').read_text())['candidate_sha256']
assert json.loads((out/'projection-evidence.json').read_text())['pass_all'] and ('EXACT_PASS '+SHA(files['B'])) in (out/'exact.log').read_text()
def bounds(path):
 bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(path));objs=[o for o in bpy.context.scene.objects if o.type=='MESH'];assert len(objs)==1
 points=[o.matrix_world@Vector(b) for b in objs for b in o.bound_box];mi=Vector(tuple(min(q[i] for q in points) for i in range(3)));ma=Vector(tuple(max(q[i] for q in points) for i in range(3)));return mi,ma
mi,ma=bounds(base);target=(mi+ma)*.5;sz=max(ma-mi);assert [list(mi),list(ma)]==oldcam['base_bounds']
start=time.monotonic();evidence={'source_sha256':SHA(Path(__file__)),'bounds_frozen_from_base':[list(mi),list(ma)],'ortho_scale':1.36*sz,'inputs':{k:SHA(v) for k,v in files.items()},'renders':[]}
assert not (out/'render-evidence.json').exists()
for sign in (1,-1):
 for label,path in files.items():
  bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene
  bpy.ops.import_scene.gltf(filepath=str(path));assert len([o for o in sc.objects if o.type=='MESH'])==1
  bpy.ops.mesh.primitive_plane_add(size=20*sz,location=(0,0,0));ground=bpy.context.object
  mat=bpy.data.materials.new('Ground');mat.use_nodes=True;mat.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.25,.24,.22,1);ground.data.materials.append(mat)
  bpy.ops.object.camera_add();cam=bpy.context.object;cam.data.clip_start=.001;sc.camera=cam
  def area(name,of,energy,size):
   d=bpy.data.lights.new(name,'AREA');d.energy=energy*sz*sz;d.shape='DISK';d.size=size*sz
   o=bpy.data.objects.new(name,d);sc.collection.objects.link(o);o.location=target+Vector((sign*of[0],sign*of[1],of[2]))*sz;o.rotation_euler=(target-o.location).to_track_quat('-Z','Y').to_euler()
  area('Key',(-1.2,-1.6,2.1),105,.95);area('Fill',(1.45,-.5,1.1),30,1.2)
  sc.world=bpy.data.worlds.new('Studio');sc.world.use_nodes=True;sc.world.node_tree.nodes['Background'].inputs[0].default_value=(.22,.22,.22,1);sc.world.node_tree.nodes['Background'].inputs[1].default_value=.22
  cam.data.type='ORTHO';cam.data.ortho_scale=1.36*sz;cam.location=target+Vector((0.,-sign*3.2,.15))*sz;cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
  sc.render.engine='CYCLES';sc.cycles.device='CPU';sc.cycles.samples=16;sc.cycles.use_denoising=False;sc.cycles.seed=17;sc.render.threads_mode='FIXED';sc.render.threads=2
  sc.render.image_settings.file_format='PNG';sc.view_settings.view_transform='AgX';sc.render.resolution_x=320;sc.render.resolution_y=320;sc.render.resolution_percentage=100
  bpy.context.view_layer.update();assert [list(v) for v in cam.matrix_world]==oldcam['cameras'][str(sign)]['camera_world']
  p=out/f'{label}-{sign:+d}.png';assert not p.exists();sc.render.filepath=str(p);t=time.monotonic();assert t-start<100
  bpy.ops.render.render(write_still=True);control=None
  if label=='A':control=equal(p.read_bytes(),(files['A'].parent/f'shoulder-{sign:+d}.png').read_bytes())
  evidence['renders'].append(dict(file=p.name,seconds=time.monotonic()-t,sha256=SHA(p),control_non_time_chunks_IDAT_exact=control))
  evidence['wall_s']=time.monotonic()-start;(out/'render-evidence.json').write_text(json.dumps(evidence,indent=2))
  assert label!='A' or control,'baseline control PNG non-time chunks/IDAT mismatch'
