from pathlib import Path
import math, bpy
from mathutils import Vector
out=Path(__file__).resolve().parent
for p in ('vending-kiosk','torii-lantern'):
 for kind in ('legacy','surface'):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene
    bpy.ops.import_scene.gltf(filepath=str(out/(p+'-'+kind+'.glb')))
    objects=[o for o in sc.objects if o.type=='MESH']
    assert objects
    points=[o.matrix_world@Vector(b) for o in objects for b in o.bound_box]
    mi=Vector(tuple(min(q[i] for q in points) for i in range(3)))
    ma=Vector(tuple(max(q[i] for q in points) for i in range(3)))
    target=(mi+ma)*.5;sz=max(ma-mi)
    print('Imported',p,kind,len(objects),tuple(mi),tuple(ma),len(bpy.data.materials),flush=True)
    bpy.ops.mesh.primitive_plane_add(size=20*sz,location=(0,0,-.012*sz))
    ground=bpy.context.object;mat=bpy.data.materials.new('Studio ground');mat.diffuse_color=(.10,.10,.115,1);ground.data.materials.append(mat)
    bpy.ops.object.camera_add(location=target+Vector((1.45,-2.6,1.05))*sz)
    cam=bpy.context.object;cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.lens=47;sc.camera=cam
    def area(name,offset,energy,size):
        data=bpy.data.lights.new(name,'AREA');data.energy=energy*sz*sz;data.shape='DISK';data.size=size*sz
        ob=bpy.data.objects.new(name,data);sc.collection.objects.link(ob);ob.location=target+Vector(offset)*sz;ob.rotation_euler=(target-ob.location).to_track_quat('-Z','Y').to_euler()
    area('Key',(0.4,-1.1,1.65),120,.85); area('Fill',(-1.3,-.3,.6),36,1.1)
    sc.world=bpy.data.worlds.new('Studio world');sc.world.use_nodes=True;sc.world.node_tree.nodes['Background'].inputs[0].default_value=(.11,.12,.15,1);sc.world.node_tree.nodes['Background'].inputs[1].default_value=.18
    sc.render.engine='CYCLES';sc.cycles.device='CPU';sc.cycles.samples=16;sc.cycles.use_denoising=False;sc.cycles.seed=17;sc.render.threads_mode='FIXED';sc.render.threads=2
    sc.render.resolution_x=640;sc.render.resolution_y=480;sc.render.resolution_percentage=100
    sc.render.image_settings.file_format='PNG';sc.render.filepath=str(out/(p+'-'+kind+'.png'))
    bpy.ops.render.render(write_still=True)
    print('Rendered',p,kind,flush=True)
