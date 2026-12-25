from pathlib import Path
import math,time,hashlib,json,resource
import numpy as np
import bpy
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
ROOT=Path(__file__).resolve().parent;START=time.monotonic();CPU=time.process_time()
SHA=lambda b:hashlib.sha256(b).hexdigest();FSH=lambda p:SHA(p.read_bytes());ASH=lambda a:SHA(np.ascontiguousarray(a).tobytes())
FILES={'PLAN.md':'2e30ace2d63fd74a23e41596b59480f6518785fdd1530570a0894d5456572f35','probe.py':'d118366e5a20ee9fd0b775666bac832179d8c5acd380e21a66465f55bfd1019d','evaluate.py':'c3167154d06a95282b63fa0c5e6b257ad09a7d6b7c74e2fa5c3569ca69c2488e','actual-evidence.json':'a4b6b4a72544144055bba62a7f1975133ee9f12f08edc97835c467f81699870f','actual.log':'79d9fd5cb3702899aa91d9a3b4b2eb083595efe3d70819969b8207da92e49bbe','fields.npz':'6904af67c46357533c1d9ae6cdd63eb6bec375381cca15be3893576efaed04c0','camera-diagnostic.json':'233972baeebd23fdef1e2e74d51222f6e64301aa7ad467a4f08fbbb395ac7199','CONTINUATION_PLAN.md':'dc165eb2279bcc0942ec507e6dc7ac9eab6e697a699f1e1a0c7e3bc05fc80024'}
assert all(FSH(ROOT/k)==v for k,v in FILES.items())
assert not any((ROOT/k).exists() for k in ('continuation-evidence.json','A-48.png','B-48.png','A-384.png','B-384.png'))
assert bpy.app.version==(4,3,2)
old=json.loads((ROOT/'actual-evidence.json').read_text());di=json.loads((ROOT/'camera-diagnostic.json').read_text());assert old['fatal']=="AssertionError('projection scale')" and old['renders']==[] and all(old['gates'].values())
assert di['no_geometry_loaded'] and di['render_count']==0
BEST=ROOT.parent/'propmesh-shoulder-private-20261225/shoulder.glb';BEST_SHA='1ce63031ec96d459b773bd6fb6964687f61707536069a204ca0fb2f3a3eb32ed';assert FSH(BEST)==BEST_SHA
REPORT={'original_evidence_sha256':FILES['actual-evidence.json'],'continuation_plan_sha256':FILES['CONTINUATION_PLAN.md'],'source_sha256':FSH(Path(__file__)),'preserved_fields_sha256':FILES['fields.npz'],'preserved_camera_diagnosis_sha256':FILES['camera-diagnostic.json'],'original_geometry_gates':old['gates'],'original_wall_s':old['wall_s'],'camera_diagnostic_s':di['elapsed_s'],'renders':[],'gates':{}}
def save():
 REPORT['wall_s']=time.monotonic()-START;REPORT['cpu_s']=time.process_time()-CPU;REPORT['rss_KiB']=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss;(ROOT/'continuation-evidence.json').write_text(json.dumps(REPORT,indent=2,allow_nan=False))
def need(v,name):
 if not bool(v):raise AssertionError(name)
POINTS={'O':(0,0,0),'X+':(.001016,0,0),'X-':(-.001016,0,0),'Y+':(0,.001016,0),'Y-':(0,-.001016,0),'world_left':(-.024384,0,0),'world_right':(.024384,0,0),'left_outer':(-.048768,0,0),'right_outer':(.048768,0,0),'bottom':(0,-.024384,0),'top':(0,.024384,0),'corner_BL':(-.048768,-.024384,0),'corner_TR':(.048768,.024384,0),'bank_zdepth':(.001016,.001016,-.006)}
def expected(n):return {k:[n-x/.048768*n,n/2-y/.048768*n] for k,(x,y,z) in POINTS.items()}
def contract(px,n):
 ex=expected(n);return max(abs(px[k][i]-ex[k][i]) for k in ex for i in (0,1))<=1e-4*n/48

def synthetic():
 ok=expected(48);neg_scale={k:[48+(v[0]-48)/2,24+(v[1]-24)/2] for k,v in ok.items()};neg_roll={k:[48+(v[1]-24),24-(v[0]-48)] for k,v in ok.items()};neg_tiles={k:list(v) for k,v in ok.items()};neg_tiles['world_left'],neg_tiles['world_right']=neg_tiles['world_right'],neg_tiles['world_left']
 result={'valid_signed_180':contract(ok,48),'wrong_width_double_rejected':not contract(neg_scale,48),'wrong_90_roll_rejected':not contract(neg_roll,48),'wrong_tile_mapping_rejected':not contract(neg_tiles,48),'macro_scale_expected':contract(expected(384),384)};need(all(result.values()),'synthetic camera comparator');return result

def check_actual_projection(sc,cam,n):
 sc.render.resolution_x=2*n;sc.render.resolution_y=n;bpy.context.view_layer.update()
 need(sc.render.pixel_aspect_x==sc.render.pixel_aspect_y==1.,'square pixel');need(np.array_equal(np.array(cam.matrix_world),np.array(di['original']['matrix_world'])),'original camera matrix')
 frame=cam.data.view_frame(scene=sc);xs=[p.x for p in frame];ys=[p.y for p in frame];b=[min(xs),max(xs),min(ys),max(ys)];inv=cam.matrix_world.inverted();px={};ind={}
 for k,v in POINTS.items():
  p=world_to_camera_view(sc,cam,Vector(v));q=inv@Vector(v);px[k]=[float(p.x*2*n),float(p.y*n)];ind[k]=[float((q.x-b[0])/(b[1]-b[0])*2*n),float((q.y-b[2])/(b[3]-b[2])*n)]
 err=max(abs(px[k][i]-ind[k][i]) for k in px for i in (0,1));delta=[[px['X+'][i]-px['O'][i] for i in (0,1)],[px['Y+'][i]-px['O'][i] for i in (0,1)]]
 need(contract(px,n),'signed actual camera pixel contract');need(err<=1e-4*n/48,'independent projection agreement')
 need(abs((b[1]-b[0])-.097536)<1e-8 and abs((b[3]-b[2])-.048768)<1e-8,'physical camera FOV')
 return {'size':[2*n,n],'matrix_world':[list(row) for row in cam.matrix_world],'inverse_world':[list(row) for row in inv],'frame_bounds':b,'axis_delta_px':delta,'pixel_bottom':px,'independent_px':ind,'max_independent_error_px':err,'screen_tile_index_for_world_left_right':[int(px['world_left'][0]>=n),int(px['world_right'][0]>=n)]}
def render(A,B,F,front,support,vc,width):
 mats={};objs={};bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene
 mat=bpy.data.materials.new('same A7 clay');mat.use_nodes=True;bs=mat.node_tree.nodes.get('Principled BSDF');bs.inputs['Base Color'].default_value=(.39852428,.15755957,.06974396,1);bs.inputs['Roughness'].default_value=.92;bs.inputs['Metallic'].default_value=0;bs.inputs['Diffuse Roughness'].default_value=0
 need(bs.inputs['IOR'].default_value==1.5,'material IOR')
 for name,P in [('A',A),('B',B)]:
  me=bpy.data.meshes.new(name);me.from_pydata(P.tolist(),[],F.tolist());me.update();flags=np.zeros(len(F),bool);flags[:2*len(front)]=True;me.polygons.foreach_set('use_smooth',flags);me.materials.append(mat)
  co=np.empty_like(P);me.vertices.foreach_get('co',co.ravel());need(np.array_equal(P,co),'Blender readback coordinates')
  me.calc_loop_triangles();ff=np.empty(len(me.loop_triangles)*3,np.int32);me.loop_triangles.foreach_get('vertices',ff);need(np.array_equal(ff.reshape(-1,3),F),'Blender readback indices')
  mats[name]=me
  obs=[]
  for i,x in enumerate((-.024384,.024384)):
   ob=bpy.data.objects.new(f'{name}-{i}',me);sc.collection.objects.link(ob);ob.location=(x,0,0);obs.append(ob)
  objs[name]=obs
 REPORT['gates']['actual_blender_geometry_readback']=True;save()
 # Existing A7 setup except two distinct receiver SUNs and fixed opposing cross-sweep directions.
 cd=bpy.data.cameras.new('fixed');cam=bpy.data.objects.new('fixed',cd);sc.collection.objects.link(cam);cam.location=(0,0,.15);cam.rotation_euler=(-cam.location).to_track_quat('-Z','Y').to_euler();cd.type='ORTHO';cd.ortho_scale=.097536;cd.clip_start=.001;cd.clip_end=1;sc.camera=cam
 world=bpy.data.worlds.new('dim');world.use_nodes=True;world.node_tree.nodes['Background'].inputs[0].default_value=(.22,.22,.22,1);world.node_tree.nodes['Background'].inputs[1].default_value=.22;sc.world=world
 for i,sign in enumerate((1,-1)):
  ld=bpy.data.lights.new(f'key{sign}','SUN');ld.energy=2;ld.angle=math.radians(12);lo=bpy.data.objects.new(f'key{sign}',ld);sc.collection.objects.link(lo);elev=math.radians(40);lo.rotation_euler=(-Vector((0,sign*math.cos(elev),math.sin(elev)))).to_track_quat('-Z','Y').to_euler();coll=bpy.data.collections.new(f'dedicated sign{sign}');[coll.objects.link(objs[k][i]) for k in ('A','B')];lo.light_linking.receiver_collection=coll;need(set(coll.objects)=={objs['A'][i],objs['B'][i]},'source receiver links')
 sc.render.engine='CYCLES';sc.cycles.device='CPU';sc.cycles.samples=64;sc.cycles.use_adaptive_sampling=False;sc.cycles.use_denoising=False;sc.cycles.seed=17;sc.cycles.max_bounces=4;sc.render.threads_mode='FIXED';sc.render.threads=2
 sc.render.resolution_percentage=100;sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGBA';sc.render.film_transparent=True;sc.view_settings.view_transform='AgX'
 REPORT['projection_by_size']={str(n):check_actual_projection(sc,cam,n) for n in (48,384)};REPORT['gates']['signed_actual_projection_both_sizes']=True;save()
 # Conservative direct cross-coupon shadow exclusion for full 12 degree sun cone.
 delta_z=max(float(np.max(q[:,2])) for q in (A,B))-min(float(np.min(q[:,2])) for q in (A,B));max_lateral=delta_z*math.sin(math.radians(6))/math.sin(math.radians(34));need(max_lateral<.008768,'cross-coupon direct shadow bound')
 REPORT['direct_shadow_bound']={'vertical_span':delta_z,'max_horizontal_x_ray_shift':max_lateral,'tile_gap':.008768};REPORT['gates']['direct_cross_shadow_bound']=True
 REPORT['projection']={'native_W':96,'native_H':48,'per_tile_world_width':.048768,'pixel_world':.001016,'signed_native_pixel_deltas':REPORT['projection_by_size']['48']['axis_delta_px'],'tile_centers':[-.024384,.024384],'gap_m':.008768}
 REPORT['gates']['actual_projection']=True;save()
 # Export only privately generated finite support positions/triangles for read-only pixel ROI audit.
 for native in (48,384):
  sc.render.resolution_x=2*native;sc.render.resolution_y=native
  for name in ('A','B'):
   need(time.monotonic()-START<110,'time cap before render')
   for k in ('A','B'):
    for ob in objs[k]:ob.hide_render=(k!=name)
   path=ROOT/f'{name}-{native}.png';need(not path.exists(),'no retry');sc.render.filepath=str(path);t=time.monotonic();bpy.ops.render.render(write_still=True);REPORT['renders'].append({'file':path.name,'sha256':FSH(path),'seconds':time.monotonic()-t});save()
 REPORT['gates']['four_renders_only']=len(REPORT['renders'])==4;save()

try:
 REPORT['synthetic_projection']=synthetic();REPORT['gates']['synthetic_projection']=True;save()
 # No A13 generation: load exact already-passed f32 arrays, and exact connectivity only.
 with np.load(ROOT/'fields.npz') as f:
  A=f['A'];B=f['B'];P0=f['base'];F=f['faces'];front=f['front_faces']
 need(ASH(A)==old['actual_spec']['A_sha256'] and ASH(B)==old['actual_spec']['B_sha256'] and ASH(P0)==old['actual_spec']['base_sha256'],'prior exact generated geometry arrays')
 need(A.dtype==B.dtype==P0.dtype==np.float32 and F.dtype==front.dtype==np.int32 and A.shape==(118770,3) and B.shape==A.shape and F.shape==(237536,3),'saved geometry shape/dtypes')
 support=np.any((P0[:len(P0)//2,2].astype(float)-A[:len(A)//2,2].astype(float))[front]>0,axis=1)
 need(ASH(np.flatnonzero(support))==old['actual_integer_proof']['support_face_ids_sha256'],'prior exact support face ids')
 REPORT['gates']['saved_exact_geometry']=True;REPORT['saved_array_sha256']={'A':ASH(A),'B':ASH(B),'base':ASH(P0),'F':ASH(F),'front':ASH(front)};save()
 render(A,B,F,front,support,None,None)
 need(all(FSH(ROOT/k)==v for k,v in FILES.items()) and FSH(BEST)==BEST_SHA,'immutable original artifacts')
 REPORT['technical_all_pass']=all(REPORT['gates'].values());save()
except Exception as e:
 REPORT['fatal']=repr(e);REPORT['technical_all_pass']=False;save();raise
