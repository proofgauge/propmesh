import argparse,sys
from pathlib import Path
import bpy
from mathutils import Vector
parser=argparse.ArgumentParser(description='Fixed research-only rim comparison render')
parser.add_argument('--output',type=Path,required=True)
args=parser.parse_args(sys.argv[sys.argv.index('--')+1:]);out=args.output.resolve()
assert all((out/(name+'.glb')).is_file() for name in ('base','axial','radial'))
fixed=None
for label in ('base','axial','radial'):
 bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene
 bpy.ops.import_scene.gltf(filepath=str(out/(label+'.glb')))
 objects=[o for o in sc.objects if o.type=='MESH'];assert len(objects)==1
 points=[o.matrix_world@Vector(b) for o in objects for b in o.bound_box]
 mi=Vector(tuple(min(q[i] for q in points) for i in range(3)));ma=Vector(tuple(max(q[i] for q in points) for i in range(3)))
 if fixed is None:fixed=((mi+ma)*.5,max(ma-mi),ma.z)
 target,sz,top=fixed
 bpy.ops.mesh.primitive_plane_add(size=20*sz,location=(0,0,0));ground=bpy.context.object
 mat=bpy.data.materials.new('Ground');mat.use_nodes=True;mat.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.25,.24,.22,1);ground.data.materials.append(mat)
 bpy.ops.object.camera_add();cam=bpy.context.object;cam.data.clip_start=.001;sc.camera=cam
 def area(name,of,energy,size):
  d=bpy.data.lights.new(name,'AREA');d.energy=energy*sz*sz;d.shape='DISK';d.size=size*sz
  o=bpy.data.objects.new(name,d);sc.collection.objects.link(o);o.location=target+Vector(of)*sz;o.rotation_euler=(target-o.location).to_track_quat('-Z','Y').to_euler()
 area('Key',(-1.2,-1.6,2.1),105,.95);area('Fill',(1.45,-.5,1.1),30,1.2)
 sc.world=bpy.data.worlds.new('Studio');sc.world.use_nodes=True;sc.world.node_tree.nodes['Background'].inputs[0].default_value=(.22,.22,.22,1);sc.world.node_tree.nodes['Background'].inputs[1].default_value=.22
 sc.render.engine='CYCLES';sc.cycles.device='CPU';sc.cycles.samples=16;sc.cycles.use_denoising=False;sc.cycles.seed=17;sc.render.threads_mode='FIXED';sc.render.threads=2
 sc.render.image_settings.file_format='PNG';sc.view_settings.view_transform='AgX'
 cam.data.type='ORTHO';cam.data.ortho_scale=1.36*sz;cam.location=target+Vector((0.,-3.2,.15))*sz;cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
 sc.render.resolution_x=640;sc.render.resolution_y=640;sc.render.resolution_percentage=100;sc.render.filepath=str(out/(label+'-full.png'));bpy.ops.render.render(write_still=True)
 focus=Vector((0.,0.,top-.026));cam.data.ortho_scale=.142;cam.location=focus+Vector((-.40,-1,.33))*.45;cam.rotation_euler=(focus-cam.location).to_track_quat('-Z','Y').to_euler()
 sc.render.filepath=str(out/(label+'-rim.png'));bpy.ops.render.render(write_still=True)
 print('Rendered',label,tuple(mi),tuple(ma),flush=True)
