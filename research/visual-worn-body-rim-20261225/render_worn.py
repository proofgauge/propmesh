"""One practical visual render: worn mineral patches on A17-S body and lip, same soft B light.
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
# One different visual treatment: sparse irregular worn/clay/mineral patches
# across the body PLUS lip. Start from stable A17-S, not prior held recess candidate.
# Object-space coordinates, authored only, no photograph data/color/light/texture.
P=p.reshape(-1,3).astype(float)
rxy=np.hypot(P[:,0],P[:,1]);angles=np.arctan2(P[:,1],P[:,0])
rng=np.random.default_rng(20261227)
patches=[]
def outer_center(z,phi,tol):
 # Actual outer mesh location nearest this authored band/angle, not image based.
 da=np.abs((angles-phi+np.pi)%(2*np.pi)-np.pi)
 ids=np.flatnonzero((abs(P[:,2]-z)<=tol)&(da<=.16))
 assert len(ids)>0
 rad=rxy[ids];near=ids[rad>=rad.max()-.0015]
 score=(abs(P[near,2]-z)/tol)**2+(da[near]/.16)**2
 return tuple(float(x) for x in P[near[np.argmin(score)]])
# Six local body patches, modest irregular edges, distributed round the pot.
for i in range(6):
 phi=2*np.pi*(i+rng.uniform(.12,.88))/6
 z=float(rng.uniform(.063,.176))
 patches.append(('body',outer_center(z,phi,.008),float(rng.uniform(.008,.013))))
# Four lip patches. Fine mineral-grain wear is stronger on these exposed parts.
for i in range(4):
 phi=2*np.pi*(i+rng.uniform(.10,.90))/4
 patches.append(('rim',outer_center(.232,phi,.006),float(rng.uniform(.005,.008))))
def weather(mat):
 nt=mat.node_tree;nodes=nt.nodes;links=nt.links
 bsdf,=[n for n in nodes if n.bl_idname=='ShaderNodeBsdfPrincipled']
 def setin(sock,v):
  if isinstance(v,(int,float,tuple,list)):sock.default_value=v
  else:links.new(v,sock)
 def M(op,a,b=None,label=None):
  n=nodes.new('ShaderNodeMath');n.operation=op
  if label:n.label=label
  setin(n.inputs[0],a)
  if b is not None:setin(n.inputs[1],b)
  return n.outputs[0]
 def MRange(a,lo,hi,outlo,outhi):
  n=nodes.new('ShaderNodeMapRange');n.clamp=True;n.interpolation_type='SMOOTHSTEP'
  for k,v in (('Value',a),('From Min',lo),('From Max',hi),('To Min',outlo),('To Max',outhi)):setin(n.inputs[k],v)
  return n.outputs['Result']
 coord=nodes.new('ShaderNodeTexCoord').outputs['Object']
 sep=nodes.new('ShaderNodeSeparateXYZ');links.new(coord,sep.inputs['Vector'])
 def noise(scale,detail,rough,offset=0.):
  # Coordinates in meters. offset shifts the pattern without using image positions.
  inp=coord
  if offset:
   n=nodes.new('ShaderNodeVectorMath');n.operation='ADD';links.new(coord,n.inputs[0]);n.inputs[1].default_value=(offset,0,0);inp=n.outputs['Vector']
  n=nodes.new('ShaderNodeTexNoise');n.noise_dimensions='3D';links.new(inp,n.inputs['Vector'])
  n.inputs['Scale'].default_value=scale;n.inputs['Detail'].default_value=detail;n.inputs['Roughness'].default_value=rough
  return n.outputs['Fac']
 edge_noise=noise(260.,2.0,.67,.021)
 warp=M('MULTIPLY',M('SUBTRACT',edge_noise,.5),.004,'Irregular worn patch edge (meters)')
 patch=0.
 for kind,c,radius in patches:
  n=nodes.new('ShaderNodeVectorMath');n.operation='DISTANCE';links.new(coord,n.inputs[0]);n.inputs[1].default_value=c
  d=M('ADD',n.outputs['Value'],warp)
  patch=M('MAXIMUM',patch,MRange(d,radius*.45,radius,1.,0.))
 # Uneven light wear on lip rather than clean, continuous polished-looking ring.
 rim_height=MRange(sep.outputs['Z'],.219,.230,0.,1.)
 rim_variation=M('ADD',.12,M('MULTIPLY',noise(215.,2.0,.70,.07),.38))
 patch=M('MAXIMUM',patch,M('MULTIPLY',rim_height,rim_variation),'Worn regions only')
 mid=noise(190.,2.5,.72,.013)
 grit=noise(1050.,2.0,.75,.043)
 # Pore field is sparse within patch by compact distance threshold, not global dot pattern.
 v=nodes.new('ShaderNodeTexVoronoi');v.voronoi_dimensions='3D';v.feature='F1';v.distance='EUCLIDEAN';links.new(coord,v.inputs['Vector']);v.inputs['Scale'].default_value=760.
 pit=MRange(v.outputs['Distance'],.115,.31,1.,0.)
 bright=MRange(grit,.64,.83,0.,1.)
 ratio=M('SUBTRACT',M('ADD',M('ADD',.78,M('MULTIPLY',mid,.40)),M('MULTIPLY',bright,.22)),M('MULTIPLY',pit,.28),'Intrinsic clay/pale aggregate/dark retained material')
 # Material state color only, independent of light and surface orientation.
 colorlink,=list(bsdf.inputs['Base Color'].links);colorsrc=colorlink.from_socket;links.remove(colorlink)
 mult=nodes.new('ShaderNodeMixRGB');mult.blend_type='MULTIPLY';mult.label='Sparse intrinsic mineral variation'
 setin(mult.inputs[0],patch);setin(mult.inputs[1],colorsrc);setin(mult.inputs[2],ratio);links.new(mult.outputs[0],bsdf.inputs['Base Color'])
 roughlink,=list(bsdf.inputs['Roughness'].links);roughsrc=roughlink.from_socket;links.remove(roughlink)
 increased=M('ADD',roughsrc,M('MULTIPLY',patch,M('SUBTRACT',M('MAXIMUM',roughsrc,.975),roughsrc)))
 links.new(increased,bsdf.inputs['Roughness'])
 # Local virtual surface relief: dense fine grain and compact pits.
 # No geometry displacement or painted shadow. Existing normal remains the input.
 ht=M('MULTIPLY',patch,M('SUBTRACT',M('MULTIPLY',M('SUBTRACT',grit,.5),.40),M('MULTIPLY',pit,.65)))
 nl,=list(bsdf.inputs['Normal'].links);normal=nl.from_socket;links.remove(nl)
 bump=nodes.new('ShaderNodeBump');bump.label='Worn clay grain and recesses';bump.inputs['Distance'].default_value=.00085;bump.inputs['Strength'].default_value=.9
 links.new(normal,bump.inputs['Normal']);links.new(ht,bump.inputs['Height']);links.new(bump.outputs['Normal'],bsdf.inputs['Normal'])
weather(mat0);weather(mat1)
print(json.dumps({'authored_worn_patches':patches,'lip_wear_varied':True,'source_photo_used':False,'shader_only':True,'scope':'one practical visual trial'}),flush=True)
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
print(json.dumps({'scope':'one worn body and lip preview only; no art or physics pass','image':out.name,'sha256':sha(out),'elapsed_s':time.monotonic()-t,'size':size,'material_target_faces':22045}),flush=True)


