from pathlib import Path
import bpy, math, json, hashlib, time
import numpy as np
from mathutils import Vector

OUT=Path(__file__).resolve().parent
START=time.monotonic(); PLAN_SHA='36721ec1491719689decd864998e2f4b6a1a0535ad8ce8e20d6aaf788938f949'
BASE=OUT.parent/'propmesh-shoulder-private-20261225/shoulder.glb'; BASE_SHA='1ce63031ec96d459b773bd6fb6964687f61707536069a204ca0fb2f3a3eb32ed'
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
assert sha(OUT/'PLAN.md')==PLAN_SHA and sha(BASE)==BASE_SHA
assert bpy.app.version==(4,3,2),bpy.app.version
D={'plan_sha256':PLAN_SHA,'base_sha256':BASE_SHA,'source_sha256':sha(Path(__file__)),'version':bpy.app.version_string,'renders':[],'gates':{}}
COL=(.39675523072562685,.1559264637078274,.06847816984440017,1.)
R=.541
RAD=math.pi/180
N=320; SCALE=.36; STEP=.09; HALF=.02
PASS={'combined':'Image','diff_dir':'DiffDir','diff_col':'DiffCol','gloss_dir':'GlossDir','gloss_col':'GlossCol'}
WEIGHT=np.array([.2126,.7152,.0722]);
def put():
 D['wall_s']=time.monotonic()-START;(OUT/'evidence.json').write_text(json.dumps(D,indent=2,allow_nan=False))
def sockets(node):
 result={}
 for x in node.inputs:
  val=x.default_value if hasattr(x,'default_value') else None
  try: val=list(val)
  except TypeError: pass
  if val is not None and not isinstance(val,(int,float,str,bool,list)):val=str(val)
  result[x.name]={'value':val,'links':[(l.from_node.bl_idname,l.from_socket.name) for l in x.links]}
 return result

def preflight():
 bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=str(BASE))
 mats=[m for m in bpy.data.materials if m.name=='earthenware_weathering_procedural']; assert len(mats)==1,[m.name for m in bpy.data.materials]
 m=mats[0]; ps=[n for n in m.node_tree.nodes if n.bl_idname=='ShaderNodeBsdfPrincipled']; assert len(ps)==1
 p=ps[0]; d=sockets(p)
 D['imported_principled']=d
 assert d['Diffuse Roughness']=={'value':0.0,'links':[]}
 assert d['Base Color']['links'] and d['Roughness']['links'] and d['Normal']['links']
 assert abs(d['IOR']['value']-1.5)<1e-6 and abs(d['Specular IOR Level']['value']-.5)<1e-6
 D['gates']['actual_import_socket']=True
 put()

def configure(label,world,samples):
 bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene
 sc.render.engine='CYCLES'; sc.cycles.device='CPU';sc.cycles.samples=samples;sc.cycles.use_denoising=False;sc.cycles.use_adaptive_sampling=False;sc.cycles.seed=17
 sc.cycles.max_bounces=2;sc.cycles.diffuse_bounces=1;sc.cycles.glossy_bounces=1;sc.cycles.transmission_bounces=0;sc.cycles.transparent_max_bounces=0
 sc.render.threads_mode='FIXED';sc.render.threads=2
 sc.render.resolution_x=N;sc.render.resolution_y=N;sc.render.resolution_percentage=100
 sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGBA';sc.render.film_transparent=False
 sc.view_settings.view_transform='Standard';sc.view_settings.look='None';sc.view_settings.exposure=0;sc.view_settings.gamma=1
 sc.world=bpy.data.worlds.new('Isolated uniform world');sc.world.use_nodes=True
 bg=sc.world.node_tree.nodes.get('Background');bg.inputs['Color'].default_value=(world,world,world,1);bg.inputs['Strength'].default_value=1
 cd=bpy.data.cameras.new('Fixed ortho');cam=bpy.data.objects.new('Fixed ortho',cd);sc.collection.objects.link(cam);cam.location=(0,0,1);cam.rotation_euler=(0,0,0);cd.type='ORTHO';cd.ortho_scale=SCALE;cd.clip_start=.001;cd.clip_end=10;sc.camera=cam
 vl=sc.view_layers[0];vl.use_pass_diffuse_direct=True;vl.use_pass_diffuse_color=True;vl.use_pass_glossy_direct=True;vl.use_pass_glossy_color=True
 sc.use_nodes=True;nt=sc.node_tree;nt.nodes.clear();rl=nt.nodes.new('CompositorNodeRLayers');comp=nt.nodes.new('CompositorNodeComposite');nt.links.new(rl.outputs['Image'],comp.inputs['Image'])
 fo=nt.nodes.new('CompositorNodeOutputFile');fo.base_path=str(OUT);fo.format.file_format='OPEN_EXR';fo.format.color_mode='RGBA';fo.format.color_depth='32';fo.format.exr_codec='ZIP';fo.file_slots.clear()
 for name,p in PASS.items():
  inp=fo.file_slots.new(label+'-'+name+'-');nt.links.new(rl.outputs[p],inp)
 sc.render.filepath=str(OUT/(label+'.png'));sc.frame_set(1)
 return sc

def material(name,plain,white,r):
 m=bpy.data.materials.new(name);m.use_nodes=True; nt=m.node_tree;nt.nodes.clear();o=nt.nodes.new('ShaderNodeOutputMaterial')
 if plain:
  n=nt.nodes.new('ShaderNodeBsdfDiffuse');n.inputs['Color'].default_value=(1,1,1,1) if white else COL;n.inputs['Roughness'].default_value=r
 else:
  n=nt.nodes.new('ShaderNodeBsdfPrincipled');n.inputs['Base Color'].default_value=COL;n.inputs['Metallic'].default_value=0;n.inputs['Roughness'].default_value=235/255;n.inputs['IOR'].default_value=1.5;n.inputs['Specular IOR Level'].default_value=.5;n.inputs['Diffuse Roughness'].default_value=r
 nt.links.new(n.outputs['BSDF'],o.inputs['Surface']);return m,sockets(n)

def patch(sc,name,x,y,theta_o,mat):
 mesh=bpy.data.meshes.new(name);mesh.from_pydata([(-HALF,-HALF,0),(HALF,-HALF,0),(HALF,HALF,0),(-HALF,HALF,0)],[],[(0,1,2,3)]);mesh.update()
 ob=bpy.data.objects.new(name,mesh);sc.collection.objects.link(ob);ob.location=(x,y,0);ob.rotation_euler=(0,-theta_o*RAD,0);ob.data.materials.append(mat)
 ob.visible_shadow=False;ob.visible_diffuse=False;ob.visible_glossy=False
 return ob

def unit(t):return Vector((math.sin(t*RAD),0,math.cos(t*RAD)))
def light(sc,name,angle,objects):
 d=bpy.data.lights.new(name,'SUN');d.energy=1.;d.color=(1,1,1);d.angle=0.
 o=bpy.data.objects.new(name,d);sc.collection.objects.link(o);o.rotation_euler=(-unit(angle)).to_track_quat('-Z','Y').to_euler()
 c=bpy.data.collections.new('Dedicated '+name);[c.objects.link(x) for x in objects];o.light_linking.receiver_collection=c
 assert set(o.light_linking.receiver_collection.objects)==set(objects)
 return o

def pair_identity(a,b,key):
 assert a.keys()==b.keys(); d=[k for k in a if a[k]!=b[k]]; assert d==[key],d
 assert a[key]['value']==0 and abs(b[key]['value']-R)<1e-6

def exr(p):
 im=bpy.data.images.load(str(p),check_existing=False);assert tuple(im.size)==(N,N),im.size
 a=np.empty(N*N*4,dtype=np.float32);im.pixels.foreach_get(a);a=a.reshape(N,N,4);bpy.data.images.remove(im);return a

def get_roi(a,x,y,w,h):
 # Camera +Z, X right, Y up; Blender image pixel storage bottom first.
 cx=round((.5+x/SCALE)*N);cy=round((.5+y/SCALE)*N)
 assert w%2==h%2==0
 return a[cy-h//2:cy+h//2,cx-w//2:cx+w//2]

def rel_vec(a,b):
 a=np.asarray(a);b=np.asarray(b);return float(np.max(np.abs(a-b)/np.maximum(np.maximum(np.abs(a),np.abs(b)),1e-8)))
def summarize(a):
 rgb=a[...,:3].astype(np.float64);mu=rgb.mean(axis=(0,1));h,w=rgb.shape[:2]
 quadr=[rgb[y:y+h//2,x:x+w//2].mean(axis=(0,1)) for y in (0,h//2) for x in (0,w//2)]
 return {'rgb':mu.tolist(),'luma':float(mu@WEIGHT),'q_rel_max':max(rel_vec(q,mu) for q in quadr),'min':float(rgb.min()),'max':float(rgb.max()),'alpha_min':float(a[...,3].min())}

def measure(label,patches,size):
 sc=bpy.context.scene;t=time.monotonic();bpy.ops.render.render(write_still=True)
 assert time.monotonic()-START<30
 files={k:OUT/f'{label}-{k}-0001.exr' for k in PASS};assert all(p.exists() for p in files.values()),[str(p) for p in files.values() if not p.exists()]
 arr={k:exr(p) for k,p in files.items()}
 for a in arr.values():assert np.isfinite(a).all() and np.min(a[...,:3])>=-1e-7
 # DiffDir and GlossDir exclude material color; multiply matching pass at each pixel.
 for k in ('diff','gloss'):
  x=arr[k+'_dir'].copy();x[...,:3]*=arr[k+'_col'][...,:3];arr[k+'_weighted']=x
 data={}
 for label_name,x,y in patches:
  data[label_name]={k:summarize(get_roi(a,x,y,*size)) for k,a in arr.items()}
 D['renders'].append({'label':label,'seconds':time.monotonic()-t,'png_sha256':sha(OUT/f'{label}.png'),'exr_sha256':{k:sha(p) for k,p in files.items()},'roi_summary':data});put()
 return data

def angular():
 sc=configure('angular',0,128);mats=[];ss={}
 for name,plain,r in [('P-A',False,0),('P-B',False,R),('D-A',True,0),('D-B',True,R)]:
  m,s=material(name,plain,False,r);mats.append((name,m));ss[name]=s
 pair_identity(ss['P-A'],ss['P-B'],'Diffuse Roughness');pair_identity(ss['D-A'],ss['D-B'],'Roughness')
 D['coupon_socket_contract']=ss;D['gates']['only_diffuse_roughness_changed']=True
 cols=[(45,45),(45,-45),(45,0),(0,45)]; objs=[];rois=[];proof=[]
 for c,(i,o) in enumerate(cols):
  x=(c-1.5)*STEP; xy=[]
  for row,(name,mat) in enumerate(mats):
   y=(row-1.5)*STEP;n=f'{name}/{i}/{o}';ob=patch(sc,n,x,y,o,mat);rois.append((n,x,y));xy.append(ob)
  l=light(sc,f'SUN{i}/{o}',i-o,xy);objs.append((i,o,l,xy))
 bpy.context.view_layer.update()
 for i,o,l,xy in objs:
  v=Vector((0,0,1));L=l.matrix_world.to_quaternion()@Vector((0,0,1))
  for ob in xy:
   n=ob.matrix_world.to_quaternion()@Vector((0,0,1));ci=n.dot(L);co=n.dot(v);assert abs(ci-math.cos(i*RAD))<1e-6 and abs(co-math.cos(o*RAD))<1e-6
   proof.append({'patch':ob.name,'angles_i_o':[i,o],'cos_i_o':[ci,co],'source_direction':list(L),'normal':list(n),'local_mesh':[list(p.co) for p in ob.data.vertices]})
 D['angular_geometry_source_proof']=proof;D['gates']['angular_geometry_and_light_links']=True;put()
 a=measure('angular',rois,(12,12));g=D['gates']; nums={}
 def sig(row,i,o,k):return np.array(a[f'{row}/{i}/{o}'][k]['rgb'])
 for prefix in ('P','D'):
  for kind in ('diff_dir','diff_weighted'):
   ap=sig(prefix+'-A',45,45,kind);am=sig(prefix+'-A',45,-45,kind);bp=sig(prefix+'-B',45,45,kind);bm=sig(prefix+'-B',45,-45,kind)
   ar=ap/am;br=bp/bm;nums[f'{prefix}_{kind}_ratio_A']=ar.tolist();nums[f'{prefix}_{kind}_ratio_B']=br.tolist()
   g[f'{prefix}_{kind}_A_symmetry']=bool(np.max(np.abs(ar-1))<=.02);g[f'{prefix}_{kind}_B_backscatter']=bool(np.min(br)>1.1)
  for row in (prefix+'-A',prefix+'-B'):
   for kind in ('diff_weighted','diff_dir'):
    e=rel_vec(sig(row,45,0,kind)/math.cos(45*RAD),sig(row,0,45,kind));nums[f'{row}_{kind}_reciprocity_error']=e
    if kind=='diff_weighted':g[f'{row}_reciprocity']=e<=.02
 for i,o in cols:
  e=rel_vec(sig('P-A',i,o,'gloss_weighted'),sig('P-B',i,o,'gloss_weighted'));nums[f'{i}/{o}_gloss_weighted_error']=e;g[f'{i}/{o}_same_spec']=e<=.02
  g[f'{i}/{o}_pure_diffuse_no_gloss']=max(a[f'{row}/{i}/{o}']['gloss_weighted']['max'] for row in ('D-A','D-B'))<=1e-8
 for row in a:
  # Actual used nonzero direct signals and combined (the compositor passes can mark alpha differently, check actual Combined coverage).
  g[f'{row}_coverage']=a[row]['combined']['alpha_min']>=.999
  for k in ('combined','diff_dir','diff_weighted')+ (('gloss_dir','gloss_weighted') if row.startswith('P-') else ()):
   g[f'{row}_{k}_quad_uniform']=a[row][k]['q_rel_max']<=.02
 D['angular_metrics']=nums;put()

def furnace():
 sc=configure('furnace',1,256);mats=[];ss={}
 for name,r in [('F-A',0),('F-B',R)]:
  m,s=material(name,True,True,r);mats.append((name,m));ss[name]=s
 pair_identity(ss['F-A'],ss['F-B'],'Roughness');D['white_furnace_socket_contract']=ss
 rois=[]
 for c,angle in enumerate((0,45,70)):
  x=(c-1)*STEP
  for row,(name,m) in enumerate(mats):
   y=(row-.5)*STEP;n=f'{name}/{angle}';patch(sc,n,x,y,angle,m);rois.append((n,x,y))
 a=measure('furnace',rois,(8,12));g=D['gates'];
 for name,v in a.items():
  c=np.asarray(v['combined']['rgb']);g[f'{name}_white_radiance']=bool(np.min(c)>=.98 and np.max(c)<=1.02);g[f'{name}_coverage']=v['combined']['alpha_min']>=.999;g[f'{name}_quad_uniform']=v['combined']['q_rel_max']<=.02
 put()

try:
 preflight(); angular(); furnace(); D['gates']['wall_clock']=time.monotonic()-START<=30;D['numeric_all_pass']=all(D['gates'].values());put()
except Exception as e:
 D['fatal']=repr(e);D['numeric_all_pass']=False;put();raise
