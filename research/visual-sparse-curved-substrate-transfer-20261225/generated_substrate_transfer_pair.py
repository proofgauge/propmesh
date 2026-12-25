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
out=Path(args[1]).resolve();outB=Path(args[2]).resolve();size=320
assert len(args)==3 and out!=outB and out.parent.is_dir() and outB.parent.is_dir() and not out.exists() and not outB.exists()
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
wear_matrix=cf.copy()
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
# One sparse transferred substrate exposure field. Baseline cf/hf/rf remain
# unchanged for A. B modifies only actual authored loss sites on the outer body.
# The physical medium loss and hard cap/pullout heights go to mesh, never doubled
# in the bump map. New material colour/roughness are from buried ellipsoid exposure.
rng_wear=np.random.default_rng(20270111)
cf_wear=cf.copy();rf_wear=rf.copy();hf_wear=hf.copy()
wear_delta=np.zeros((HH,W),np.float32)
sites=[]
attempt=0
while len(sites)<40 and attempt<10000:
 attempt+=1
 u0=float(rng_wear.random());zc=float(rng_wear.uniform(.060,.164))
 s0=float(np.interp(zc,zgrid,arc));r0=float(np.interp(s0,arc,rl))
 # Avoid the retained existing physical marks, and avoid a regularly repeated grid.
 phi0=u0*2*np.pi-np.pi
 if any((zc-oldz)**2+(.5*(r0+oldr)*((phi0-oldphi+np.pi)%(2*np.pi)-np.pi))**2<(oldmajor+.0034)**2 for kind,oldz,oldphi,oldr,oldmajor,oldminor,depth,ang,bend,phase in marks):continue
 if any((s0-t[1])**2+(.5*(r0+t[2])*2*np.pi*((u0-t[0]+.5)%1.-.5))**2<.0062**2 for t in sites):continue
 k=len(sites)
 if k%4<3:
  a=float(rng_wear.uniform(.00086,.00195));b=a*float(rng_wear.uniform(.45,.83));ang=float(rng_wear.uniform(-np.pi,np.pi))
 else:
  a=float(rng_wear.uniform(.00146,.00205));b=float(rng_wear.uniform(.00034,.00057));ang=float(rng_wear.uniform(-.80,.80))
 phase=float(rng_wear.uniform(-np.pi,np.pi));dep=float(rng_wear.uniform(.00022,.00057))
 sites.append((u0,s0,r0,zc,a,b,ang,phase,dep,k))
assert len(sites)==40
# Diagnostic framing is chosen now by coordinate-only nearest-site distance
# to a fixed front/body point, before either A/B image exists, not by the photo.
view_site=min(sites,key=lambda t:((t[0]-.25+.5)%1.-.5)**2*(2*np.pi*.09)**2+(t[3]-.118)**2)
hard_count=0;lost_count=0
for u0,s0,r0,zc,a,b,ang,phase,dep,k in sites:
 q,du,dv=localroi(u0,s0,r0,1.5*a)
 U,V,g=ellipse(du,dv,a,b,ang,phase)
 broken=.63+.37*np.sin(2.4*U+.8*V+phase)**2
 if k%4==3:broken*=.45+.55*np.maximum(np.sin(4.8*U+phase),0.)
 loss=dep*g**.88*broken
 wear_delta[q]-=loss.astype(np.float32)
 expose=smooth01((loss-.000035)/.00013).astype(np.float32)
 cf_wear[q]=cf_wear[q]*(1.-expose[:,:,None])+wear_matrix[q]*expose[:,:,None]
 rf_wear[q]=rf_wear[q]*(1.-expose)+.87*expose
 # Existing fine surface relief has partly been physically removed here; leave
 # a quieter micro-matrix, and keep the original complete field elsewhere.
 # DO NOT add the new medium loss/caps to the bump height map.
 hf_wear[q]*=(1.-.50*expose)
 for j in range(7 if k%4<3 else 5):
  tx,ty=rng_wear.uniform(-.86,.86,2)
  if tx*tx+ty*ty>.90:continue
  gx=tx*a*np.cos(ang)-ty*b*np.sin(ang);gy=tx*a*np.sin(ang)+ty*b*np.cos(ang)
  ra=float(rng_wear.uniform(.00023,.00063));rb=ra*float(rng_wear.uniform(.56,.89))
  rv=float(rng_wear.uniform(.00011,.00031));burden=rv+float(rng_wear.uniform(.000045,.00042))
  th=float(rng_wear.uniform(-np.pi,np.pi))
  xx=(du-gx)*np.cos(th)+(dv-gy)*np.sin(th);yy=-(du-gx)*np.sin(th)+(dv-gy)*np.cos(th)
  hor=(xx/ra)**2+(yy/rb)**2;radial=np.maximum(1.-hor,0.)
  topdepth=burden-rv*np.sqrt(radial);bottomdepth=burden+rv*np.sqrt(radial)
  sect=np.maximum(1.-hor-((loss-burden)/rv)**2,0.)
  visible=(radial>0.)&(loss>topdepth)&(loss<bottomdepth)&(expose>0.)
  cover=(smooth01(sect/.35)*expose*visible).astype(np.float32)
  if not np.any(cover>1e-5):continue
  if rng_wear.random()<.28:
   wear_delta[q]-=(float(rng_wear.uniform(.00009,.00021))*cover).astype(np.float32)
   rf_wear[q]=np.maximum(rf_wear[q],.86*cover);lost_count+=1
  else:
   wear_delta[q]+=(np.minimum(np.maximum(loss-topdepth,0.),.00018)*cover).astype(np.float32)
   pale=bool(rng_wear.random()<.67)
   mineral=(np.array([.39,.27,.16],np.float32)*rng_wear.uniform(.79,1.05) if pale else
            np.array([.13,.080,.046],np.float32)*rng_wear.uniform(.85,1.14))
   cov=.78*cover
   cf_wear[q]=cf_wear[q]*(1.-cov[:,:,None])+mineral[None,None,:]*cov[:,:,None]
   rf_wear[q]=rf_wear[q]*(1.-cov)+(.87 if pale else .77)*cov
   hard_count+=1
wear_delta=np.clip(wear_delta,-.00090,0.)
del wear_matrix
print(json.dumps({'scope':'sparse independently authored 40-site wear transfer candidate',
 'site_count':len(sites),'hard_exposed_cross_sections':hard_count,'aggregate_pullouts':lost_count,
 'selected_camera_center_u_z':[float(view_site[0]),float(view_site[3])],
 'medium_height_only_mesh':True,'no_double_bump':True,'no_photo':True}),flush=True)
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
# Inner mouth / neck clay continuity trial only. The complete old exterior
# field and old exterior mask above are unchanged. Separate authored RNG and
# periodic map for a quieter inside finish. No real interior photo/measurement.
rng_inside=np.random.default_rng(20270107)
IW,IH=1024,512
zstart=.156;zend=.245;zspan=zend-zstart
# Use actual old inward-facing vertices for an approximate local surface radius.
# This controls local mineral feature width only; the existing mesh is not changed.
izg=np.linspace(zstart,zend,129);irad=np.full(129,np.inf)
inside_sample=(ext_align<-.25)&(zz>=zstart)&(zz<=zend)
ibin=np.clip(np.rint((zz[inside_sample]-zstart)/zspan*128).astype(np.int32),0,128)
np.minimum.at(irad,ibin,Rxy[inside_sample]);good=np.isfinite(irad)
assert good.any()
irad=gaussian_filter1d(np.interp(izg,izg[good],irad[good]),.8,mode='nearest')
irad=np.maximum(irad,.018)
# Explicit inside-facing, gently faded upper-neck mask. It is zero on outward faces,
# and nested under the existing exterior mix, so the exterior field remains intact.
inner_mask=(smooth01((-ext_align-.035)/.34)*smooth01((zz-.165)/.033)).astype(np.float32)
inner_mask[ext_align>=-.035]=0.
a=cut.attributes.new(name='clayInnerUpperMask',type='FLOAT',domain='POINT')
a.data.foreach_set('value',inner_mask)
# One distinct cylindrical inner surface coordinate, no tiles from exterior/coupon.
iu=(np.arctan2(Y[:,1],Y[:,0])+np.pi)/(2*np.pi)
iv=np.clip((zz-zstart)/zspan,.015,.985)
inner_uv=np.column_stack((iu,iv)).astype(np.float32)[F]
seami=inner_uv[:,:,0].max(axis=1)-inner_uv[:,:,0].min(axis=1)>.5
inner_uv[seami,:,0]+=(inner_uv[seami,:,0]<.5).astype(np.float32)
inlayer=cut.uv_layers.new(name='ClayInsideUniqueField')
inlayer.uv.foreach_set('vector',inner_uv.reshape(-1,2).ravel())
cut.uv_layers.active_index=0;cut.uv_layers[0].active_render=True
def inner_noise(h,w,sigma):
 a=rng_inside.standard_normal((h,w),dtype=np.float32)
 gaussian_filter(a,sigma,mode='wrap',output=a)
 a-=a.mean();a/=max(float(a.std()),1e-7)
 if (h,w)!=(IH,IW):
  a=zoom(a,(IH/h,IW/w),order=3,mode='grid-wrap',grid_mode=True,prefilter=False)
  a-=a.mean();a/=max(float(a.std()),1e-7)
 return a
# Shared type of intrinsic clay, calmer authentic-looking inside finish is an
# authored choice, not a historical interior finish claim.
a0=inner_noise(16,32,.9);a1=inner_noise(64,128,.75);a2=inner_noise(256,512,.6)
ih=.000075*a0+.000035*a1+.000017*a2
ic=(1.+np.clip(.044*a0+.035*a1+.016*a2,-.12,.12)[:,:,None])*np.array([.29,.128,.060],np.float32)[None,None,:]
ir=np.clip(.79+.025*a1+.016*a2,.73,.89)
del a0,a1,a2
def iroi(u,s,r,width):
 du=2*np.pi*r/IW;dv=zspan/IH
 col=int(np.floor(u*IW-.5));row=int(np.floor((s-zstart)/zspan*IH-.5))
 hu=int(np.ceil(width/du))+1;hv=int(np.ceil(width/dv))+1
 C=np.arange(col-hu,col+hu+1);R=np.arange(max(0,row-hv),min(IH,row+hv+1))
 U=(C+.5-u*IW)*du;V=(R+.5-(s-zstart)/zspan*IH)*dv
 return np.ix_(R,C%IW),U[None,:],V[:,None]
def ipoints(n):
 zc=rng_inside.uniform(zstart+.001,zend-.001,n);u=rng_inside.random(n)
 return zip(u,zc,np.interp(zc,izg,irad))
# Unique inner temper and pores, somewhat less relief than the independent
# external coupon, with original mineral family (not source sampled colours).
icounts=(3600,780,135);ipores=260;iscrapes=37
for j,Ns in enumerate(icounts):
 for u0,z0,r0 in ipoints(Ns):
  a=float(rng_inside.uniform(.00011,.00028) if j==0 else rng_inside.uniform(.00023,.00052) if j==1 else rng_inside.uniform(.00046,.00082))
  b=a*float(rng_inside.uniform(.53,.94));ang=float(rng_inside.uniform(-np.pi,np.pi));phase=float(rng_inside.uniform(-np.pi,np.pi))
  q,du,dv=iroi(u0,z0,r0,1.35*a);u,v,g=ellipse(du,dv,a,b,ang,phase)
  pale=bool(rng_inside.random()<.68)
  mineral=(np.array([.39,.27,.16],np.float32)*rng_inside.uniform(.80,1.14) if pale else np.array([.13,.080,.046],np.float32)*rng_inside.uniform(.83,1.17))
  h=float(rng_inside.uniform(.000018,.00005) if j==0 else rng_inside.uniform(.00004,.00010) if j==1 else rng_inside.uniform(.00006,.00014))
  kern=g**.8*(.8+.2*np.sin(1.5*u+phase)**2)
  cover=np.clip(g**.7*(.48 if j==0 else .64),0.,.70).astype(np.float32)
  ih[q]+=(h*kern).astype(np.float32)
  ic[q]=ic[q]*(1.-cover[:,:,None])+mineral[None,None,:]*cover[:,:,None]
  ir[q]=ir[q]*(1.-cover)+(.84 if pale else .76)*cover
for u0,z0,r0 in ipoints(ipores):
 a=float(rng_inside.uniform(.00018,.00064));b=a*float(rng_inside.uniform(.46,.91))
 ang=float(rng_inside.uniform(-np.pi,np.pi));phase=float(rng_inside.uniform(-np.pi,np.pi))
 q,du,dv=iroi(u0,z0,r0,1.45*a);u,v,g=ellipse(du,dv,a,b,ang,phase)
 dep=float(rng_inside.uniform(.00005,.00019))
 ih[q]-=(dep*g**.68*(.76+.24*np.cos(2.8*u+phase)**2)).astype(np.float32)
 ir[q]=np.maximum(ir[q],.82*g)
for u0,z0,r0 in ipoints(iscrapes):
 a=float(rng_inside.uniform(.00165,.0041));b=float(rng_inside.uniform(.00019,.00042))
 ang=float(rng_inside.uniform(-.48,.48));phase=float(rng_inside.uniform(-np.pi,np.pi))
 q,du,dv=iroi(u0,z0,r0,1.36*a);u=du*np.cos(ang)+dv*np.sin(ang);v=-du*np.sin(ang)+dv*np.cos(ang)
 U=u/a;V=(v-.21*b*np.sin(U*2.8+phase))/b
 profile=np.maximum(1.-U*U,0.)*np.maximum(1.-V*V,0.)*(.37+.63*np.maximum(np.sin(5*U+phase),0.))
 ih[q]-=(float(rng_inside.uniform(.000045,.00011))*profile).astype(np.float32)
 ir[q]=np.clip(ir[q]+.025*profile,0.,1.)
assert np.isfinite(ih).all() and np.isfinite(ic).all() and np.isfinite(ir).all()
def inner_data_image(name,p):
 im=bpy.data.images.new(name,width=IW,height=IH,alpha=True,float_buffer=True,is_data=True)
 im.colorspace_settings.name='Non-Color';im.alpha_mode='CHANNEL_PACKED';im.pixels.foreach_set(p.ravel());im.update()
 return im
pa=np.empty((IH,IW,4),np.float32)
pa[:,:,:3]=np.clip(ic,0.,1.);pa[:,:,3]=np.clip(ir,0.,1.)
inner_color=inner_data_image('Unique inner clay RGB + roughness',pa)
pa[:,:,:3]=(ih/.002+.5)[:,:,None];pa[:,:,3]=1.
inner_height=inner_data_image('Unique upper inner neck height 2mm span',pa)
del pa,ic,ih,ir
print(json.dumps({'scope':'one independently authored upper inner clay field',
 'inner_field':[IW,IH],'inner_grain_counts':list(icounts),'pores':ipores,'scrapes':iscrapes,
 'existing_outside_mask_and_field_retained':True,'inner_finish_not_source_measurement':True,
 'outward_faces_mask_zero':True}),flush=True)
for mat in (mat0,mat1):
 nt=mat.node_tree;n=nt.nodes;links=nt.links
 bs,=[node for node in n if node.bl_idname=='ShaderNodeBsdfPrincipled']
 uvn=n.new('ShaderNodeUVMap');uvn.uv_map='ClaySurfaceGlobalField'
 tcol=n.new('ShaderNodeTexImage');tcol.image=col_img;tcol.extension='REPEAT';tcol.interpolation='Linear'
 th=n.new('ShaderNodeTexImage');th.image=height_img;th.extension='REPEAT';th.interpolation='Linear'
 links.new(uvn.outputs['UV'],tcol.inputs['Vector']);links.new(uvn.outputs['UV'],th.inputs['Vector'])
 mask=n.new('ShaderNodeAttribute');mask.attribute_name='clayExternalMask';fac=mask.outputs['Fac']
 # Inner branch remains under the unchanged exterior blend.
 imask=n.new('ShaderNodeAttribute');imask.attribute_name='clayInnerUpperMask';infac=imask.outputs['Fac']
 uvi=n.new('ShaderNodeUVMap');uvi.uv_map='ClayInsideUniqueField'
 tc_in=n.new('ShaderNodeTexImage');tc_in.image=inner_color;tc_in.extension='REPEAT';tc_in.interpolation='Linear'
 th_in=n.new('ShaderNodeTexImage');th_in.image=inner_height;th_in.extension='REPEAT';th_in.interpolation='Linear'
 links.new(uvi.outputs['UV'],tc_in.inputs['Vector']);links.new(uvi.outputs['UV'],th_in.inputs['Vector'])
 src,=list(bs.inputs['Base Color'].links);original_color=src.from_socket;links.remove(src)
 inmix=n.new('ShaderNodeMixRGB');inmix.blend_type='MIX'
 links.new(infac,inmix.inputs[0]);links.new(original_color,inmix.inputs[1]);links.new(tc_in.outputs['Color'],inmix.inputs[2]);original_color=inmix.outputs[0]
 mix=n.new('ShaderNodeMixRGB');mix.blend_type='MIX'
 links.new(fac,mix.inputs[0]);links.new(original_color,mix.inputs[1]);links.new(tcol.outputs['Color'],mix.inputs[2]);links.new(mix.outputs[0],bs.inputs['Base Color'])
 src,=list(bs.inputs['Roughness'].links);original_r=src.from_socket;links.remove(src)
 inrough=n.new('ShaderNodeMixRGB');inrough.blend_type='MIX'
 links.new(infac,inrough.inputs[0]);links.new(original_r,inrough.inputs[1]);links.new(tc_in.outputs['Alpha'],inrough.inputs[2]);original_r=inrough.outputs[0]
 mixr=n.new('ShaderNodeMixRGB');mixr.blend_type='MIX'
 links.new(fac,mixr.inputs[0]);links.new(original_r,mixr.inputs[1]);links.new(tcol.outputs['Alpha'],mixr.inputs[2]);links.new(mixr.outputs[0],bs.inputs['Roughness'])
 # Use the existing actual shading normal outdoors, old normal map indoors.
 # Preserve the original coarse physical morphology and incisions; Bump adds
 # only generated sub-mm height response at the shader, no geometric claim.
 geom=n.new('ShaderNodeNewGeometry')
 src,=list(bs.inputs['Normal'].links);oldn=src.from_socket;links.remove(src)
 iinv=n.new('ShaderNodeMath');iinv.operation='SUBTRACT';iinv.inputs[0].default_value=1.;links.new(infac,iinv.inputs[1])
 isa=n.new('ShaderNodeVectorMath');isa.operation='SCALE';links.new(oldn,isa.inputs[0]);links.new(iinv.outputs[0],isa.inputs['Scale'])
 isb=n.new('ShaderNodeVectorMath');isb.operation='SCALE';links.new(geom.outputs['Normal'],isb.inputs[0]);links.new(infac,isb.inputs['Scale'])
 iadd=n.new('ShaderNodeVectorMath');iadd.operation='ADD';links.new(isa.outputs['Vector'],iadd.inputs[0]);links.new(isb.outputs['Vector'],iadd.inputs[1])
 inorm=n.new('ShaderNodeVectorMath');inorm.operation='NORMALIZE';links.new(iadd.outputs['Vector'],inorm.inputs[0])
 ibump=n.new('ShaderNodeBump');ibump.inputs['Distance'].default_value=.002
 links.new(infac,ibump.inputs['Strength']);links.new(th_in.outputs['Color'],ibump.inputs['Height'])
 links.new(inorm.outputs['Vector'],ibump.inputs['Normal']);oldn=ibump.outputs['Normal']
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
# One hand-compressed shoulder/neck join method: remove the TWO prior stacked
# author-created grooves and replace by one shallow broadly pressed transition
# with irregular retained sections of the genuine formed seam. This takes place
# AFTER the full old material/UV/height fields were generated and attached.
# No photo locations/dimensions are copied. Aperture, rolled lip, lower body/foot
# and all mineral/colour fields remain unchanged. The current upper normal
# method then follows the new local physical geometry.
join_before=Y.copy()
px,py,pz=P.T;pr=np.hypot(px,py);pp=np.arctan2(py,px)
# The first seam was a linear radial addition in the inherited hand-form map.
# Carry exactly that known authored contribution through the same two midpoint
# subdivisions, leaving all other shaping and field inputs undisturbed.
jz=.196+.00085*np.sin(pp+.7)+.0005*np.sin(3*pp-.4)
d1=-.00075*np.exp(-((pz-jz)/.0020)**2)*(.60+.27*np.cos(2*pp+.8)+.13*np.cos(5*pp))
D1=np.column_stack((np.where(pr>.008,px*d1/np.maximum(pr,.008),0.),
                    np.where(pr>.008,py*d1/np.maximum(pr,.008),0.),
                    np.zeros(len(P),np.float64)))
ff=l.reshape(-1,3).astype(np.int32)
for lev in range(2):
 e=np.stack((ff[:,[0,1]],ff[:,[1,2]],ff[:,[2,0]]),axis=1).reshape(-1,2);e.sort(axis=1)
 unique,inv=np.unique(e,axis=0,return_inverse=True)
 mid=inv.astype(np.int32).reshape(-1,3)+len(D1)
 a,b,c=ff.T;ab,bc,ca=mid.T
 ff=np.stack((np.stack((a,ab,ca),axis=1),np.stack((ab,b,bc),axis=1),
              np.stack((ca,bc,c),axis=1),np.stack((ab,bc,ca),axis=1)),axis=1).reshape(-1,3)
 D1=np.concatenate((D1,(D1[unique[:,0]]+D1[unique[:,1]])*.5),axis=0)
assert np.array_equal(ff,F) and len(D1)==len(join_before)
# The second authored physical_marks() seam used pre-incision X. Remove only
# its groove/ridge component; independent physical tool cuts remain present.
xx,xy,xz=X.astype(np.float64).T;xr=np.hypot(xx,xy);xp=np.arctan2(xy,xx)
seam0=.196+.00085*np.sin(xp+.7)+.00055*np.sin(3*xp-.4)
old_gate=smooth01((.50+.38*np.sin(2*xp+.1)+.24*np.cos(5*xp+.8)-.15)/.45)
tt=(xz-seam0)/.0019
old_groove=.00095*old_gate*np.maximum(1.-tt*tt,0.)**.85
old_ridge=.00022*old_gate*np.exp(-((xz-(seam0-.0024))/.00085)**2)
old_second=-old_groove+old_ridge
D2=np.column_stack((np.where(xr>.008,xx*old_second/np.maximum(xr,.008),0.),
                    np.where(xr>.008,xy*old_second/np.maximum(xr,.008),0.),
                    np.zeros(len(X),np.float64)))
base_join=join_before-D1-D2
br=np.hypot(base_join[:,0],base_join[:,1]);bp=np.arctan2(base_join[:,1],base_join[:,0])
bz=base_join[:,2]
# Smooth compressed/welded-in-clay transition. A faint broader joined region
# remains across the construction line, and only unequal authored arc sections
# show a shallow, softened trace of the tool/hand pressure. Do not make a
# mathematically clean ring or completely erase the real-vessel-type neck line.
trace=np.zeros(len(Y),np.float64)
# center azimuth, arc half-width in radians, shallow retained trace (m).
# Distinct uneven arcs and no copied reference locations.
for center,width,dep in [(-2.73,.65,.00044),(-1.67,.42,.00037),(-.80,.57,.00048),
                         (.42,.37,.00031),(1.29,.61,.00043),(2.17,.47,.00034)]:
 u=((bp-center+np.pi)%(2*np.pi)-np.pi)/width
 trace=np.maximum(trace,dep*np.maximum(1.-u*u,0.)**1.45)
# Slightly wandering single join center, with blended-in smooth clay transition.
join_z=.196+.00071*np.sin(bp+.45)+.00034*np.cos(3*bp-.72)+.00018*np.sin(7*bp+.3)
broad=-.00012*np.exp(-((bz-join_z)/.0048)**2)
fine=-trace*np.exp(-((bz-join_z)/.00155)**2)
# A small shoulder of pressed clay is localized to the remaining traces,
# not a second continuous raised ring.
pressed=.15*trace*np.exp(-((bz-(join_z-.0022))/.00124)**2)
dr=(broad+fine+pressed)*smooth01((br-.008)/.010)
Dnew=np.column_stack((dr*base_join[:,0]/np.maximum(br,.008),
                      dr*base_join[:,1]/np.maximum(br,.008),
                      np.zeros(len(Y),np.float64)))
# Bound and taper the intervention to the existing neck-shoulder joining zone.
support=smooth01((bz-.181)/.008)*smooth01((.211-bz)/.008)
change=(-D1-D2+Dnew)*support[:,None]
change[np.linalg.norm(change,axis=1)<1e-10]=0.
# Native C/D endpoint mean, one float32 rounding.
C0=join_before.astype(np.float32);D0=(join_before+change).astype(np.float32)
mid=((C0.astype(np.float64)+D0.astype(np.float64))*.5).astype(np.float32)
hit=np.any(mid!=C0,axis=1);Y=join_before.copy();Y[hit]=mid[hit]
change=Y-join_before
assert np.array_equal(Y.astype(np.float32),mid)
del C0,D0,mid
assert hit.any() and np.isfinite(Y).all() and np.array_equal(Y[~hit],join_before[~hit])
assert np.array_equal(Y[(bz<=.181)|(bz>=.211)],join_before[(bz<=.181)|(bz>=.211)])
assert np.max(np.linalg.norm(change,axis=1))<.0024
# Both connected inner/outer surfaces have the same small radial seam correction.
# Adjust local shaded normals to the real edited surface response; existing UV
# and material attributes remain at the original vertex locations.
tids=np.unique(F[np.any(hit[F],axis=1)])
tmask=np.zeros(len(Y),np.bool_);tmask[tids]=True
localF=F[np.any(tmask[F],axis=1)]
def joinsums(pos,faces):
 c=np.cross(pos[faces[:,1]]-pos[faces[:,0]],pos[faces[:,2]]-pos[faces[:,0]])
 a=np.zeros_like(pos,dtype=np.float64)
 for k in range(3):np.add.at(a,faces[:,k],c)
 return a[tids]
go=joinsums(join_before,localF);gn=joinsums(Y,localF)
go/=np.maximum(np.linalg.norm(go,axis=1),1e-12)[:,None]
gn/=np.maximum(np.linalg.norm(gn,axis=1),1e-12)[:,None]
nv=VN[tids]+gn-go;nv/=np.maximum(np.linalg.norm(nv,axis=1),1e-12)[:,None]
VN[tids]=nv.astype(np.float32)
cut.vertices.foreach_set('co',Y.astype(np.float32).ravel());cut.update()
cut.normals_split_custom_set_from_vertices(VN.tolist());bpy.context.view_layer.update()
print(json.dumps({'scope':'one fixed 50 percent C-D native endpoint midpoint',
 'local_moved_vertices':int(hit.sum()),'max_local_motion_m':float(np.max(np.linalg.norm(change,axis=1))),
 'C_D_endpoint_midpoint_fixed':True,
 'aperture_rim_body_foot_outside_range_unchanged':True,
 'prior_colour_height_UV_field_and_lighting_unchanged':True,'no_photo_or_historical_measurement_claim':True}),flush=True)
# One structurally motivated normal-layer replacement, local to the outer rolled
# rim and upper neck. Old A/B established a normal/shading-system source of
# regular axial/radial stripes, without isolating supplied normals from Bump.
# No positions, faces, field values, intrinsic colours, roughness, UV or lights
# change. Leave the body and distinct inner clay material/normal setup intact.
region_z=smooth01((zz-.181)/.017)
region_out=np.maximum(smooth01((ext_align+.03)/.34),top)
# The real inner-facing wall must retain its approved interior material.
region=region_z*region_out*smooth01((ext_align+.38)/.35)
region=region.astype(np.float32)
region[region<1e-8]=0.
assert np.any(region>0) and np.all(region[ext_align<=-.38]==0.)
attr=cut.attributes.new(name='upperOuterIsotropicNormals',type='FLOAT',domain='POINT')
attr.data.foreach_set('value',region)
# Locally transition from supplied split normals toward real smooth geometric
# normals from unchanged triangles. Compute the physical vertex-face response
# for touched vertices and their adjacent faces; original body/inside normals
# are exactly retained where region=0. This is still a shading diagnostic,
# not a geometry edit or a manufacturing/collision claim.
use=np.flatnonzero(region>0)
touch=np.zeros(len(Y),np.bool_);touch[use]=True
nearF=F[np.any(touch[F],axis=1)]
cross=np.cross(Y[nearF[:,1]]-Y[nearF[:,0]],Y[nearF[:,2]]-Y[nearF[:,0]])
sums=np.zeros_like(Y,dtype=np.float64)
for k in range(3):np.add.at(sums,nearF[:,k],cross)
g=sums[use];g/=np.maximum(np.linalg.norm(g,axis=1),1e-12)[:,None]
vnew=VN.copy()
gblend=VN[use]*(1.-region[use,None])+g*region[use,None]
gblend/=np.maximum(np.linalg.norm(gblend,axis=1),1e-12)[:,None]
vnew[use]=gblend.astype(np.float32)
cut.normals_split_custom_set_from_vertices(vnew.tolist());cut.update();bpy.context.view_layer.update()
for material_ in (mat0,mat1):
 nt=material_.node_tree;n=nt.nodes;links=nt.links
 bs,=[node for node in n if node.bl_idname=='ShaderNodeBsdfPrincipled']
 prev,=list(bs.inputs['Normal'].links);oldnormal=prev.from_socket;links.remove(prev)
 local=n.new('ShaderNodeAttribute');local.attribute_name='upperOuterIsotropicNormals';w=local.outputs['Fac']
 geo=n.new('ShaderNodeNewGeometry');coord=n.new('ShaderNodeTexCoord')
 # Object coordinates in the same meter-scale native jar convention.
 # Independent isotropic 3D microgrit at characteristic ~0.7 mm and ~0.24 mm;
 # sparse pore centres are depressions at the same tiny physical microrelief scale.
 # No patterned UV derivatives, copied texture, intrinsic colour or AO change.
 def noise(scale,detail,rough):
  sh=n.new('ShaderNodeTexNoise');sh.noise_dimensions='3D'
  sh.inputs['Scale'].default_value=scale;sh.inputs['Detail'].default_value=detail;sh.inputs['Roughness'].default_value=rough
  links.new(coord.outputs['Object'],sh.inputs['Vector'])
  return sh.outputs['Fac']
 def mathnode(op,a,b):
  sh=n.new('ShaderNodeMath');sh.operation=op
  for i,v in enumerate((a,b)):
   if isinstance(v,(int,float)):sh.inputs[i].default_value=v
   else:links.new(v,sh.inputs[i])
  return sh.outputs[0]
 coarse=noise(1500.,1.8,.56);fine=noise(4200.,1.1,.51)
 vor=n.new('ShaderNodeTexVoronoi');vor.voronoi_dimensions='3D';vor.feature='F1';vor.distance='EUCLIDEAN'
 vor.inputs['Scale'].default_value=1050.
 links.new(coord.outputs['Object'],vor.inputs['Vector'])
 pore=mathnode('MULTIPLY',mathnode('MAXIMUM',mathnode('SUBTRACT',.22,vor.outputs['Distance']),0.),1./.22)
 pore=mathnode('POWER',pore,1.5)
 ht=mathnode('SUBTRACT',mathnode('ADD',mathnode('MULTIPLY',coarse,.62),mathnode('MULTIPLY',fine,.28)),mathnode('MULTIPLY',pore,.22))
 newb=n.new('ShaderNodeBump');newb.label='Outer lip physical-scale isotropic 3D microrelief'
 newb.inputs['Strength'].default_value=1.;newb.inputs['Distance'].default_value=.00010
 links.new(ht,newb.inputs['Height']);links.new(geo.outputs['Normal'],newb.inputs['Normal'])
 inv=mathnode('SUBTRACT',1.,w)
 aa=n.new('ShaderNodeVectorMath');aa.operation='SCALE';links.new(oldnormal,aa.inputs[0]);links.new(inv,aa.inputs['Scale'])
 bb=n.new('ShaderNodeVectorMath');bb.operation='SCALE';links.new(newb.outputs['Normal'],bb.inputs[0]);links.new(w,bb.inputs['Scale'])
 add=n.new('ShaderNodeVectorMath');add.operation='ADD';links.new(aa.outputs['Vector'],add.inputs[0]);links.new(bb.outputs['Vector'],add.inputs[1])
 nn=n.new('ShaderNodeVectorMath');nn.operation='NORMALIZE';links.new(add.outputs['Vector'],nn.inputs[0]);links.new(nn.outputs['Vector'],bs.inputs['Normal'])
print(json.dumps({'scope':'one outer upper-neck/rim normal replacement trial',
 'normal_blend_vertices':int(len(use)),'object_space_noise_scales_per_m':[1500,4200],
 'object_space_pore_scale_per_m':1050,'bump_distance_m':.00010,
 'unchanged_body_and_inner_at_zero_weight':True,'no_geometry_base_colour_roughness_or_field_change':True}),flush=True)
# Actual paired 50 mm curved jar inspection, same camera/light for A and B.
# The selected site nearest a previously fixed front-center target was chosen
# using coordinates before render, not sampled from the reference photograph.
u0,s0,r0,zc,*_=view_site
p0=u0*2*np.pi-np.pi
outward=Vector((np.cos(p0),np.sin(p0),0.));right=Vector((-np.sin(p0),np.cos(p0),0.))
phv=np.arctan2(Y[:,1],Y[:,0])
band=(abs(Y[:,2]-zc)<.004)&(abs((phv-p0+np.pi)%(2*np.pi)-np.pi)<.07)
assert band.any()
r_cam=float(np.hypot(Y[band,0],Y[band,1]).max())
target=Vector((r_cam*np.cos(p0),r_cam*np.sin(p0),zc))
ld=bpy.data.lights.new('Neutral coupon area key','AREA');ld.shape='DISK';ld.size=.038;ld.energy=.85;ld.color=(1.,1.,1.)
key=bpy.data.objects.new('Neutral coupon area key',ld);sc.collection.objects.link(key)
key.location=target-.071*right+.112*outward+Vector((0.,0.,.078))
key.rotation_euler=(target-key.location).to_track_quat('-Z','Y').to_euler()
cd=bpy.data.cameras.new('50 mm paired curved wear inspection');cam=bpy.data.objects.new('50 mm paired curved wear inspection',cd)
sc.collection.objects.link(cam);sc.camera=cam;cam.location=target+.20*outward
cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
cd.type='ORTHO';cd.ortho_scale=.050;cd.clip_start=.001;cd.clip_end=1.
sc.world=bpy.data.worlds.new('Neutral coupon fill');sc.world.use_nodes=True
bg=sc.world.node_tree.nodes['Background'];bg.inputs[0].default_value=(.22,.22,.22,1.);bg.inputs[1].default_value=.25
sc.render.engine='CYCLES';sc.cycles.device='CPU';sc.cycles.samples=32;sc.cycles.seed=20261225
sc.cycles.use_adaptive_sampling=True;sc.cycles.adaptive_threshold=.01;sc.cycles.use_denoising=False
sc.cycles.max_bounces=8;sc.cycles.diffuse_bounces=3;sc.cycles.glossy_bounces=3
sc.render.threads_mode='FIXED';sc.render.threads=2
sc.render.resolution_x=size;sc.render.resolution_y=size;sc.render.resolution_percentage=100
sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGBA';sc.render.image_settings.color_depth='8'
sc.view_settings.view_transform='AgX';sc.view_settings.look='None';sc.view_settings.exposure=0.;sc.view_settings.gamma=1.
# A: exact retained intrinsic jar surface, same field, actual close camera.
sc.render.filepath=str(out);t=time.monotonic();bpy.ops.render.render(write_still=True);assert out.is_file()
print(json.dumps({'scope':'A actual retained midpoint curved body','image':out.name,'sha256':sha(out),'elapsed_s':time.monotonic()-t,'size':size}),flush=True)
# B: same actual surface, local physical loss only. Use the same periodic field
# coordinates and physical texel centers to bilinearly sample medium radial
# removal/cap/pullout. All new medium height is in mesh, not Bump.
su=phi*W-.5;svv=uvv*HH-.5
ix0=np.floor(su).astype(np.int32);iy0=np.floor(svv).astype(np.int32)
tx=su-ix0;ty=svv-iy0
x0=ix0%W;x1=(ix0+1)%W;y0=np.clip(iy0,0,HH-1);y1=np.clip(iy0+1,0,HH-1)
sampled=(wear_delta[y0,x0]*(1.-tx)*(1.-ty)+wear_delta[y0,x1]*tx*(1.-ty)+wear_delta[y1,x0]*(1.-tx)*ty+wear_delta[y1,x1]*tx*ty)
supported=smooth01((ext_align-.13)/.35)*smooth01((zz-.054)/.003)*smooth01((.170-zz)/.003)
dr=sampled*supported;dr[abs(dr)<1e-10]=0.
before=Y.copy();rnow=np.hypot(Y[:,0],Y[:,1])
after=np.column_stack((Y[:,0]+dr*Y[:,0]/np.maximum(rnow,1e-8),Y[:,1]+dr*Y[:,1]/np.maximum(rnow,1e-8),Y[:,2]))
hit=dr!=0.
assert hit.any() and np.isfinite(after).all() and np.array_equal(after[~hit],before[~hit])
assert np.array_equal(after[(zz<.054)|(zz>.170)],before[(zz<.054)|(zz>.170)])
# The corresponding actual geometry-shading normals follow only these physical
# losses. Previous local rim, neck and inner material normal response is retained.
normal_ids=np.unique(F[np.any(hit[F],axis=1)])
tmask=np.zeros(len(Y),np.bool_);tmask[normal_ids]=True
localF=F[np.any(tmask[F],axis=1)]
def wearsums(coords,faces):
 c=np.cross(coords[faces[:,1]]-coords[faces[:,0]],coords[faces[:,2]]-coords[faces[:,0]])
 a=np.zeros_like(coords,dtype=np.float64)
 for k in range(3):np.add.at(a,faces[:,k],c)
 return a[normal_ids]
go=wearsums(before,localF);gn=wearsums(after,localF)
go/=np.maximum(np.linalg.norm(go,axis=1),1e-12)[:,None]
gn/=np.maximum(np.linalg.norm(gn,axis=1),1e-12)[:,None]
base_normal=vnew.copy();vn=base_normal[normal_ids]+gn-go
vn/=np.maximum(np.linalg.norm(vn,axis=1),1e-12)[:,None]
base_normal[normal_ids]=vn.astype(np.float32)
cut.vertices.foreach_set('co',after.astype(np.float32).ravel());cut.update()
cut.normals_split_custom_set_from_vertices(base_normal.tolist());bpy.context.view_layer.update()
# Update only the prepared local intrinsic colour/roughness and attenuated old
# fine Bump fields. No new medium geometry displacement is added to bump.
pb=np.empty((HH,W,4),np.float32)
pb[:,:,:3]=np.clip(cf_wear,0.,1.);pb[:,:,3]=np.clip(rf_wear,0.,1.)
col_img.pixels.foreach_set(pb.ravel());col_img.update()
pb[:,:,:3]=(hf_wear/.002+.5)[:,:,None];pb[:,:,3]=1.
height_img.pixels.foreach_set(pb.ravel());height_img.update()
del pb,cf_wear,rf_wear,hf_wear,wear_delta
print(json.dumps({'scope':'B actual local radial physical wear on unchanged outer jar',
 'moved_vertices':int(hit.sum()),'max_actual_removal_m':float(-dr.min()),
 'mesh_topology_inner_neck_foot_and_outside_unchanged':True,'no_double_bump_or_painted_shadow':True}),flush=True)
sc.render.filepath=str(outB);t=time.monotonic();bpy.ops.render.render(write_still=True);assert outB.is_file()
print(json.dumps({'scope':'B actual sparse substrate exposure candidate; art HOLD','image':outB.name,
 'sha256':sha(outB),'elapsed_s':time.monotonic()-t,'size':size,'same_A_B_camera_and_light':True}),flush=True)
