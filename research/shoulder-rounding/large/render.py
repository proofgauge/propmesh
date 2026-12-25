from pathlib import Path
import sys,json,time,hashlib
import bpy
from mathutils import Vector
out=Path(__file__).resolve().parent
argv=sys.argv[sys.argv.index('--')+1:]
assert len(argv)==2
files={'lower':Path(argv[0]),'shoulder':Path(argv[1])}
base=out.parent.parent/'propmesh-rim-review/base.glb'
def bounds(path):
 bpy.ops.wm.read_factory_settings(use_empty=True)
 bpy.ops.import_scene.gltf(filepath=str(path))
 objs=[o for o in bpy.context.scene.objects if o.type=='MESH'];assert len(objs)==1
 points=[o.matrix_world@Vector(b) for o in objs for b in o.bound_box]
 mi=Vector(tuple(min(q[i] for q in points) for i in range(3)));ma=Vector(tuple(max(q[i] for q in points) for i in range(3)));return mi,ma
mi,ma=bounds(base);target=(mi+ma)*.5;sz=max(ma-mi)
start=time.monotonic();evidence={'bounds_frozen_from_base':[list(mi),list(ma)],'ortho_scale':1.36*sz,'inputs':{k:hashlib.sha256(v.read_bytes()).hexdigest() for k,v in files.items()},'renders':[]}
for sign in (1,-1):
 for label,path in files.items():
  bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene
  bpy.ops.import_scene.gltf(filepath=str(path))
  assert len([o for o in sc.objects if o.type=='MESH'])==1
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
  sc.render.image_settings.file_format='PNG';sc.view_settings.view_transform='AgX';sc.render.resolution_x=640;sc.render.resolution_y=640;sc.render.resolution_percentage=100
  p=out/f'{label}-{sign:+d}.png';sc.render.filepath=str(p);t=time.monotonic();assert t-start<150
  bpy.ops.render.render(write_still=True);evidence['renders'].append(dict(file=p.name,seconds=time.monotonic()-t,sha256=hashlib.sha256(p.read_bytes()).hexdigest()))
  evidence['wall_s']=time.monotonic()-start;(out/'evidence.json').write_text(json.dumps(evidence,indent=2))
