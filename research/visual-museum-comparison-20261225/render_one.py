"""One practical visual render of saved A17-S material on existing shoulder, soft B light.
No scientific gate reruns; prior HOLDs remain. One PNG only; refuse overwrite.
Args following --: ROOT OUTPUT.png [320 or 640]
"""
from pathlib import Path
import sys, json, time, hashlib
import numpy as np
import bpy
from mathutils import Vector, Matrix

args=sys.argv[sys.argv.index('--')+1:]
root=Path(args[0]).resolve()
out=Path(args[1]).resolve()
size=int(args[2]) if len(args)>2 else 640
assert size in (320,640) and out.parent.is_dir() and not out.exists()
best=root/'propmesh-shoulder-private-20261225'
material=root/'propmesh-intrinsic-state-single-mesh-adapter-private-20261225'
rig=root/'propmesh-light-rig-paired-seed-capture-time-private-20261225'
sys.path.insert(0,str(rig))
from stage_math import stage
asset=best/'shoulder.glb'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(asset)=='1ce63031ec96d459b773bd6fb6964687f61707536069a204ca0fb2f3a3eb32ed'
assert bpy.app.version==(4,3,2)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
bpy.ops.import_scene.gltf(filepath=str(asset))
ob,=[x for x in sc.objects if x.type=='MESH']
me=ob.data; mat0=me.materials[0]
# Reuse previous actual native face assignment only if import order matches.
with np.load(material/'B-actual-arrays.npz',allow_pickle=False) as z:
 p=np.empty(3*len(me.vertices),np.float32);me.vertices.foreach_get('co',p)
 l=np.empty(len(me.loops),np.int32);me.loops.foreach_get('vertex_index',l)
 assert np.array_equal(p.reshape(-1,3),z['P']) and np.array_equal(l,z['L'])
 ids=z['material_index'].copy()
assert ids.shape==(len(me.polygons),) and int((ids==1).sum())==22045
# Existing Blender renderer-only G-channel adapter; original GLB unchanged.
nt=mat0.node_tree
nm,=[n for n in nt.nodes if n.bl_idname=='ShaderNodeNormalMap']
old_link,=list(nm.inputs['Color'].links);im=old_link.from_node
nt.links.remove(old_link)
sep=nt.nodes.new('ShaderNodeSeparateColor');sep.mode='RGB'
sub=nt.nodes.new('ShaderNodeMath');sub.operation='SUBTRACT';sub.inputs[0].default_value=1.0
comb=nt.nodes.new('ShaderNodeCombineColor');comb.mode='RGB'
for a,b in ((im.outputs['Color'],sep.inputs['Color']),(sep.outputs['Red'],comb.inputs['Red']),(sep.outputs['Green'],sub.inputs[1]),(sub.outputs['Value'],comb.inputs['Green']),(sep.outputs['Blue'],comb.inputs['Blue']),(comb.outputs['Color'],nm.inputs['Color'])):
 nt.links.new(a,b)
mat1=mat0.copy();mat1.name='A17-S visual candidate'
for oldname,filename,expected in (('procedural_clay_pigment_ours','candidate-base.png','be87d9a95ff748c97902984b03d9736a14d9adf5155fcb96018a28ac07aaeab3'),('procedural_clay_matte_roughness_ours','candidate-mr.png','b184ac926dc035a7474c5485ac404919869f1f231998acc131facf27944b14a6')):
 path=material/filename;assert sha(path)==expected
 n,=[n for n in mat1.node_tree.nodes if n.bl_idname=='ShaderNodeTexImage' and n.image and n.image.name==oldname]
 color=n.image.colorspace_settings.name
 n.image=bpy.data.images.load(str(path),check_existing=False);n.image.colorspace_settings.name=color
me.materials.append(mat1);me.polygons.foreach_set('material_index',ids)
# Reproduce the earlier B soft lighting with the same stored camera.
C=json.loads((best/'camera.json').read_text())
mi,ma=np.array(C['base_bounds'],np.float32);target=(mi+ma)*np.float32(.5)
S=stage(1,target.astype(float));ref=C['cameras']['1']
def diffuse(name,rho):
 m=bpy.data.materials.new(name);m.use_nodes=True;n=m.node_tree;n.nodes.clear()
 d=n.nodes.new('ShaderNodeBsdfDiffuse');d.inputs['Color'].default_value=(rho,rho,rho,1);d.inputs['Roughness'].default_value=0
 o=n.nodes.new('ShaderNodeOutputMaterial');n.links.new(d.outputs['BSDF'],o.inputs['Surface']);return m
def mesh(name,V,F,rho,custom=None):
 m=bpy.data.meshes.new(name);m.from_pydata(V.tolist(),[],F.tolist());m.update()
 x=bpy.data.objects.new(name,m);sc.collection.objects.link(x);m.materials.append(diffuse(name+' diffuse',rho))
 if custom is not None:
  for q in m.polygons:q.use_smooth=True
  k=np.empty(len(m.loops),np.int32);m.loops.foreach_get('vertex_index',k)
  m.normals_split_custom_set(custom[k].tolist())
 return x
mesh('Neutral seamless sweep',S['sweep_v'],S['sweep_f'],.24,S['sweep_normals'])
mesh('White passive card',S['card_v'],S['card_f'],.85)
ld=bpy.data.lights.new('Large softbox','AREA');ld.shape='SQUARE';ld.energy=S['key_power'];ld.size=S['key_size'];ld.color=(1,1,1)
key=bpy.data.objects.new('Large softbox',ld);sc.collection.objects.link(key);key.location=Vector(S['key_center']);key.rotation_euler=(Vector(target)-key.location).to_track_quat('-Z','Y').to_euler()
cd=bpy.data.cameras.new('Stored comparison camera');cam=bpy.data.objects.new('Stored comparison camera',cd);sc.collection.objects.link(cam);sc.camera=cam
cd.type='ORTHO';cd.ortho_scale=ref['ortho_scale'];cd.clip_start=.001;cam.matrix_world=Matrix(ref['camera_world'])
sc.world=bpy.data.worlds.new('Studio');sc.world.use_nodes=True
bg=sc.world.node_tree.nodes['Background'];bg.inputs[0].default_value=(.22,.22,.22,1);bg.inputs[1].default_value=.22
sc.render.engine='CYCLES';sc.cycles.device='CPU';sc.cycles.samples=32;sc.cycles.seed=20261225
sc.cycles.use_adaptive_sampling=True;sc.cycles.adaptive_threshold=.01;sc.cycles.use_denoising=False
sc.cycles.max_bounces=12;sc.cycles.diffuse_bounces=4;sc.cycles.glossy_bounces=4;sc.cycles.transparent_max_bounces=8
sc.render.threads_mode='FIXED';sc.render.threads=2;sc.render.resolution_x=size;sc.render.resolution_y=size;sc.render.resolution_percentage=100
sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGBA';sc.render.image_settings.color_depth='8'
sc.view_settings.view_transform='AgX';sc.view_settings.look='None';sc.view_settings.exposure=0;sc.view_settings.gamma=1
sc.use_nodes=False
sc.render.filepath=str(out)
t=time.monotonic();bpy.ops.render.render(write_still=True)
assert out.is_file()
print(json.dumps({'scope':'one visual A17-S preview only; no art or physics pass','image':out.name,'sha256':sha(out),'elapsed_s':time.monotonic()-t,'size':size,'material_target_faces':22045}),flush=True)

