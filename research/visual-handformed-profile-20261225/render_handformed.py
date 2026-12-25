"""One practical visual render: hand-formed profile on stable A17-S clay, same soft B light.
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
# One method change: a hand-formed profile, not another texture trial.
# Keep the stable A17-S material graph/textures and original asset; deform this imported
# preview mesh only. All dimensions below are authored small workshop-like variations.
P=p.reshape(-1,3).astype(float)
rng=np.random.default_rng(20261228)
# Broad, shallow finger/tool-smoothed indentations, independent of the reference photo.
dents=[]
for i in range(5):
 zc=float(rng.uniform(.060,.164))
 phi=float(2*np.pi*(i+rng.uniform(.1,.9))/5)
 rr=np.hypot(P[:,0],P[:,1]);band=abs(P[:,2]-zc)<.006
 assert band.any()
 ro=float(rr[band].max())
 dents.append((zc,phi,ro,float(rng.uniform(.010,.018)),float(rng.uniform(.0035,.006)),
               float(rng.uniform(.00035,.00065)),float(rng.uniform(-.55,.55))))
def form(Q):
 x,y,z=Q.T
 r=np.hypot(x,y);phi=np.arctan2(y,x)
 body=np.exp(-((z-.109)/.073)**4)
 shoulder=np.exp(-((z-.183)/.024)**2)
 foot=np.exp(-((z-.010)/.013)**2)
 lip=np.exp(-((z-.232)/.008)**4)
 # Keep the height; narrow the mid-body about 3% with mild two/three-lobed hand oval.
 # Give the low foot slightly more spread and the shoulder a gentle asymmetric waver.
 scale=(1.-.030*body+.010*body*np.cos(2*phi+.8)
        +.006*shoulder*np.sin(3*phi-.3)+.038*foot
        +lip*(.018*np.sin(3*phi+.5)+.012*np.cos(5*phi-.4)))
 # A restrained genuine formed-neck crease; slightly varying height/strength, not a painted line.
 join_z=.196+.00085*np.sin(phi+.7)+.0005*np.sin(3*phi-.4)
 join=np.exp(-((z-join_z)/.0020)**2)
 dr=-.00075*join*(.60+.27*np.cos(2*phi+.8)+.13*np.cos(5*phi))
 # A few longer tool-smoothed depressions on outer body; keep inner wall virtually unchanged.
 for zc,phi0,ro,a,b,dep,theta in dents:
  u=((phi-phi0+np.pi)%(2*np.pi)-np.pi)*ro;v=z-zc
  s=np.cos(theta)*u+np.sin(theta)*v
  t=-np.sin(theta)*u+np.cos(theta)*v
  t=t-.15*b*np.sin(s/a*np.pi*.5)
  u0=np.clip((r-(ro-.012))/.008,0.,1.)
  outer=u0*u0*(3.-2.*u0)
  dr-=dep*outer*np.exp(-2*((s/a)**2+(t/b)**2))
 radial=scale+np.where(r>.008,dr/np.maximum(r,.008),0.)
 # Slight outer lip section flattening and uneven top; no new holes.
 # Compress the first two cm of the lower profile so it seats more broadly.
 znew=z*(1.-.11*np.exp(-(z/.014)**2))
 znew+=lip*(-.125*(z-.232)+.0011*np.sin(phi+.2)+.00050*np.sin(3*phi-.8))
 # Smooth small offset of the shoulder axis, with bottom, neck and mouth untouched.
 return np.column_stack((x*radial+.0012*shoulder,y*radial-.0007*shoulder,znew))
Q=form(P)
# Essential preview sanity only: finite values, original seating plane and small deformation.
# No scientific intersection/certification claim.
assert np.isfinite(Q).all() and np.min(Q[:,2])>=-1e-10
assert np.max(abs(Q[P[:,2]==0,2]))<1e-9
max_move=float(np.linalg.norm(Q-P,axis=1).max());assert max_move<.0065
# Keep imported smooth seam normals meaningful during this small shape deformation.
# Transform existing corner normals with the local shape Jacobian (standard normal transform).
# No new physics/solver/proof or separate geometry export.
oldN=np.empty(len(me.loops)*3,np.float32);me.corner_normals.foreach_get('vector',oldN)
oldN=oldN.reshape(-1,3).astype(float)
J=np.empty((len(P),3,3),float);h=.00008
for k in range(3):
 shift=np.zeros(3);shift[k]=h
 J[:,:,k]=(form(P+shift)-form(P-shift))/(2*h)
assert np.isfinite(J).all() and np.min(np.linalg.det(J))>.25
invT=np.swapaxes(np.linalg.inv(J),1,2)
newN=np.einsum('ijk,ik->ij',invT[l],oldN)
newN/=np.maximum(1e-12,np.linalg.norm(newN,axis=1))[:,None]
me.vertices.foreach_set('co',Q.astype(np.float32).ravel());me.update()
me.normals_split_custom_set(newN.astype(np.float32).tolist())
bpy.context.view_layer.update()
print(json.dumps({'scope':'one hand-formed shape-only preview, no art or geometry certification','max_vertex_change_m':max_move,'authored_smoothed_indentations':len(dents),'existing_topology':True,'material_unchanged':True,'source_photo_used_as_geometry':False}),flush=True)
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
print(json.dumps({'scope':'one hand-formed profile preview only; no art or geometry pass','image':out.name,'sha256':sha(out),'elapsed_s':time.monotonic()-t,'size':size,'material_target_faces':22045}),flush=True)


