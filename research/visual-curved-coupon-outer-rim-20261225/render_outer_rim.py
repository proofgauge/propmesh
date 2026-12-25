"""One practical visual render: actual short tool incisions on hand-formed clay, fixed stage.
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
size=int(args[2]) if len(args)>2 else 320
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
ob.data=cut;bpy.context.view_layer.update()
print(json.dumps({'scope':'actual incision mesh for one visual preview, not physics/manufacturing validation',
 'authored_short_cuts':10,'authored_chips':4,'seam':True,'max_new_cut_depth_m':float(np.max(np.linalg.norm(Y-X,axis=1))),
 'preview_triangles':len(F),'stable_material':True,'copied_photo_geometry':False}),flush=True)
# Transfer the independent coupon's authored material-composition method to an
# entire unique non-repeating, circumferentially periodic field on the existing jar.
# The prior physical tool-incision mesh stays exactly as above; no new displacement
# or subdivision appears in the jar mesh. Sub-mm relief goes into distance-scaled
# Bump, not painted lighting, a shadow map, or copied photo.
from scipy.ndimage import gaussian_filter, gaussian_filter1d, zoom
rngf=np.random.default_rng(20270106)
W,HH=4096,2048
# Approximate outer meridional arc coordinate from the actual old authored mesh,
# used strictly for physical feature size, NOT to alter the existing shape.
Rxy=np.hypot(Y[:,0],Y[:,1]);zz=Y[:,2]
zgrid=np.linspace(float(zz.min()),float(zz.max()),513)
bands=np.clip(np.rint((zz-zgrid[0])/(zgrid[-1]-zgrid[0])*512).astype(np.int32),0,512)
rmax=np.full(513,-1.,np.float64);np.maximum.at(rmax,bands,Rxy)
okay=rmax>=0
rl=gaussian_filter1d(np.interp(zgrid,zgrid[okay],rmax[okay]),1.0,mode='nearest')
rl=np.maximum(rl,.012)
arc=np.r_[0,np.cumsum(np.hypot(np.diff(zgrid),np.diff(rl)))]
assert arc[-1]>0 and np.all(np.diff(arc)>0)
margin=.015;domain=arc[-1]/(1.-2.*margin);pitch_s=domain/HH
# Full circumference has one procedural field. U wraps; V margin avoids actual
# lip/foot sampling on an image border. Each feature has a unique center, never
# stamps a saved image/coupon into a repeating tile.
phi=(np.arctan2(Y[:,1],Y[:,0])+np.pi)/(2*np.pi)
sv=np.interp(Y[:,2],zgrid,arc)
uvv=margin+sv/domain
uv_new=np.column_stack((phi,uvv)).astype(np.float32)[F]
seam=uv_new[:,:,0].max(axis=1)-uv_new[:,:,0].min(axis=1)>.5
uv_new[seam,:,0]+= (uv_new[seam,:,0]<.5).astype(np.float32)
field_uv=cut.uv_layers.new(name='ClaySurfaceGlobalField')
field_uv.uv.foreach_set('vector',uv_new.reshape(-1,2).ravel())
# The existing UV map remains active for unchanged old inside material.
cut.uv_layers.active_index=0;cut.uv_layers[0].active_render=True
# Restrict the new field to outward material, keep old inner wall (and seating foot).
ext_align=(Y[:,0]*VN[:,0]+Y[:,1]*VN[:,1])/np.maximum(Rxy,1e-9)
ext=smooth01((ext_align+.03)/.34)*smooth01((zz-.0005)/.0045)
# The outward top of the real lip belongs to its exterior; its inside edge does not.
top=smooth01((zz-.229)/.005)*smooth01((Rxy-.038)/.010)*smooth01((VN[:,2]+.05)/.40)
ext=np.maximum(ext,top).astype(np.float32)
at=cut.attributes.new(name='clayExternalMask',type='FLOAT',domain='POINT')
at.data.foreach_set('value',ext)
# Correlated smooth random scales with periodic continuation. The height sum and
# intrinsic matrix composition are generated from the same independent authored fields.
def multiscale_noise(h,w,sig):
 a=rngf.standard_normal((h,w),dtype=np.float32)
 gaussian_filter(a,sig,mode='wrap',output=a)
 a-=a.mean();a/=max(float(a.std()),1e-7)
 if (h,w)!=(HH,W):
  a=zoom(a,(HH/h,W/w),order=3,mode='grid-wrap',grid_mode=True,prefilter=False)
  a-=a.mean();a/=max(float(a.std()),1e-7)
 assert a.shape==(HH,W)
 return a
m0=multiscale_noise(32,64,1.2)
m1=multiscale_noise(256,512,.9)
m2=multiscale_noise(1024,2048,.65)
hf=.00012*m0+.000052*m1+.000024*m2
clay=np.array([.29,.128,.060],np.float32)
co=np.clip(.045*m0+.041*m1+.019*m2,-.13,.13)
cf=(1.+co[:,:,None])*clay[None,None,:]
cf[:,:,0]*=1.+.018*m1
cf[:,:,1]*=1.-.012*m0
rf=np.clip(.81+.027*m1+.021*m2,.72,.91)
del m0,m1,m2,co
micro=multiscale_noise(HH,W,.48)
hf+=.000015*micro
del micro
# Surface-area sampling, unique random points. Local widths use each center's
# old outer radius and meridian arc, so physical size doesn't simply stretch with UV.
# Whole jar density is the same authored coupon recipe, not real vessel statistics.
scells=(arc[1:]+arc[:-1])*.5
radcells=(rl[1:]+rl[:-1])*.5
dA=2*np.pi*radcells*np.diff(arc)
# The bottom sealed foot is excluded via the same exterior policy.
valid_z=(zgrid[1:]+zgrid[:-1])*.5>.025
dA=dA*valid_z
surface_area=float(dA.sum())
cdf=np.r_[0,np.cumsum(dA)];cdf/=cdf[-1]
# Strictly increasing CDF support from first nonzero area onward.
usecdf=np.r_[True,np.diff(cdf)>0.]
sample_s=arc[usecdf];sample_cdf=cdf[usecdf]
# Because rejected bottom cells have zero mass, replace its zero endpoint with
# the first positive interval's start, not the foot.
sample_s[0]=arc[np.flatnonzero(dA>0)[0]]
def points(count):
 ss=np.interp(rngf.random(count),sample_cdf,sample_s)
 return rngf.random(count),ss,np.interp(ss,arc,rl)
def localroi(u0,s0,r0,radius):
 up=2*np.pi*max(r0,.012)/W
 ci=int(np.floor(u0*W-.5));ri=int(np.floor((margin+s0/domain)*HH-.5))
 halfu=int(np.ceil(radius/up))+1;halfv=int(np.ceil(radius/pitch_s))+1
 rawu=np.arange(ci-halfu,ci+halfu+1)
 rows=np.arange(max(0,ri-halfv),min(HH,ri+halfv+1))
 U=(rawu+.5-u0*W)*up
 V=(rows+.5-(margin+s0/domain)*HH)*pitch_s
 return np.ix_(rows,rawu%W),U[None,:],V[:,None]
def ellipse(U,V,a,b,ang,phase):
 u=(U*np.cos(ang)+V*np.sin(ang))/a
 v=(-U*np.sin(ang)+V*np.cos(ang))/b
 theta=np.arctan2(v,u)
 edge=1.+.14*np.cos(3*theta+phase)+.09*np.sin(5*theta-1.3*phase)
 return u,v,np.maximum(1.-(u*u+v*v)/(edge*edge),0.)
density_factor=surface_area/.0036
grain_counts=[max(1,int(round(n*density_factor))) for n in (1220,260,45)]
pore_count=max(1,int(round(99*density_factor)));scrape_count=max(1,int(round(13*density_factor)))
print(json.dumps({'scope':'unique authored curved field construction',
 'W':W,'H':HH,'surface_area_m2_proxy':surface_area,'grain_counts':grain_counts,
 'pores':pore_count,'scrapes':scrape_count,'not_source_measurement':True}),flush=True)
for j,count in enumerate(grain_counts):
 us,ss,rs=points(count)
 for u0,s0,r0 in zip(us,ss,rs):
  a=float(rngf.uniform(.00011,.00028) if j==0 else
          rngf.uniform(.00023,.00052) if j==1 else rngf.uniform(.00046,.00082))
  b=a*float(rngf.uniform(.53,.94));ang=float(rngf.uniform(-np.pi,np.pi));phase=float(rngf.uniform(-np.pi,np.pi))
  q,du,dv=localroi(u0,s0,r0,1.35*a);u,v,g=ellipse(du,dv,a,b,ang,phase)
  pale=bool(rngf.random()<.68)
  mineral=(np.array([.39,.27,.16],np.float32)*rngf.uniform(.80,1.14) if pale else
           np.array([.13,.080,.046],np.float32)*rngf.uniform(.83,1.17))
  h=float(rngf.uniform(.000023,.00007) if j==0 else rngf.uniform(.000050,.00015) if j==1 else rngf.uniform(.00008,.00019))
  kernel=g**.80*(.80+.20*np.sin(1.5*u+phase)**2)
  cover=np.clip(g**.70*(.54 if j==0 else .75),0.,.79).astype(np.float32)
  hf[q]+=(h*kernel).astype(np.float32)
  cf[q]=cf[q]*(1.-cover[:,:,None])+mineral[None,None,:]*cover[:,:,None]
  rf[q]=rf[q]*(1.-cover)+(.87 if pale else .76)*cover
print('Authored curved temper grain layer complete',flush=True)
us,ss,rs=points(pore_count)
for k,(u0,s0,r0) in enumerate(zip(us,ss,rs)):
 regular=k<int(pore_count*88/99)
 a=float(rngf.uniform(.00018,.00076) if regular else rngf.uniform(.00058,.00093))
 b=a*float(rngf.uniform(.46,.91));ang=float(rngf.uniform(-np.pi,np.pi));phase=float(rngf.uniform(-np.pi,np.pi))
 q,du,dv=localroi(u0,s0,r0,1.45*a);u,v,g=ellipse(du,dv,a,b,ang,phase)
 dep=float(rngf.uniform(.000065,.00025) if regular else rngf.uniform(.00020,.00040))
 hf[q]-=(dep*g**.68*(.76+.24*np.cos(2.8*u+phase)**2)).astype(np.float32)
 lip=np.exp(-((g-.12)/.10)**2)*(g>0.)*(.5+.5*np.sin(4.2*u+phase))**3
 hf[q]+=(.000023*lip).astype(np.float32)
 rf[q]=np.maximum(rf[q],.84*g)
us,ss,rs=points(scrape_count)
for u0,s0,r0 in zip(us,ss,rs):
 a=float(rngf.uniform(.00165,.0049));b=float(rngf.uniform(.00019,.00049))
 ang=float(rngf.uniform(-.48,.48));phase=float(rngf.uniform(-np.pi,np.pi))
 q,du,dv=localroi(u0,s0,r0,1.36*a)
 u=du*np.cos(ang)+dv*np.sin(ang);v=-du*np.sin(ang)+dv*np.cos(ang)
 U=u/a;V=(v-.21*b*np.sin(U*2.8+phase))/b
 tapered=np.maximum(1.-U*U,0.);cross=np.maximum(1.-V*V,0.)
 profile=tapered*cross*(.37+.63*np.maximum(np.sin(5.0*U+phase),0.))
 dep=float(rngf.uniform(.000055,.00016))
 hf[q]-=(dep*profile).astype(np.float32)
 raised=tapered*np.exp(-((V-.88)/.31)**2)*np.maximum(np.cos(U*5+phase),0.)**2
 hf[q]+=(.000027*raised).astype(np.float32)
 rf[q]=np.clip(rf[q]+.035*profile,0.,1.)
assert np.isfinite(hf).all() and np.isfinite(cf).all() and np.isfinite(rf).all()
# Two generated data images only, physically authored (not photographs).
# Linear intrinsic clay/mineral RGB + roughness A. Physical height uses a
# documented 2 mm encoding span and distance-scaled Bump. No light baked anywhere.
def data_image(name,p):
 im=bpy.data.images.new(name,width=W,height=HH,alpha=True,float_buffer=True,is_data=True)
 im.colorspace_settings.name='Non-Color';im.alpha_mode='CHANNEL_PACKED'
 im.pixels.foreach_set(p.ravel());im.update()
 return im
rgba=np.empty((HH,W,4),np.float32)
rgba[:,:,:3]=np.clip(cf,0.,1.);rgba[:,:,3]=np.clip(rf,0.,1.)
col_img=data_image('Unique global intrinsic clay RGB + roughness A',rgba)
height_range=[float(hf.min()),float(hf.max())]
enc=(hf/.002+.5)
rgba[:,:,:3]=enc[:,:,None];rgba[:,:,3]=1.
height_img=data_image('Unique global clay height / meters span 0.002',rgba)
del rgba,cf,rf,hf,enc
for mat in (mat0,mat1):
 nt=mat.node_tree;n=nt.nodes;links=nt.links
 bs,=[node for node in n if node.bl_idname=='ShaderNodeBsdfPrincipled']
 uvn=n.new('ShaderNodeUVMap');uvn.uv_map='ClaySurfaceGlobalField'
 tcol=n.new('ShaderNodeTexImage');tcol.image=col_img;tcol.extension='REPEAT';tcol.interpolation='Linear'
 th=n.new('ShaderNodeTexImage');th.image=height_img;th.extension='REPEAT';th.interpolation='Linear'
 links.new(uvn.outputs['UV'],tcol.inputs['Vector']);links.new(uvn.outputs['UV'],th.inputs['Vector'])
 mask=n.new('ShaderNodeAttribute');mask.attribute_name='clayExternalMask';fac=mask.outputs['Fac']
 src,=list(bs.inputs['Base Color'].links);original_color=src.from_socket;links.remove(src)
 mix=n.new('ShaderNodeMixRGB');mix.blend_type='MIX'
 links.new(fac,mix.inputs[0]);links.new(original_color,mix.inputs[1]);links.new(tcol.outputs['Color'],mix.inputs[2]);links.new(mix.outputs[0],bs.inputs['Base Color'])
 src,=list(bs.inputs['Roughness'].links);original_r=src.from_socket;links.remove(src)
 mixr=n.new('ShaderNodeMixRGB');mixr.blend_type='MIX'
 links.new(fac,mixr.inputs[0]);links.new(original_r,mixr.inputs[1]);links.new(tcol.outputs['Alpha'],mixr.inputs[2]);links.new(mixr.outputs[0],bs.inputs['Roughness'])
 # Use the existing actual shading normal outdoors, old normal map indoors.
 # Preserve the original coarse physical morphology and incisions; Bump adds
 # only generated sub-mm height response at the shader, no geometric claim.
 geom=n.new('ShaderNodeNewGeometry')
 src,=list(bs.inputs['Normal'].links);oldn=src.from_socket;links.remove(src)
 inv=n.new('ShaderNodeMath');inv.operation='SUBTRACT';inv.inputs[0].default_value=1.;links.new(fac,inv.inputs[1])
 sa=n.new('ShaderNodeVectorMath');sa.operation='SCALE';links.new(oldn,sa.inputs[0]);links.new(inv.outputs[0],sa.inputs['Scale'])
 sb=n.new('ShaderNodeVectorMath');sb.operation='SCALE';links.new(geom.outputs['Normal'],sb.inputs[0]);links.new(fac,sb.inputs['Scale'])
 add=n.new('ShaderNodeVectorMath');add.operation='ADD';links.new(sa.outputs['Vector'],add.inputs[0]);links.new(sb.outputs['Vector'],add.inputs[1])
 norm=n.new('ShaderNodeVectorMath');norm.operation='NORMALIZE';links.new(add.outputs['Vector'],norm.inputs[0])
 bump=n.new('ShaderNodeBump');bump.inputs['Distance'].default_value=.002
 links.new(fac,bump.inputs['Strength']);links.new(th.outputs['Color'],bump.inputs['Height'])
 links.new(norm.outputs['Vector'],bump.inputs['Normal']);links.new(bump.outputs['Normal'],bs.inputs['Normal'])
cut.update();bpy.context.view_layer.update()
print(json.dumps({'scope':'one curved coupon material diagnostic, original physical jar geometry unchanged',
 'unique_periodic_field':[W,HH],'height_range_m':height_range,'old_coarse_physical_marks_kept':True,
 'no_photo_no_lighting_no_ao_maps':True,'new_texture_maps_in_memory':2}),flush=True)
# One outer lip-only physical handwork trial, after the existing field is fully
# generated and attached so its geometry-derived coordinates and material stay unchanged.
# All dimensions and locations are authored visual choices. No photo measurement.
# Keep inner opening, lower neck joining line, body, foot, existing coarse cut geometry,
# texture attributes, intrinsic material, light, and camera otherwise unchanged.
rim_before=Y.copy()
rx,ry,rz=rim_before.T
rad=np.hypot(rx,ry);angle=np.arctan2(ry,rx)
# Smoothly connect to the existing outer rolled margin with no inner-wall movement.
rad_mask=smooth01((rad-.0390)/.0050)
z_mask=smooth01((rz-.2210)/.0070)
gate=rad_mask*z_mask
top_gate=smooth01((rz-.2280)/.0060)
# Irregular, non-repeating hand-formed arc segments. Radial/vertical movement
# depends on the actual local lip cross section and tapers out below the roll.
lobes=[(-2.48,.29,.00110,.00062),(-1.84,.21,-.00053,-.00045),
       (-1.12,.33,.00058,.00084),(-.57,.22,-.00082,-.00028),
       (.35,.31,.00088,.00040),(1.22,.25,-.00045,-.00057),
       (1.93,.40,.00074,.00052),(2.71,.23,-.00065,.00036)]
dr=np.zeros(len(Y),np.float64);dz=np.zeros(len(Y),np.float64)
# Broad restrained deviations of outer roll. Each irregular lobe has distinct size and sign.
for phi0,w,ar,az in lobes:
 u=((angle-phi0+np.pi)%(2*np.pi)-np.pi)/w
 k=np.maximum(1.-u*u,0.)**1.28
 dr+=ar*k
 dz+=az*k
# A softly rolled outer section, rather than one machine-precise repeating cylinder.
# Keep lower lip joining area unchanged and preserve the central inner aperture.
roll=np.exp(-((rz-.2325)/.0060)**2)
dr*=gate*(.68+.32*roll);dz*=gate*top_gate
# Three localized small irregular losses on the exposed lip. These are physically
# cut into the existing rounded surface, not painted dark or white outlines.
nicks=[(-2.04,.2332,.0027,.00165,.00050,.64),
       (-.91,.2351,.0024,.00155,.00062,2.3),
       (1.01,.2307,.0030,.0018,.00068,-.8)]
for phi0,zc,a,b,dep,phase in nicks:
 u=((angle-phi0+np.pi)%(2*np.pi)-np.pi)*.050/a
 v=(rz-zc)/b
 th=np.arctan2(v,u);edge=1.+.13*np.sin(3*th+phase)+.08*np.cos(5*th-phase)
 q=(u*u+v*v)/(edge*edge)
 k=np.maximum(1.-q,0.)**.93
 # The shape loss is distinctly non-circular and shallow, and doesn't reach inner aperture.
 dr-=dep*gate*k
 dz-=.52*dep*gate*top_gate*k
dr[abs(dr)<1e-10]=0.;dz[abs(dz)<1e-10]=0.
touched=(dr!=0.)|(dz!=0.)
rim_after=np.column_stack((rx+dr*rx/np.maximum(rad,1e-9),ry+dr*ry/np.maximum(rad,1e-9),rz+dz))
assert np.any(touched) and np.isfinite(rim_after).all()
assert np.array_equal(rim_after[~touched],rim_before[~touched])
assert np.array_equal(rim_after[rad<=.0390],rim_before[rad<=.0390])
assert np.array_equal(rim_after[rz<=.2210],rim_before[rz<=.2210])
# Simple preview sanity only, not a mathematical manufacturing or collision certificate.
assert np.max(np.linalg.norm(rim_after-rim_before,axis=1))<.0024
# Update existing smooth shading normals only for vertices reached by local lip deformation.
normal_ids=np.unique(F[np.any(touched[F],axis=1)])
touch=np.zeros(len(Y),np.bool_);touch[normal_ids]=True
ff=F[np.any(touch[F],axis=1)]
def rim_geometric_sums(P,faces):
 c=np.cross(P[faces[:,1]]-P[faces[:,0]],P[faces[:,2]]-P[faces[:,0]])
 out=np.zeros((len(P),3),np.float64)
 for k in range(3):np.add.at(out,faces[:,k],c)
 return out[normal_ids]
oldg=rim_geometric_sums(rim_before,ff);newg=rim_geometric_sums(rim_after,ff)
oldg/=np.maximum(np.linalg.norm(oldg,axis=1),1e-12)[:,None]
newg/=np.maximum(np.linalg.norm(newg,axis=1),1e-12)[:,None]
rimnorm=VN.copy();newv=rimnorm[normal_ids]+newg-oldg
newv/=np.maximum(np.linalg.norm(newv,axis=1),1e-12)[:,None]
rimnorm[normal_ids]=newv.astype(np.float32)
cut.vertices.foreach_set('co',rim_after.astype(np.float32).ravel());cut.update()
cut.normals_split_custom_set_from_vertices(rimnorm.tolist());bpy.context.view_layer.update()
print(json.dumps({'scope':'one authored outer lip physical handwork trial; field and other geometry unchanged',
 'irregular_outer_arcs':len(lobes),'local_outer_wear_nicks':len(nicks),
 'moved_vertices':int(touched.sum()),'max_motion_m':float(np.max(np.linalg.norm(rim_after-rim_before,axis=1))),
 'inner_opening_and_lower_neck_untouched':True,'source_field_before_geometry_change':True,
 'no_source_photo_or_colour_change':True}),flush=True)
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
print(json.dumps({'scope':'one actual 320 full B camera of identical curved-coupon field; jar art HOLD until judged','same_curved_field_generator':True,'existing_coarse_physical_shape_unchanged':True,'field_dimensions':[W,HH],'image':out.name,'sha256':sha(out),'elapsed_s':time.monotonic()-t,'size':size,'material_target_faces':22045}),flush=True)

