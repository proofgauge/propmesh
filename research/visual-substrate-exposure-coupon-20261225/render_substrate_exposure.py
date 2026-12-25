"""One separate 50 mm clay-surface coupon, actual 320 Blender preview.
Every numeric feature is authored, not a reconstruction or measurement of the Met object.
No photo or external texture, shadow, ambient-occlusion, source geometry or old jar is loaded.
Args after --: OUTPUT.png [320]. The existing jar asset is untouched.
"""
from pathlib import Path
import sys, json, math, time, hashlib
import numpy as np
from scipy.ndimage import gaussian_filter
import bpy
from mathutils import Vector

args=sys.argv[sys.argv.index('--')+1:]
out=Path(args[0]).resolve();size=int(args[1]) if len(args)>1 else 320
assert size==320 and out.parent.is_dir() and not out.exists()
assert bpy.app.version==(4,3,2)
rng=np.random.default_rng(20270105)
# 60 mm tile with 50 mm orthographic inspection window. Grid 0.125 mm.
N=481;full=.060;pitch=full/(N-1)
x=np.linspace(-full/2,full/2,N);y=x.copy()
X,Y=np.meshgrid(x,y,indexing='xy')
shape=(N,N)
def fn(sig):
 a=gaussian_filter(rng.standard_normal(shape),sig,mode='reflect')
 a-=a.mean();return a/(a.std()+1e-12)
# A gently convex approximately curved clay surface, with independent
# broad kneaded-state and finer physically modelled granular matrix.
matrix_large=fn(30);matrix_mid=fn(6.5);matrix_fine=fn(1.2)
matrix_micro=fn(.48)
R=.13
Z=-(X*X+Y*Y)/(2*R)
Z+=.00012*matrix_large+.000052*matrix_mid+.000024*matrix_fine+.000015*matrix_micro
# The intrinsic clay paste has gentle composition variation, not directional/AO colour.
# All values below are author's visual trial values (linear scene RGB).
clay=np.array([.29,.128,.060],np.float64)
comp=np.clip(.045*matrix_large+.041*matrix_mid+.019*matrix_fine,-.13,.13)
C=np.empty((N,N,3),np.float64)
C[:]=clay
C*=1.+comp[:,:,None]
# Small differences in mineral composition, not a source photograph's pigment.
C[:,:,0]*=1.+.018*matrix_mid
C[:,:,1]*=1.-.012*matrix_large
rough=np.clip(.81+.027*matrix_mid+.021*matrix_fine,.72,.91)
def roi(cx,cy,r):
 l=max(0,int(np.floor((cx-r+full/2)/pitch)));h=min(N,int(np.ceil((cx+r+full/2)/pitch))+1)
 b=max(0,int(np.floor((cy-r+full/2)/pitch)));t=min(N,int(np.ceil((cy+r+full/2)/pitch))+1)
 return np.s_[b:t,l:h]
def ell(s,cx,cy,a,b,ang,phase):
 u=(X[s]-cx)*np.cos(ang)+(Y[s]-cy)*np.sin(ang)
 v=-(X[s]-cx)*np.sin(ang)+(Y[s]-cy)*np.cos(ang)
 U=u/a;V=v/b;theta=np.arctan2(V,U)
 edge=1.+.14*np.cos(3*theta+phase)+.09*np.sin(5*theta-1.3*phase)
 q=(U*U+V*V)/(edge*edge)
 return U,V,np.maximum(1.-q,0.)
# Real partly exposed temper particles and occasional grain pull-outs.
# Heterogeneous, no grid and no all-over white or black dots.
# Fine grains are numerous; coarser grains are less common.
grain_count=0
for j,count in ((0,1220),(1,260),(2,45)):
 for k in range(count):
  cx,cy=rng.uniform(-.0295,.0295,2)
  a=float(rng.uniform(.00011,.00028) if j==0 else
          rng.uniform(.00023,.00052) if j==1 else rng.uniform(.00046,.00082))
  b=a*float(rng.uniform(.53,.94));ang=float(rng.uniform(-np.pi,np.pi));phase=float(rng.uniform(-np.pi,np.pi))
  s=roi(cx,cy,1.35*a);U,V,g=ell(s,cx,cy,a,b,ang,phase)
  # Broad mineral family shares physical grain geometry and intrinsic material.
  pale=bool(rng.random()<.68)
  if pale:
   mineral=np.array([.39,.27,.16]) * rng.uniform(.80,1.14)
  else:
   mineral=np.array([.13,.080,.046]) * rng.uniform(.83,1.17)
  # Most inclusions are embedded; only a shallow, irregular cap is exposed.
  h=float(rng.uniform(.000023,.00007) if j==0 else rng.uniform(.000050,.00015) if j==1 else rng.uniform(.00008,.00019))
  kernel=g**.80*(.80+.20*np.sin(1.5*U+phase)**2)
  # No colour according to light or depth; different mineral is physically present.
  cover=np.clip(g**.70*(.54 if j==0 else .75),0.,.79)
  Z[s]+=h*kernel
  C[s]=C[s]*(1.-cover[:,:,None])+mineral[None,None,:]*cover[:,:,None]
  rough[s]=rough[s]*(1.-cover)+(.87 if pale else .76)*cover
  grain_count+=1
# Sparse physical voids with real broken rims. No black albedo spots or baked shadows.
pore_count=0
for k in range(99):
 cx,cy=rng.uniform(-.0295,.0295,2)
 a=float(rng.uniform(.00018,.00076) if k<88 else rng.uniform(.00058,.00093))
 b=a*float(rng.uniform(.46,.91));ang=float(rng.uniform(-np.pi,np.pi));phase=float(rng.uniform(-np.pi,np.pi))
 s=roi(cx,cy,1.45*a);U,V,g=ell(s,cx,cy,a,b,ang,phase)
 dep=float(rng.uniform(.000065,.00025) if k<88 else rng.uniform(.00020,.00040))
 # A true depression with a smoothly broken asymmetrical interior.
 # Colour of the volumetric exposed clay is simply the surrounding clay paste.
 d=g**.68*(.76+.24*np.cos(2.8*U+phase)**2)
 Z[s]-=dep*d
 # Only at a small irregular fragment of an actual lip an existing clay grain may stand proud.
 # No continuous white rim.
 lip=np.exp(-((g-.12)/.10)**2)*(g>0.)*(.5+.5*np.sin(4.2*U+phase))**3
 Z[s]+=.000023*lip
 # The cavity is unpolished, not painted black.
 rough[s]=np.maximum(rough[s],.84*g)
 pore_count+=1
# True incomplete local shallow scraping; subtle, mainly horizontal, no ruler-straight grooves.
scrapes=13
for k in range(scrapes):
 cx,cy=rng.uniform(-.027,.027,2);a=float(rng.uniform(.00165,.0049))
 b=float(rng.uniform(.00019,.00049));ang=float(rng.uniform(-.48,.48));phase=float(rng.uniform(-np.pi,np.pi))
 s=roi(cx,cy,1.36*a);u=(X[s]-cx)*np.cos(ang)+(Y[s]-cy)*np.sin(ang);v=-(X[s]-cx)*np.sin(ang)+(Y[s]-cy)*np.cos(ang)
 U=u/a;V=(v-.21*b*np.sin(U*2.8+phase))/b
 tapered=np.maximum(1.-U*U,0.)
 cross=np.maximum(1.-V*V,0.)
 interruptions=.37+.63*np.maximum(np.sin(5.0*U+phase),0.)
 profile=tapered*cross*interruptions
 dep=float(rng.uniform(.000055,.00016))
 Z[s]-=dep*profile
 # A tiny real displaced edge occurs on a fragment, not a perfect line or a painted highlight.
 raised=tapered*np.exp(-((V-.88)/.31)**2)*np.maximum(np.cos(U*5+phase),0.)**2
 Z[s]+=.000027*raised
 rough[s]=np.clip(rough[s]+.035*profile,.0,1.)
# Distinct material-history experiment on this independent 60 mm coupon.
# The previous clay matrix and fine microfeatures above are generated unchanged.
# Instead of painting a wear mark or sprinkling more coloured surface grains,
# subtract a few actual shallow irregular pieces of a mixed substrate and expose
# buried 3D inclusions at the new cut surface. All dimensions are authors' visual
# proxies, NOT archaeological measurements. The jar is not loaded or modified.
rng_wear=np.random.default_rng(20270110)
def sm(t):
 t=np.clip(t,0.,1.);return t*t*(3.-2.*t)
# Original intrinsic clay matrix before surface grain overlays: the newly exposed
# cut paste resembles the existing body, not a white or black painted patch.
matrix_sub=(1.+comp[:,:,None])*clay[None,None,:]
matrix_sub[:,:,0]*=1.+.018*matrix_mid
matrix_sub[:,:,1]*=1.-.012*matrix_large
# Sparse medium-sized irregular loss sites. Separate rounded chips and several
# shortened abrasive losses, no uniform row/grid and no broad paint islands.
sites=[]
for k in range(17):
 while True:
  cx,cy=rng_wear.uniform(-.025,.025,2)
  if all((cx-x0)**2+(cy-y0)**2>.0058**2 for x0,y0,*_ in sites):break
 if k<12:
  a=float(rng_wear.uniform(.00080,.00195));b=a*float(rng_wear.uniform(.42,.83))
  ang=float(rng_wear.uniform(-np.pi,np.pi))
 else:
  a=float(rng_wear.uniform(.00145,.00210));b=float(rng_wear.uniform(.00032,.00057))
  ang=float(rng_wear.uniform(-.80,.80))
 phase=float(rng_wear.uniform(-np.pi,np.pi));dep=float(rng_wear.uniform(.00022,.00062))
 sites.append((cx,cy,a,b,ang,phase,dep,k))
exposed_count=0;lost_count=0;wear_verts=0
for cx,cy,a,b,ang,phase,dep,k in sites:
 s=roi(cx,cy,1.5*a)
 U,V,g=ell(s,cx,cy,a,b,ang,phase)
 # Asymmetric crushed/scuffed edge: gently torn rather than an even crater.
 broken=.63+.37*np.sin(2.4*U+.8*V+phase)**2
 if k>=12:
  broken*=.45+.55*np.maximum(np.sin(4.8*U+phase),0.)
 loss=dep*g**.88*broken
 z_before=Z[s].copy()
 Z[s]=z_before-loss
 # Expose same clay matrix underneath only where an actual loss removed the old
 # face. The original surface colours and microgeometry remain outside support.
 expose=sm((loss-.000035)/.00013)
 C[s]=C[s]*(1.-expose[:,:,None])+matrix_sub[s]*expose[:,:,None]
 rough[s]=rough[s]*(1.-expose)+.87*expose
 wear_verts+=int(np.count_nonzero(loss>1e-8))
 # Previously buried ellipsoidal mineral inclusions in this small substrate volume.
 # At each x/y sample, the eroded depth is tested against the true 3D ellipsoid
 # cross section. Its intrinsic composition is only visible if physically exposed.
 # Hard grains may resist erosion and stand slightly proud of the cut; weaker
 # grains can be lost and leave a shallow actual void. No black/white outline.
 for j in range(7 if k<12 else 5):
  # Independent centers under local site; no selection of positions from the photo.
  tx,ty=rng_wear.uniform(-.86,.86,2)
  if tx*tx+ty*ty>.90:continue
  uc=tx*a;vc=ty*b
  gx=cx+uc*np.cos(ang)-vc*np.sin(ang)
  gy=cy+uc*np.sin(ang)+vc*np.cos(ang)
  ra=float(rng_wear.uniform(.00023,.00063))
  rb=ra*float(rng_wear.uniform(.56,.89))
  rv=float(rng_wear.uniform(.00011,.00031))
  burden=rv+float(rng_wear.uniform(.000045,.00042))
  th=float(rng_wear.uniform(-np.pi,np.pi))
  xx=(X[s]-gx)*np.cos(th)+(Y[s]-gy)*np.sin(th)
  yy=-(X[s]-gx)*np.sin(th)+(Y[s]-gy)*np.cos(th)
  hor=(xx/ra)**2+(yy/rb)**2
  radial=np.maximum(1.-hor,0.)
  topdepth=burden-rv*np.sqrt(radial)
  bottomdepth=burden+rv*np.sqrt(radial)
  volume_section=np.maximum(1.-hor-((loss-burden)/rv)**2,0.)
  # Particles begin buried; expose only when actual erosion section intersects
  # volume, and edge is gently anti-aliased, not colored according to shadow.
  physical=(radial>0.)&(loss>topdepth)&(loss<bottomdepth)&(expose>0.)
  cover=sm(volume_section/.35)*expose*physical
  if not np.any(cover>1e-5):continue
  if rng_wear.random()<.28:
   # A pulled-out aggregate creates a real shallow localized pinhole without
   # assigning arbitrary dark pigment to the cavity floor.
   extra=float(rng_wear.uniform(.00009,.00021))*cover
   Z[s]-=extra
   rough[s]=np.maximum(rough[s],.86*cover)
   lost_count+=1
  else:
   # Resistant exposed aggregate survives with a small physical cap. Its hue
   # is the authored warm mineral family, never painted reflected light.
   proud=np.minimum(np.maximum(loss-topdepth,0.),.00018)*cover
   Z[s]+=proud
   pale=bool(rng_wear.random()<.67)
   mineral=(np.array([.39,.27,.16],np.float64)*rng_wear.uniform(.79,1.05) if pale else
            np.array([.13,.080,.046],np.float64)*rng_wear.uniform(.85,1.14))
   cov=.78*cover
   C[s]=C[s]*(1.-cov[:,:,None])+mineral[None,None,:]*cov[:,:,None]
   rough[s]=rough[s]*(1.-cov)+(.87 if pale else .77)*cov
   exposed_count+=1
print(json.dumps({'scope':'authored independent medium clay substrate exposure coupon',
 'loss_sites':len(sites),'actual_exposed_hard_inclusions':exposed_count,
 'aggregate_pullouts':lost_count,'wear_affected_samples':wear_verts,
 'same_baseline_and_light':True,'no_photo_ao_or_jar_edit':True}),flush=True)
assert np.isfinite(Z).all() and np.isfinite(C).all()
C=np.clip(C,0.,1.)
# Build one real continuous surface with intrinsic point colour and roughness.
# The 50 mm camera window is inside the 60 mm geometry, so the coupon boundary is not visible.
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
P=np.column_stack((X.ravel(),Y.ravel(),Z.ravel())).astype(np.float32)
ii=np.arange(N*N,dtype=np.int32).reshape(N,N)
F=np.stack((ii[:-1,:-1],ii[:-1,1:],ii[1:,1:],ii[1:,:-1]),axis=-1).reshape(-1,4)
me=bpy.data.meshes.new('Authored physical clay coupon')
me.vertices.add(len(P));me.vertices.foreach_set('co',P.ravel())
me.loops.add(F.size);me.loops.foreach_set('vertex_index',F.ravel())
me.polygons.add(len(F));me.polygons.foreach_set('loop_start',np.arange(len(F),dtype=np.int32)*4)
me.polygons.foreach_set('loop_total',np.full(len(F),4,np.int32));me.polygons.foreach_set('use_smooth',np.ones(len(F),dtype=np.bool_))
me.update(calc_edges=True)
col=me.color_attributes.new(name='clayIntrinsic',type='FLOAT_COLOR',domain='POINT')
rgba=np.column_stack((C.reshape(-1,3),np.ones(N*N))).astype(np.float32)
col.data.foreach_set('color',rgba.ravel())
ro=me.attributes.new(name='clayRoughness',type='FLOAT',domain='POINT')
ro.data.foreach_set('value',rough.astype(np.float32).ravel())
ob=bpy.data.objects.new('50 mm inspection clay coupon',me);sc.collection.objects.link(ob)
mat=bpy.data.materials.new('Unglazed paste and actual exposed temper');mat.use_nodes=True;me.materials.append(mat)
nt=mat.node_tree;bsdf=nt.nodes.get('Principled BSDF')
bc=nt.nodes.new('ShaderNodeVertexColor');bc.layer_name='clayIntrinsic'
ra=nt.nodes.new('ShaderNodeAttribute');ra.attribute_name='clayRoughness'
nt.links.new(bc.outputs['Color'],bsdf.inputs['Base Color']);nt.links.new(ra.outputs['Fac'],bsdf.inputs['Roughness'])
bsdf.inputs['Metallic'].default_value=0.;bsdf.inputs['Specular IOR Level'].default_value=.32
# No bump map, painted shade, AO, displacement maps or projected photographic input.
# A fixed neutral oblique area light and weak environment render the actual height field.
ld=bpy.data.lights.new('Neutral upper-left area key','AREA');ld.shape='DISK';ld.size=.038;ld.energy=.85;ld.color=(1.,1.,1.)
lo=bpy.data.objects.new('Neutral upper-left area key',ld);sc.collection.objects.link(lo)
lo.location=(-.071,.078,.112);lo.rotation_euler=(-lo.location).to_track_quat('-Z','Y').to_euler()
sc.world=bpy.data.worlds.new('Neutral studio fill');sc.world.use_nodes=True
bg=sc.world.node_tree.nodes['Background'];bg.inputs[0].default_value=(.22,.22,.22,1.);bg.inputs[1].default_value=.25
cd=bpy.data.cameras.new('50 mm inspection camera');cam=bpy.data.objects.new('50 mm inspection camera',cd)
sc.collection.objects.link(cam);sc.camera=cam;cam.location=(0.,0.,.20);cam.rotation_euler=(-cam.location).to_track_quat('-Z','Y').to_euler()
cd.type='ORTHO';cd.ortho_scale=.050;cd.clip_start=.001;cd.clip_end=1.
sc.render.engine='CYCLES';sc.cycles.device='CPU';sc.cycles.samples=32;sc.cycles.seed=20261225
sc.cycles.use_adaptive_sampling=True;sc.cycles.adaptive_threshold=.01;sc.cycles.use_denoising=False
sc.cycles.max_bounces=8;sc.cycles.diffuse_bounces=3;sc.cycles.glossy_bounces=3
sc.render.threads_mode='FIXED';sc.render.threads=2
sc.render.resolution_x=size;sc.render.resolution_y=size;sc.render.resolution_percentage=100
sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGBA';sc.render.image_settings.color_depth='8'
sc.view_settings.view_transform='AgX';sc.view_settings.look='None';sc.view_settings.exposure=.0;sc.view_settings.gamma=1
sc.render.filepath=str(out)
print(json.dumps({'scope':'authored 50 mm surface inspection coupon, not museum reconstruction',
 'geometry_grid_m':pitch,'mesh_vertices':len(P),'mesh_quads':len(F),'feature_counts':{'temper_particles':grain_count,'pores':pore_count,'scrapes':scrapes},
 'uses_only_intrinsic_colour_and_true_geometry':True,'old_jar_untouched':True,'no_photo_read':True}),flush=True)
t=time.monotonic();bpy.ops.render.render(write_still=True)
assert out.is_file()
print(json.dumps({'scope':'one actual independent substrate exposure coupon; no jar or art pass','image':out.name,'sha256':hashlib.sha256(out.read_bytes()).hexdigest(),'elapsed_s':time.monotonic()-t,'size':size}),flush=True)
