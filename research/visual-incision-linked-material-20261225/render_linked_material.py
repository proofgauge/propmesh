"""One practical visual render: material state coherent with actual tool-cut geometry, fixed stage.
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
# One physical workmanship fixture on the previous hand-formed preview.
# True triangle mid-point subdivision twice, then shallow resolved cuts in
# vertex geometry. Stable A17-S pigment/roughness/normal maps are unchanged.
# No image-derived shape, texture, lighting, or painted shadows.
X=Q.astype(np.float32)
F=l.reshape(-1,3).astype(np.int32)
matids=ids.copy()
uvname=me.uv_layers.active.name
uv=np.empty(len(me.loops)*2,np.float32);me.uv_layers.active.uv.foreach_get('vector',uv)
UV=uv.reshape(-1,3,2)
# Carry source seam-aware smooth normals through linear subdivision.
VN=np.zeros((len(X),3),np.float64);np.add.at(VN,l,newN)
VN/=np.maximum(np.linalg.norm(VN,axis=1),1e-12)[:,None];VN=VN.astype(np.float32)
def subdivide(X,F,UV,VN,matids):
 e=np.stack((F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]),axis=1).reshape(-1,2)
 e.sort(axis=1)
 unique,inv=np.unique(e,axis=0,return_inverse=True)
 middle=inv.astype(np.int32).reshape(-1,3)+len(X)
 A,B,C=F.T;ab,bc,ca=middle.T
 newF=np.stack((np.stack((A,ab,ca),axis=1),np.stack((ab,B,bc),axis=1),
                np.stack((ca,bc,C),axis=1),np.stack((ab,bc,ca),axis=1)),axis=1).reshape(-1,3)
 midpoint=(X[unique[:,0]]+X[unique[:,1]])*.5
 nmid=(VN[unique[:,0]]+VN[unique[:,1]])*.5
 nmid/=np.maximum(np.linalg.norm(nmid,axis=1),1e-12)[:,None]
 a,b,c=UV[:,0],UV[:,1],UV[:,2];u=(a+b)*.5;v=(b+c)*.5;w=(c+a)*.5
 newUV=np.stack((np.stack((a,u,w),axis=1),np.stack((u,b,v),axis=1),
                 np.stack((w,v,c),axis=1),np.stack((u,v,w),axis=1)),axis=1).reshape(-1,3,2)
 return np.concatenate((X,midpoint),axis=0),newF,newUV,np.concatenate((VN,nmid),axis=0),np.repeat(matids,4)
for lev in range(2):
 X,F,UV,VN,matids=subdivide(X,F,UV,VN,matids)
print(json.dumps({'preview_subdivision_levels':2,'preview_triangles':len(F),'preview_vertices':len(X),'not_production_resolution':True}),flush=True)
# Author short interrupted incisions across the outer body, not selected from photos.
rng=np.random.default_rng(20261229)
src=Q
sr=np.hypot(src[:,0],src[:,1]);sa=np.arctan2(src[:,1],src[:,0])
def outer_radius(z,phi):
 da=np.abs((sa-phi+np.pi)%(2*np.pi)-np.pi)
 near=(abs(src[:,2]-z)<.006)&(da<.18)
 assert near.any()
 return float(sr[near].max())
marks=[]
for i in range(10):
 phi=float(2*np.pi*(i+rng.uniform(.12,.88))/10)
 zc=float(rng.uniform(.063,.164))
 # 8–14mm full length, 3–5mm full width. Mostly short horizontal tool strokes.
 marks.append(('V' if i%3 else 'U',zc,phi,outer_radius(zc,phi),
               float(rng.uniform(.004,.007)),float(rng.uniform(.0015,.0025)),
               float(rng.uniform(.00065,.00110)),float(rng.uniform(-.50,.50)),
               float(rng.uniform(-.0007,.0007)),float(rng.uniform(0,2*np.pi))))
# Three small asymmetric chips on the body and one shallow outer lip nick.
for i in range(4):
 phi=float(2*np.pi*(i+rng.uniform(.15,.85))/4)
 zc=.232 if i==3 else float(rng.uniform(.049,.159))
 marks.append(('chip',zc,phi,outer_radius(zc,phi),
               float(rng.uniform(.0018,.0030)),float(rng.uniform(.0013,.0025)),
               float(rng.uniform(.00065,.00100)),float(rng.uniform(-np.pi,np.pi)),0.,
               float(rng.uniform(0,2*np.pi))))
def smooth01(t):
 t=np.clip(t,0.,1.);return t*t*(3.-2.*t)
def physical_marks(A,with_strength=False):
 x,y,z=A.T;r=np.hypot(x,y);phi=np.arctan2(y,x)
 depress=np.zeros(len(A),np.float64)
 for kind,zc,phi0,ro,major,minor,depth,ang,bend,phase in marks:
  u=((phi-phi0+np.pi)%(2*np.pi)-np.pi)*ro;v=z-zc
  along=np.cos(ang)*u+np.sin(ang)*v;across=-np.sin(ang)*u+np.cos(ang)*v
  q=along/major
  across=across-bend*np.sin(np.pi*q*.5)
  # Actual outer wall only, no hole cut through thickness. Worn chip edge is jagged.
  outer=smooth01((r-(ro-.007))/.0045)
  if kind=='chip':
   a=q;b=across/minor;theta=np.arctan2(b,a)
   edge=1.+.13*np.cos(3*theta+phase)+.09*np.sin(5*theta-phase)
   profile=np.maximum(1.-(a*a+b*b)/(edge*edge),0.)**.85
  else:
   taper=np.maximum(1.-q*q,0.)**1.25
   w=minor*(.55+.45*np.maximum(1.-q*q,0.))
   t=across/w
   if kind=='V':
    trans=np.maximum(1.-(np.sqrt(t*t+.08**2)-.08)/(np.sqrt(1.+.08**2)-.08),0.)
   else:
    trans=np.maximum(1.-t*t,0.)**.85
   profile=taper*trans
  depress=np.maximum(depress,depth*outer*profile)
 # Legible but irregular physical neck/shoulder forming groove and tiny lower raised clay edge.
 # Apply the radial neck change to both sides at each height, preserving wall separation.
 seam_z=.196+.00085*np.sin(phi+.7)+.00055*np.sin(3*phi-.4)
 gate=smooth01((.50+.38*np.sin(2*phi+.1)+.24*np.cos(5*phi+.8)-.15)/.45)
 t=(z-seam_z)/.0019
 groove=.00095*gate*np.maximum(1.-t*t,0.)**.85
 ridge=.00022*gate*np.exp(-((z-(seam_z-.0024))/.00085)**2)
 change=-depress-groove+ridge
 active=abs(change)>1e-10
 scale=1.+np.where(r>.008,change/np.maximum(r,.008),0.)
 Z=np.column_stack((x*scale,y*scale,z))
 if with_strength:return Z,active
 return Z
Y,active=physical_marks(X.astype(np.float64),True)
assert np.isfinite(Y).all() and np.min(Y[:,2])>=-1e-9 and np.max(np.linalg.norm(Y-X,axis=1))<.0018
# Only update normals where the actual smooth geometric incision is active. Previously
# stable surface normals elsewhere remain the interpolated earlier preview normals.
active_ids=np.flatnonzero(active)
pt=X[active_ids].astype(float)
J2=np.empty((len(pt),3,3),np.float64);step=.000065
for axis in range(3):
 e=np.zeros(3);e[axis]=step
 J2[:,:,axis]=(physical_marks(pt+e)-physical_marks(pt-e))/(2*step)
assert np.isfinite(J2).all() and np.min(np.linalg.det(J2))>.20
nv=np.einsum('ijk,ik->ij',np.swapaxes(np.linalg.inv(J2),1,2),VN[active_ids])
nv/=np.maximum(np.linalg.norm(nv,axis=1),1e-12)[:,None];VN[active_ids]=nv.astype(np.float32)
# Build the subdivided triangle preview mesh directly, preserve material and UV assignment.
# The original imported mesh and original files are not exported or edited on disk.
cut=bpy.data.meshes.new('Physical tool-mark preview mesh')
cut.vertices.add(len(Y));cut.vertices.foreach_set('co',Y.astype(np.float32).ravel())
cut.loops.add(F.size);cut.loops.foreach_set('vertex_index',F.ravel())
cut.polygons.add(len(F))
cut.polygons.foreach_set('loop_start',np.arange(len(F),dtype=np.int32)*3)
cut.polygons.foreach_set('loop_total',np.full(len(F),3,np.int32))
cut.materials.append(mat0);cut.materials.append(mat1)
cut.polygons.foreach_set('material_index',matids.astype(np.int32))
cut.polygons.foreach_set('use_smooth',np.ones(len(F),dtype=np.bool_))
cut.update(calc_edges=True)
ul=cut.uv_layers.new(name=uvname);ul.uv.foreach_set('vector',UV.astype(np.float32).ravel())
# Transfer the ORIGINAL COLOR_0 attribute as well. The prior failed subtype omitted
# it; imported material multiplies Base Color by this layer. All original RGBA
# values are exactly white, so subdivision midpoint color remains exactly white.
old_color=me.color_attributes.get('Color')
assert old_color is not None and old_color.domain in ('POINT','CORNER')
white0=np.empty(len(old_color.data)*4,np.float32);old_color.data.foreach_get('color',white0)
assert np.all(white0==1.)
new_color=cut.color_attributes.new(name=old_color.name,type=old_color.data_type,domain=old_color.domain)
white1=np.ones(len(new_color.data)*4,np.float32);new_color.data.foreach_set('color',white1)
# There is exactly one color attribute; the unnamed vertex-color shader must use it.
assert len(cut.color_attributes)==1
cut.color_attributes.active_color_index=0
cut.color_attributes.render_color_index=0
assert cut.color_attributes.active_color is not None and cut.color_attributes.active_color.name=='Color'
print(json.dumps({'color_transfer':'original constant white COLOR_0 preserved','name':new_color.name,'type':new_color.data_type,'domain':new_color.domain,'count':len(new_color.data)}),flush=True)
cut.normals_split_custom_set_from_vertices(VN.tolist())
# One new intrinsic material treatment linked to the actual incision geometry.
# No new geometry, no projected/photo colors, no AO, no directional shading.
# Some physical marks expose lighter unpolished clay, others retain old darker soil,
# and the rest stay unchanged. Spatial support comes from the existing authored cuts.
px,py,pz=X.astype(np.float64).T
pr=np.hypot(px,py);pphi=np.arctan2(py,px)
exposure=np.zeros(len(X),np.float32);soil=np.zeros(len(X),np.float32)
for i,(kind,zc,phi0,ro,major,minor,depth,ang,bend,phase) in enumerate(marks):
 u=((pphi-phi0+np.pi)%(2*np.pi)-np.pi)*ro;v=pz-zc
 along=np.cos(ang)*u+np.sin(ang)*v;across=-np.sin(ang)*u+np.cos(ang)*v
 q=along/major;across=across-bend*np.sin(np.pi*q*.5)
 outer=smooth01((pr-(ro-.007))/.0045)
 if kind=='chip':
  a=q;b=across/minor;theta=np.arctan2(b,a)
  edge=1.+.13*np.cos(3*theta+phase)+.09*np.sin(5*theta-phase)
  profile=np.maximum(1.-(a*a+b*b)/(edge*edge),0.)**.85
  irregular=.70+.30*np.sin(4*theta+phase)**2
 else:
  taper=np.maximum(1.-q*q,0.)**1.25
  w=minor*(.55+.45*np.maximum(1.-q*q,0.));t=across/w
  if kind=='V':trans=np.maximum(1.-(np.sqrt(t*t+.08**2)-.08)/(np.sqrt(1.+.08**2)-.08),0.)
  else:trans=np.maximum(1.-t*t,0.)**.85
  profile=taper*trans
  irregular=.65+.35*np.sin(3.7*q+phase+1.4*t)**2
 # Material category deliberately independent of depth, viewing direction and light.
 # Exposed strips occupy irregular shoulders/edges of real cuts; no continuous white outline.
 if i in (0,3,6,9,10,13):
  edge_support=smooth01(profile/.12)*(1.-smooth01((profile-.26)/.56))
  exposure=np.maximum(exposure,(outer*edge_support*irregular*.88).astype(np.float32))
 elif i in (1,4,7,11):
  retained=outer*profile**1.10*irregular*.84
  soil=np.maximum(soil,retained.astype(np.float32))
 # Other actual cuts intentionally retain the old clay unmodified.
# Intermittent altered clay along the real neck groove's lower formed edge and
# in a separate small old region of its recess; never a uniformly painted ring.
seam_z=.196+.00085*np.sin(pphi+.7)+.00055*np.sin(3*pphi-.4)
gate=smooth01((.50+.38*np.sin(2*pphi+.1)+.24*np.cos(5*pphi+.8)-.15)/.45)
neck_outer=smooth01((pr-.039)/.008)
rim_exposure=neck_outer*gate*np.exp(-((pz-(seam_z-.0024))/.0010)**2)*smooth01((np.sin(3*pphi+1.2)-.30)/.60)*.48
rim_soil=neck_outer*gate*np.maximum(1.-((pz-seam_z)/.00145)**2,0.)*smooth01((np.cos(4*pphi-.7)-.65)/.35)*.31
exposure=np.maximum(exposure,rim_exposure.astype(np.float32))
soil=np.maximum(soil,rim_soil.astype(np.float32))
assert exposure.shape==soil.shape==(len(cut.vertices),) and np.isfinite(exposure).all() and np.isfinite(soil).all()
# Own scalar attributes supplement original Color_0. Vertex color itself stays white.
for name,arr in (('tool_exposed_clay',exposure),('tool_retained_soil',soil)):
 attr=cut.attributes.new(name=name,type='FLOAT',domain='POINT')
 attr.data.foreach_set('value',arr)
def link_material_marks(mat):
 n=mat.node_tree.nodes;lks=mat.node_tree.links
 bsdf,=[x for x in n if x.bl_idname=='ShaderNodeBsdfPrincipled']
 ea=n.new('ShaderNodeAttribute');ea.attribute_name='tool_exposed_clay';ea.label='Exposed clay at actual cut margins'
 sa=n.new('ShaderNodeAttribute');sa.attribute_name='tool_retained_soil';sa.label='Selected old recess contains retained mineral soil'
 original,=list(bsdf.inputs['Base Color'].links);old_color_socket=original.from_socket;lks.remove(original)
 # Exposed, unpolished soil/paste is slightly lighter and less saturated,
 # not a highlight painted according to the light.
 hue=n.new('ShaderNodeHueSaturation');hue.label='Intrinsic exposed clay color';hue.inputs['Hue'].default_value=.5
 hue.inputs['Saturation'].default_value=.79;hue.inputs['Value'].default_value=1.23
 lks.new(old_color_socket,hue.inputs['Color']);lks.new(ea.outputs['Fac'],hue.inputs['Fac'])
 dirt=n.new('ShaderNodeMixRGB');dirt.blend_type='MULTIPLY';dirt.label='Intrinsic retained soil only in selected old cuts'
 dirt.inputs[2].default_value=(.59,.60,.63,1)
 lks.new(hue.outputs['Color'],dirt.inputs[1]);lks.new(sa.outputs['Fac'],dirt.inputs[0]);lks.new(dirt.outputs[0],bsdf.inputs['Base Color'])
 # Local surface-state roughness, never used to paint the lighting or make an artificial shadow.
 src,=list(bsdf.inputs['Roughness'].links);old_r=src.from_socket;lks.remove(src)
 def mathnode(op,a,b):
  node=n.new('ShaderNodeMath');node.operation=op
  for index,v in enumerate((a,b)):
   if isinstance(v,(float,int)):node.inputs[index].default_value=v
   else:lks.new(v,node.inputs[index])
  return node.outputs[0]
 m=mathnode('MAXIMUM',ea.outputs['Fac'],sa.outputs['Fac'])
 delta=mathnode('SUBTRACT',mathnode('MAXIMUM',old_r,.97),old_r)
 new_r=mathnode('ADD',old_r,mathnode('MULTIPLY',m,delta))
 lks.new(new_r,bsdf.inputs['Roughness'])
link_material_marks(mat0);link_material_marks(mat1)
print(json.dumps({'scope':'one geometry-linked intrinsic material preview, actual incision geometry unchanged','exposed_marks':[0,3,6,9,10,13],'retained_soil_marks':[1,4,7,11],'unmodified_marks_remaining':True,'lighting_baked':False,'photo_used':False}),flush=True)
ob.data=cut;bpy.context.view_layer.update()
print(json.dumps({'scope':'actual incision mesh for one visual preview, not physics/manufacturing validation',
 'authored_short_cuts':10,'authored_chips':4,'seam':True,'max_new_cut_depth_m':float(np.max(np.linalg.norm(Y-X,axis=1))),
 'preview_triangles':len(F),'stable_material':True,'copied_photo_geometry':False}),flush=True)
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
print(json.dumps({'scope':'one geometry-linked intrinsic color preview only; no art or geometry pass','image':out.name,'sha256':sha(out),'elapsed_s':time.monotonic()-t,'size':size,'material_target_faces':22045}),flush=True)

