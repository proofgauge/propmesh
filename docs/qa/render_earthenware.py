from pathlib import Path
import bpy
from mathutils import Vector
out=Path(__file__).resolve().parent
for label,offset in [('front',(0.10,-2.45,.48)),('oblique',(1.50,-2.3,1.65))]:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene
    bpy.ops.import_scene.gltf(filepath=str(out/'earthenware-jar-surface.glb'))
    objects=[o for o in sc.objects if o.type=='MESH']
    assert len(objects)==1
    points=[o.matrix_world@Vector(b) for o in objects for b in o.bound_box]
    mi=Vector(tuple(min(q[i] for q in points) for i in range(3)));ma=Vector(tuple(max(q[i] for q in points) for i in range(3)))
    target=(mi+ma)*.5;sz=max(ma-mi)
    bpy.ops.mesh.primitive_plane_add(size=20*sz,location=(0,0,0))
    ground=bpy.context.object;mat=bpy.data.materials.new('Neutral ground');mat.diffuse_color=(.25,.24,.22,1);ground.data.materials.append(mat)
    bpy.ops.object.camera_add(location=target+Vector(offset)*sz)
    cam=bpy.context.object;cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.lens=60;sc.camera=cam
    def area(name,of,energy,size):
        d=bpy.data.lights.new(name,'AREA');d.energy=energy*sz*sz;d.shape='DISK';d.size=size*sz
        o=bpy.data.objects.new(name,d);sc.collection.objects.link(o);o.location=target+Vector(of)*sz;o.rotation_euler=(target-o.location).to_track_quat('-Z','Y').to_euler()
    area('Key',(-1.2,-1.6,2.1),105,.95);area('Fill',(1.45,-.5,1.1),30,1.2)
    sc.world=bpy.data.worlds.new('Studio');sc.world.use_nodes=True;sc.world.node_tree.nodes['Background'].inputs[0].default_value=(.22,.22,.22,1);sc.world.node_tree.nodes['Background'].inputs[1].default_value=.22
    sc.render.engine='CYCLES';sc.cycles.device='CPU';sc.cycles.samples=24;sc.cycles.use_denoising=False;sc.cycles.seed=17;sc.render.threads_mode='FIXED';sc.render.threads=2
    sc.render.resolution_x=640;sc.render.resolution_y=640;sc.render.resolution_percentage=100
    sc.render.image_settings.file_format='PNG';sc.render.filepath=str(out/('earthenware-'+label+'.png'))
    bpy.ops.render.render(write_still=True)
    print('Rendered',label,tuple(mi),tuple(ma),flush=True)
