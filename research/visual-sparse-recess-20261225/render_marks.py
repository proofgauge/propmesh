"""One practical visual render: sparse authored recesses on A17-S existing shoulder, same soft B light.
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
# Sparse authored tool/recess marks: one material package, no image reference input.
# Actual depth constants here are OURS, not historical measurements.
from PIL import Image
from common import glb
def make_marks():
 N=1024
 oldbase=material/'candidate-base.png';oldmr=material/'candidate-mr.png'
 assert sha(oldbase)=='be87d9a95ff748c97902984b03d9736a14d9adf5155fcb96018a28ac07aaeab3'
 assert sha(oldmr)=='b184ac926dc035a7474c5485ac404919869f1f231998acc131facf27944b14a6'
 G=glb(asset)
 P=G['P'][:118*160].reshape(118,160,3).astype(float)
 V=G['UV'][:118*160].reshape(118,160,2).astype(float)
 rv=V[:,:,1].mean(1);zz=P[:,:,2].mean(1)
 ring_C=np.linalg.norm(np.roll(P,-1,axis=1)-P,axis=2).sum(1)
 ring_s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=2).mean(1))]
 coords=(np.arange(N)+.5)/N
 zc=np.interp(coords,rv,zz);ss=np.interp(coords,rv,ring_s);cc=np.interp(coords,rv,ring_C)
 outer=(zc>=.04)&(zc<=.18)&(coords>=rv[0])&(coords<=rv[-1])
 rows=np.flatnonzero(outer&(zc>=.055)&(zc<=.165))
 rng=np.random.default_rng(20261226)
 H=np.zeros((N,N),np.float32);dark=np.zeros_like(H);wear=np.zeros_like(H)
 counts={'scrapes':0,'pits':0}
 def mark(s0,u0,major,minor,depth,theta,bend,shade,kind):
  # UV chart metric: curved compact tapered shape. Only bounded local region touched.
  radius=1.25*max(major,minor)+abs(bend)
  iy=np.flatnonzero(outer&(abs(ss-s0)<=radius))
  assert len(iy)
  reach=int(np.ceil(radius/cc[iy].min()*N))+2
  start=int(np.floor(u0*N));ix=np.arange(start-reach,start+reach+1)%N
  xx=((coords[ix][None,:]-u0+.5)%1-.5)*cc[iy,None]
  yy=(ss[iy]-s0)[:,None]
  a=np.cos(theta)*xx+np.sin(theta)*yy
  b=-np.sin(theta)*xx+np.cos(theta)*yy
  b=b-bend*np.sin(np.pi*a/major*.5)
  ax=a/major;by=b/minor
  phi=np.arctan2(by,ax)
  p1,p2=rng.uniform(0,2*np.pi,2)
  border=1+.10*np.cos(2*phi+p1)+.08*np.cos(3*phi+p2)
  q=(ax*ax+by*by)/(border*border)
  m=np.maximum(1-q,0)**1.7
  local=np.ix_(iy,ix)
  H[local]=np.minimum(H[local],(-depth*m).astype(np.float32))
  dark[local]=np.maximum(dark[local],(shade*m).astype(np.float32))
  wear[local]=np.maximum(wear[local],m.astype(np.float32))
  counts[kind]+=1
 # Ten short curved, asymmetric grooves across the full band; a front view sees a subset.
 # Long axis 5–11 mm, width 1.2–2.6 mm; varied short orientations, not continuous rings.
 for i in range(10):
  row=int(rng.choice(rows));u=(i+rng.uniform(.08,.92))/10
  major=rng.uniform(.0025,.0055);minor=rng.uniform(.0006,.0013)
  theta=rng.uniform(-.60,.60) if i<7 else rng.uniform(-1.35,1.35)
  mark(ss[row],u,major,minor,rng.uniform(.00012,.00026),theta,
       rng.uniform(-.65,.65)*minor,rng.uniform(.24,.40),'scrapes')
 # Five small irregular clusters four pits each; no uniform fine-dot noise.
 # Diameter 1.2–3.2 mm, compact depths authored 0.13–0.34 mm.
 for i in range(5):
  row=int(rng.choice(rows));u=(i+rng.uniform(.05,.95))/5
  for j in range(4):
   u0=(u+rng.uniform(-.005,.005)/cc[row])%1
   s0=ss[row]+rng.uniform(-.004,.004)
   mark(s0,u0,rng.uniform(.0008,.0016),rng.uniform(.0006,.00125),
        rng.uniform(.00013,.00034),rng.uniform(-np.pi,np.pi),0.,
        rng.uniform(.27,.43),'pits')
 base=np.array(Image.open(oldbase).convert('RGB'),np.uint8)
 mr=np.array(Image.open(oldmr).convert('RGB'),np.uint8)
 assert base.shape==mr.shape==(N,N,3) and np.isfinite(H).all()
 # Intrinsic exposed/dirt-retaining clay pigment only; no light direction or AO.
 x=base.astype(np.float32)/255
 lin=np.where(x<=.04045,x/12.92,((x+.055)/1.055)**2.4)
 lin*=1-dark[:,:,None]
 rgb=np.rint(np.clip(np.where(lin<=.0031308,12.92*lin,1.055*lin**(1/2.4)-.055),0,1)*255).astype(np.uint8)
 rgb[wear==0]=base[wear==0]
 r=mr[:,:,1].astype(np.float32)/255
 mr2=mr.copy();mr2[:,:,1]=np.rint((r*(1-wear)+np.maximum(r,.97)*wear)*255).astype(np.uint8)
 # Neutral height is .5. Lower values represent local recesses for real lighting via Bump.
 # Surface geometry is unchanged; this is shader relief, not machined holes.
 D=.0009
 h16=np.rint(np.clip(.5+H/D,0,1)*65535).astype(np.uint16)
 outputs=[out.parent/'marks-base.png',out.parent/'marks-mr.png',out.parent/'marks-height.png']
 assert not any(p.exists() for p in outputs)
 Image.fromarray(rgb).save(outputs[0]);Image.fromarray(mr2).save(outputs[1]);Image.fromarray(h16,mode='I;16').save(outputs[2])
 print(json.dumps({'authored_marks':counts,'map_files':[p.name for p in outputs],'height_distance_m':D,'source_photos_used':False,'scope':'one material-only visual trial'}),flush=True)
 return outputs,D
maps,bump_distance=make_marks()
mat1=mat0.copy();mat1.name='A17-S sparse marks visual candidate'
base_tex=None
for oldname,path in (('procedural_clay_pigment_ours',maps[0]),('procedural_clay_matte_roughness_ours',maps[1])):
 n,=[n for n in mat1.node_tree.nodes if n.bl_idname=='ShaderNodeTexImage' and n.image and n.image.name==oldname]
 color=n.image.colorspace_settings.name
 n.image=bpy.data.images.load(str(path),check_existing=False);n.image.colorspace_settings.name=color
 if oldname=='procedural_clay_pigment_ours':base_tex=n
nt1=mat1.node_tree
bsdf,=[n for n in nt1.nodes if n.bl_idname=='ShaderNodeBsdfPrincipled']
prev,=list(bsdf.inputs['Normal'].links);normal_output=prev.from_socket
nt1.links.remove(prev)
tex=nt1.nodes.new('ShaderNodeTexImage');tex.name='Sparse authored clay height'
tex.image=bpy.data.images.load(str(maps[2]),check_existing=False);tex.image.colorspace_settings.name='Non-Color'
tex.extension=base_tex.extension;tex.projection=base_tex.projection;tex.interpolation=base_tex.interpolation
if base_tex.inputs['Vector'].is_linked:
 nt1.links.new(base_tex.inputs['Vector'].links[0].from_socket,tex.inputs['Vector'])
else:
 uv=nt1.nodes.new('ShaderNodeUVMap');uv.uv_map=me.uv_layers.active.name
 nt1.links.new(uv.outputs['UV'],tex.inputs['Vector'])
bump=nt1.nodes.new('ShaderNodeBump');bump.name='Localized clay recess relief'
bump.inputs['Strength'].default_value=1.;bump.inputs['Distance'].default_value=bump_distance
nt1.links.new(normal_output,bump.inputs['Normal'])
nt1.links.new(tex.outputs['Color'],bump.inputs['Height'])
nt1.links.new(bump.outputs['Normal'],bsdf.inputs['Normal'])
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
print(json.dumps({'scope':'one localized clay recess preview only; no art or physics pass','image':out.name,'sha256':sha(out),'elapsed_s':time.monotonic()-t,'size':size,'material_target_faces':22045}),flush=True)


