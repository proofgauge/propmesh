"""Single actual synthetic AOV, then fixed actual 4-render diagnostic (only if preflights pass)."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
import bpy,time,importlib.util
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
source_lock();assert bpy.app.version==(4,3,2);locked=locks();G=glb();s=json.loads((CACHED/'source-evidence.json').read_text())
require_keys(s,('inputs','h0_sha','normal_pixel_sha','slope_RMS','metrics','analytical_angles','gates','all_pass'));assert s['all_pass'] and s['inputs']==locked
SYN='synthetic' in sys.argv[sys.argv.index('--')+1:]
assert sys.argv[sys.argv.index('--')+1:]==['actual'], 'continuation prohibits synthetic re-render'
START=time.monotonic()
def value(x):
 try:return [value(v) for v in x]
 except TypeError:
  if isinstance(x,(float,int,str,bool)) or x is None:return x
  return str(x)
def scalar(x):
 if isinstance(x,(str,float,int,bool)) or x is None:return x
 return value(x)
def sockets(nodes):
 ret={}
 for n in nodes:
  r={'type':n.bl_idname,'name':n.name,'inputs':[(x.identifier,scalar(x.default_value) if hasattr(x,'default_value') else None) for x in n.inputs]}
  for k in ('operation','use_clamp','mode','space','uv_map','attribute_name','layer_name','interpolation','extension','projection','projection_blend','blend_type','data_type','clamp_factor','clamp_result','factor_mode'):
   if hasattr(n,k):r[k]=scalar(getattr(n,k))
  if n.bl_idname=='ShaderNodeTexImage':r['image']=(n.image.name if n.image else None)
  ret[n.name]=r
 return ret
def edges(nt):
 return sorted((l.from_node.name,l.from_socket.identifier,l.to_node.name,l.to_socket.identifier) for l in nt.links)
def graph_contract(oldn,olde,newn,newe,extra,oldlink,add):
 return bool(set(newn)-set(oldn)==extra and {k:newn[k] for k in oldn}==oldn and len(add)==6 and newe==sorted([e for e in olde if e!=oldlink]+add))
def addG(nt,im,normal):
 oldn=sockets(nt.nodes);olde=edges(nt);l=normal.inputs['Color'].links;assert len(l)==1 and l[0].from_node==im and l[0].from_socket.name=='Color'
 oldlink=(im.name,im.outputs['Color'].identifier,normal.name,normal.inputs['Color'].identifier)
 nt.links.remove(l[0]);sep=nt.nodes.new('ShaderNodeSeparateColor');sep.mode='RGB';sep.name='BNR1 Separate';sub=nt.nodes.new('ShaderNodeMath');sub.operation='SUBTRACT';sub.use_clamp=False;sub.inputs[0].default_value=1.;sub.name='BNR1 One minus G';comb=nt.nodes.new('ShaderNodeCombineColor');comb.mode='RGB';comb.name='BNR1 Combine'
 links=((im.outputs['Color'],sep.inputs['Color']),(sep.outputs['Red'],comb.inputs['Red']),(sep.outputs['Green'],sub.inputs[1]),(sub.outputs['Value'],comb.inputs['Green']),(sep.outputs['Blue'],comb.inputs['Blue']),(comb.outputs['Color'],normal.inputs['Color']))
 for a,b in links:nt.links.new(a,b)
 newn=sockets(nt.nodes);newe=edges(nt);extra={sep.name,sub.name,comb.name};assert set(newn)-set(oldn)==extra and {k:newn[k] for k in oldn}==oldn
 add=[(a.node.name,a.identifier,b.node.name,b.identifier) for a,b in links]
 assert graph_contract(oldn,olde,newn,newe,extra,oldlink,add)
 assert not graph_contract(oldn,olde,newn,newe[:-1],extra,oldlink,add)
 assert not graph_contract(oldn,olde,newn,sorted(newe+[oldlink]),extra,oldlink,add)
 wrong=dict(newn);wrong[normal.name]=dict(wrong[normal.name],type='unexpected')
 assert not graph_contract(oldn,olde,wrong,newe,extra,oldlink,add)
 return dict(old_nodes=oldn,old_edges=olde,new_nodes=newn,new_edges=newe,removed=oldlink,added=add)
def fetch_data(me,calculate=False):
 lp=len(me.loops);inds=np.empty(lp,dtype=np.int32);me.loops.foreach_get('vertex_index',inds);p=np.empty(3*len(me.vertices),np.float32);me.vertices.foreach_get('co',p);p=p.reshape(-1,3)
 uv=np.empty(lp*2,np.float32);me.uv_layers.active.uv.foreach_get('vector',uv);uv=uv.reshape(-1,2)
 n=np.empty(lp*3,np.float32);me.corner_normals.foreach_get('vector',n);n=n.reshape(-1,3)
 if calculate:me.calc_tangents(uvmap=me.uv_layers.active.name)
 t=np.empty(lp*3,np.float32);w=np.empty(lp,np.float32);me.loops.foreach_get('tangent',t);me.loops.foreach_get('bitangent_sign',w)
 return dict(P=p,L=inds,UV=uv,N=n,T=t.reshape(-1,3),W=w)
def image_identity():
 rep={};normal_hash=''
 for name,hash0 in IMAGES.items():
  im=bpy.data.images.get(name);assert im is not None and tuple(im.size)==(1024,1024) and im.packed_file
  assert SHA(bytes(im.packed_file.data))==hash0
  a=np.empty(1024*1024*4,np.float32);im.pixels.foreach_get(a);a=a.reshape(1024,1024,4)
  assert np.isfinite(a).all() and np.all(a[:,:,3]==1)
  rep[name]=dict(packed_sha=hash0,pixels_f32_sha=SHA(a.tobytes()),colorspace=im.colorspace_settings.name,dimensions=list(im.size))
  if name=='procedural_clay_normal_ours':
   d=a[::-1,:,:3];u=np.rint(d.astype(float)*255).astype(np.uint8);err=float(np.max(abs(d.astype(float)-u.astype(float)/255)));assert err<=6.1e-8
   normal_hash=SHA(u.tobytes());assert normal_hash==s['normal_pixel_sha'] and im.colorspace_settings.name=='Non-Color'
   rep[name].update(pixel_u8_top_sha=normal_hash,decoding_error=err)
 return rep,normal_hash
def asset_import():
 sc=bpy.context.scene;bpy.ops.import_scene.gltf(filepath=str(ASSET));objs=[o for o in sc.objects if o.type=='MESH'];assert len(objs)==1
 ob=objs[0];bpy.context.view_layer.update();mw=np.asarray(ob.matrix_world,dtype=float);assert np.array_equal(mw,np.eye(4))
 d=fetch_data(ob.data,calculate=True);L=d['L'];ix=G['F'].ravel();assert len(L)==238080
 assert np.array_equal(d['P'][L],G['P'][ix])
 ex=G['UV'][ix].copy();ex[:,1]=1-ex[:,1];assert np.array_equal(d['UV'],ex)
 rN=normalize(G['N'][ix]);rT=normalize(G['T'][ix]);rW=G['W'][ix];rB=normalize(np.cross(rN,rT))*rW[:,None]
 n=normalize(d['N']);t=normalize(d['T']);b=normalize(np.cross(n,t))*d['W'][:,None];dots=[np.sum(i*j,axis=1) for i,j in ((n,rN),(t,rT),(b,rB))]
 assert np.median(dots[0])>=.99999 and np.median(dots[1])>=.99999 and np.median(dots[2])<-.99999
 images,ph=image_identity();assert identity(rW,d['W'],IMAGES['procedural_clay_normal_ours'],ph,s['normal_pixel_sha'],FILE(ASSET))
 assert len(ob.data.materials)==1 and len(bpy.data.materials)==1
 mat=ob.data.materials[0];assert mat.name=='earthenware_weathering_procedural';nt=mat.node_tree
 nmap=[n for n in nt.nodes if n.bl_idname=='ShaderNodeNormalMap'];assert len(nmap)==1;nmap=nmap[0];assert nmap.space=='TANGENT' and nmap.uv_map==ob.data.uv_layers.active.name=='UVMap' and nmap.inputs['Strength'].default_value==1. and not nmap.inputs['Strength'].is_linked
 l=nmap.inputs['Color'].links;assert len(l)==1 and l[0].from_node.bl_idname=='ShaderNodeTexImage';im=l[0].from_node;assert im.image.name=='procedural_clay_normal_ours' and im.image.colorspace_settings.name=='Non-Color'
 before={'nodes':sockets(nt.nodes),'edges':edges(nt)}
 ptr=pointers(ob,mat,sc)
 report=dict(loop_count=len(L),actual_sign_opposite=True,world=mw.tolist(),geometry_array_sha={k:SHA(v.tobytes()) for k,v in d.items()},frame_dots=[dict(median=float(np.median(a)),minimum=float(a.min()),maximum=float(a.max())) for a in dots],images=images,base_graph=before,adapter_graph=None,pointers=ptr,calc_calls=1)
 return d,report,ob,mat,im,nmap
def pointers(ob,mat,sc):
 return {k:int(v.as_pointer()) for k,v in (('object',ob),('mesh',ob.data),('material',mat),('node_tree',mat.node_tree),('scene',sc))}
def cache_state(d,original,ob,mat,sc,graph):
 dd=fetch_data(ob.data);im,ph=image_identity();p=pointers(ob,mat,sc);actual_graph={'nodes':sockets(mat.node_tree.nodes),'edges':edges(mat.node_tree)}
 rr=dict(pointers=p,array_sha={k:SHA(v.tobytes()) for k,v in dd.items()},array_equal={k:bool(np.array_equal(v,dd[k])) for k,v in d.items()},world_exact=bool(np.array_equal(np.asarray(ob.matrix_world,dtype=float),np.array(original['world']))),images_exact=im==original['images'] and ph==s['normal_pixel_sha'],graph_exact=actual_graph==graph,all_pass=False)
 rr['all_pass']=p==original['pointers'] and all(rr['array_equal'].values()) and rr['world_exact'] and rr['images_exact'] and rr['graph_exact'];require_keys(rr,SCHEMAS['cache']);return rr
def require_cache(rr):
 assert rr['all_pass'],rr
def reset():bpy.ops.wm.read_factory_settings(use_empty=True);return bpy.context.scene
def timing(sc,n,samples):
 sc.render.engine='CYCLES';sc.cycles.device='CPU';sc.cycles.samples=samples;sc.cycles.use_denoising=False;sc.cycles.seed=17;sc.render.threads_mode='FIXED';sc.render.threads=2
 sc.render.resolution_x=n;sc.render.resolution_y=n;sc.render.resolution_percentage=100
def synthetic():
 sc=reset();d,real,ob,mat,im,nm=asset_import()
 old=real['base_graph'];before=cache_state(d,real,ob,mat,sc,old);require_cache(before)
 graph=addG(mat.node_tree,im,nm);new={'nodes':graph['new_nodes'],'edges':graph['new_edges']}
 after=cache_state(d,real,ob,mat,sc,new);require_cache(after)
 bpy.context.view_layer.update();after_update=cache_state(d,real,ob,mat,sc,new);require_cache(after_update)
 ob.evaluated_get(bpy.context.evaluated_depsgraph_get());after_eval=cache_state(d,real,ob,mat,sc,new);require_cache(after_eval)
 real.update(adapter_graph=graph,cache_stages=[before,after,after_update,after_eval]);put('import-preflight.json',real);sc=reset()
 timing(sc,64,16);sc.cycles.use_adaptive_sampling=False;sc.render.film_transparent=False
 sc.world=bpy.data.worlds.new('Black');sc.world.use_nodes=True;sc.world.node_tree.nodes['Background'].inputs[0].default_value=(0,0,0,1)
 cd=bpy.data.cameras.new('Fixed ortho');cam=bpy.data.objects.new('Fixed ortho',cd);sc.collection.objects.link(cam);cam.location=(0,0,2);cam.rotation_euler=(0,0,0);cd.type='ORTHO';cd.ortho_scale=4.;sc.camera=cam
 vlay=sc.view_layers[0];aov=vlay.aovs.add();aov.name='EncodedNormal';aov.type='COLOR'
 patches=[];gates={};graph=[];quad_cache=[]
 for row,(a,b) in enumerate(((.15,.2),(-.15,-.2))):
  true=normalize([-a,-b,1]);rgb=(true*.5+.5).astype(np.float32)
  for col,adapt in enumerate((False,True)):
   tag=f'{row}-{int(adapt)}';x,y=(-1.+2*col,-1.+2*row)
   me=bpy.data.meshes.new(tag);me.from_pydata([(-.6,-.6,0),(.6,-.6,0),(.6,.6,0),(-.6,.6,0)],[],[(0,1,2,3)]);me.update();uv=me.uv_layers.new(name='UVMap')
   for i,xy in enumerate(((0,1),(1,1),(1,0),(0,0))):uv.data[i].uv=xy
   ob=bpy.data.objects.new(tag,me);sc.collection.objects.link(ob);ob.location=(x,y,0)
   mat=bpy.data.materials.new(tag);mat.use_nodes=True;me.materials.append(mat);nt=mat.node_tree
   d=fetch_data(me,calculate=True);assert np.all(d['W']==-1) and np.allclose(d['N'],[0,0,1],atol=1e-7) and np.allclose(d['T'],[1,0,0],atol=1e-7)
   nm=nt.nodes.new('ShaderNodeNormalMap');nm.space='TANGENT';nm.uv_map='UVMap'
   im=nt.nodes.new('ShaderNodeTexImage');data=bpy.data.images.new(tag,width=2,height=2,alpha=True,float_buffer=True);data.colorspace_settings.name='Non-Color';pixels=np.tile(np.r_[rgb,np.float32(1.)],4).astype(np.float32);data.pixels.foreach_set(pixels);data.update();im.image=data
   nt.links.new(im.outputs['Color'],nm.inputs['Color']);nt.links.new(nm.outputs['Normal'],nt.nodes['Principled BSDF'].inputs['Normal'])
   if adapt:graph.append(addG(nt,im,nm))
   actual=np.empty(16,np.float32);data.pixels.foreach_get(actual);assert np.array_equal(actual,pixels)
   scale=nt.nodes.new('ShaderNodeVectorMath');scale.operation='SCALE';scale.inputs['Scale'].default_value=.5;nt.links.new(nm.outputs['Normal'],scale.inputs[0]);add=nt.nodes.new('ShaderNodeVectorMath');add.operation='ADD';add.inputs[1].default_value=(.5,.5,.5);nt.links.new(scale.outputs['Vector'],add.inputs[0]);output=nt.nodes.new('ShaderNodeOutputAOV');output.aov_name='EncodedNormal';nt.links.new(add.outputs['Vector'],output.inputs['Color'])
   dd=fetch_data(me);assert all(np.array_equal(d[k],dd[k]) for k in d);quad_cache.append((me,d))
   patches.append(dict(tag=tag,x=x,y=y,adapt=adapt,expected=true.tolist(),source_pixel=rgb.tolist(),T=d['T'][0].tolist(),W=float(d['W'][0]),cache_before_graph_sha={k:SHA(v.tobytes()) for k,v in d.items()},cache_after_graph_exact=True))
 bpy.context.view_layer.update()
 for me,d in quad_cache:
  dd=fetch_data(me);assert all(np.array_equal(d[k],dd[k]) for k in d)
 for p in patches:
  z=world_to_camera_view(sc,cam,Vector((p['x'],p['y'],0)));assert abs(z.x-(.5+p['x']/4))<1e-7 and abs(z.y-(.5+p['y']/4))<1e-7
  p['screen']=[float(z.x*64),float(z.y*64)]
 sc.use_nodes=True;nt=sc.node_tree;nt.nodes.clear();rl=nt.nodes.new('CompositorNodeRLayers');comp=nt.nodes.new('CompositorNodeComposite');nt.links.new(rl.outputs['Image'],comp.inputs['Image'])
 fo=nt.nodes.new('CompositorNodeOutputFile');fo.base_path=str(OUT);fo.format.file_format='OPEN_EXR';fo.format.color_mode='RGBA';fo.format.color_depth='32';fo.format.exr_codec='ZIP';fo.file_slots[0].path='synthetic-AOV-';nt.links.new(rl.outputs['EncodedNormal'],fo.inputs[0]);sc.frame_set(1)
 sc.view_settings.view_transform='Standard';sc.view_settings.look='None';sc.view_settings.exposure=0;sc.view_settings.gamma=1
 f=OUT/'synthetic-AOV-0001.exr';assert not f.exists();t=time.monotonic();bpy.ops.render.render();elapsed=time.monotonic()-t;assert f.exists()
 im=bpy.data.images.load(str(f),check_existing=False);assert tuple(im.size)==(64,64);buf=np.empty(64*64*4,np.float32);im.pixels.foreach_get(buf);buf=buf.reshape(64,64,4);assert np.isfinite(buf).all()
 for p in patches:
  cx,cy=[round(x) for x in p['screen']];roi=buf[cy-1:cy+2,cx-1:cx+2,:3].astype(float);assert roi.shape==(3,3,3) and np.all((roi>=0)&(roi<=1))
  decoded=2*roi-1;unit=np.linalg.norm(decoded,axis=2);assert np.min(unit)>.99 and np.max(unit)<1.01
  mean=normalize(decoded.mean((0,1)));expected=np.array(p['expected']);ang=float(angle(mean,expected));maxang=float(angle(decoded,mean).max());u=np.sign(mean[0])==np.sign(expected[0]);v=np.sign(mean[1])==np.sign(expected[1]);gates[p['tag']]=bool(u and (v and ang<=.5 if p['adapt'] else not v and ang>20) and maxang<=.1)
  p.update(decoded_mean=mean.tolist(),angle_deg=ang,roi_max_angle=maxang,signed_U=bool(u),signed_V=bool(v),unit_range=[float(unit.min()),float(unit.max())])
 rep=dict(source_sha=FILE(Path(__file__)),aov_sha=FILE(f),patches=patches,gates=gates,graphs=graph,render_s=elapsed,wall_s=time.monotonic()-START,all_pass=all(gates.values()))
 require_keys(rep,SCHEMAS['synthetic']);put('synthetic-evidence.json',rep);assert rep['all_pass']
def verify_stored_aov():
 k=json.loads((CACHED/'synthetic-evidence.json').read_text());require_keys(k,SCHEMAS['synthetic'])
 assert k['all_pass'] and k['source_sha']==FILE(CACHED/'render.py') and k['aov_sha']==FILE(CACHED/'synthetic-AOV-0001.exr')
 imp=json.loads((CACHED/'import-preflight.json').read_text());assert imp['actual_sign_opposite'] and all(x['all_pass'] for x in imp['cache_stages']) and imp['loop_count']==238080
 assert len(k['patches'])==4 and set(k['gates'])=={'0-0','0-1','1-0','1-1'} and all(k['gates'].values())
 im=bpy.data.images.load(str(CACHED/'synthetic-AOV-0001.exr'),check_existing=False);assert tuple(im.size)==(64,64)
 buf=np.empty(64*64*4,np.float32);im.pixels.foreach_get(buf);buf=buf.reshape(64,64,4);assert np.isfinite(buf).all();patches=[]
 for p in k['patches']:
  row,col=map(int,p['tag'].split('-'));a,b=((.15,.2),(-.15,-.2))[row];expected=normalize([-a,-b,1]);assert np.array_equal(expected,np.array(p['expected']))
  cx,cy=16+32*col,16+32*row;assert [float(cx),float(cy)]==p['screen'] and bool(col)==p['adapt']
  roi=buf[cy-1:cy+2,cx-1:cx+2,:3].astype(float);assert roi.shape==(3,3,3) and np.all((roi>=0)&(roi<=1))
  decoded=2*roi-1;unit=np.linalg.norm(decoded,axis=2);assert np.min(unit)>.99 and np.max(unit)<1.01
  mean=normalize(decoded.mean((0,1)));ang=float(angle(mean,expected));maxang=float(angle(decoded,mean).max());u=np.sign(mean[0])==np.sign(expected[0]);v=np.sign(mean[1])==np.sign(expected[1])
  assert u and (v and ang<=.5 if col else not v and ang>20) and maxang<=.1
  assert np.array_equal(mean,np.array(p['decoded_mean'])) and [float(unit.min()),float(unit.max())]==p['unit_range'] and ang==p['angle_deg'] and maxang==p['roi_max_angle']
  patches.append(dict(tag=p['tag'],mean=mean.tolist(),angle_deg=ang,roi_max_angle=maxang,signed_U=bool(u),signed_V=bool(v)))
 bpy.data.images.remove(im);put('stored-aov-readback.json',dict(raw_sha=k['aov_sha'],prior_source=k['source_sha'],patches=patches,all_pass=True,no_render=True))
def camera_preflight(C,mi,ma,target,sz):
 pre={}
 for sign in (1,-1):
  sc=reset();bpy.ops.object.camera_add();cam=bpy.context.object;cam.data.clip_start=.001;sc.camera=cam
  cam.data.type='ORTHO';cam.data.ortho_scale=1.36*sz;cam.location=target+Vector((0.,-sign*3.2,.15))*sz;cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
  sc.render.resolution_x=320;sc.render.resolution_y=320;sc.render.resolution_percentage=100;bpy.context.view_layer.update()
  cw=np.asarray(cam.matrix_world,dtype=float);vm=np.asarray(cam.matrix_world.normalized().inverted(),dtype=float);bare=np.asarray(cam.matrix_world.inverted(),dtype=float);ref=C['cameras'][str(sign)]
  assert np.array_equal(cw,np.array(ref['camera_world'])) and np.array_equal(vm,np.array(ref['view_matrix'])) and cam.data.ortho_scale==ref['ortho_scale']
  errs=[]
  for q in (mi,ma,target,target+Vector((.03,0,0)),target+Vector((0,0,.03))):
   rr=world_to_camera_view(sc,cam,q);v=vm@np.r_[list(q),1];uv=np.array([.5+v[0]/cam.data.ortho_scale,.5+v[1]/cam.data.ortho_scale]);errs.append(float(np.max(abs(np.array([rr.x,rr.y])-uv))))
  assert max(errs)<1e-6
  pre[str(sign)]={'world_exact':True,'ortho_exact':True,'normalized_inverse_exact':True,'bare_inverse_changed_count':int((bare!=vm).sum()),'bare_inverse_max_diff':float(abs(bare-vm).max()),'projection_maxerror':max(errs),'camera_world':cw.tolist(),'view_matrix':vm.tolist()}
 put('camera-preflight.json',dict(signs=pre,all_pass=True,no_render=True,capture_source_sha=FILE(BEST/'capture_camera.py')))
def actual():
 verify_stored_aov()
 assert FILE(TIME_HELPER)==TIME_HELPER_SHA;sp=importlib.util.spec_from_file_location('png_time_gate',TIME_HELPER);pm=importlib.util.module_from_spec(sp);sp.loader.exec_module(pm)
 sc=reset();bpy.ops.import_scene.gltf(filepath=str(BASE));objs=[o for o in sc.objects if o.type=='MESH'];assert len(objs)==1
 points=[o.matrix_world@Vector(b) for o in objs for b in o.bound_box];mi=Vector(tuple(min(q[i] for q in points) for i in range(3)));ma=Vector(tuple(max(q[i] for q in points) for i in range(3)));target=(mi+ma)*.5;sz=max(ma-mi)
 C=json.loads(CAMERA.read_text());assert [list(mi),list(ma)]==C['base_bounds'];camera_preflight(C,mi,ma,target,sz)
 rep={'inputs':locked,'source_sha':FILE(Path(__file__)),'bounds_frozen_from_base':[list(mi),list(ma)],'ortho_scale':1.36*sz,'renders':[],'all_pass':False}
 renderstart=time.monotonic();rep['loop_source_sha']={};first=None;firstgraph=None;firstimages=None
 for sign in (1,-1):
  sc=reset();d,proof,ob,jar_mat,im,nm=asset_import()
  if first is None:
   first={k:proof['geometry_array_sha'][k] for k in ('P','L','UV','N','W')};firstgraph=proof['base_graph'];firstimages=proof['images']
  assert {k:proof['geometry_array_sha'][k] for k in first}==first and proof['base_graph']==firstgraph and proof['images']==firstimages
  p=OUT/f'loop-source-{sign:+d}.npz';assert not p.exists();np.savez_compressed(p,**d);rep['loop_source_sha'][str(sign)]=FILE(p)
  bpy.ops.mesh.primitive_plane_add(size=20*sz,location=(0,0,0));ground=bpy.context.object
  mat=bpy.data.materials.new('Ground');mat.use_nodes=True;mat.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.25,.24,.22,1);ground.data.materials.append(mat)
  bpy.ops.object.camera_add();cam=bpy.context.object;cam.data.clip_start=.001;sc.camera=cam
  def area(name,of,energy,size):
   d=bpy.data.lights.new(name,'AREA');d.energy=energy*sz*sz;d.shape='DISK';d.size=size*sz
   o=bpy.data.objects.new(name,d);sc.collection.objects.link(o);o.location=target+Vector((sign*of[0],sign*of[1],of[2]))*sz;o.rotation_euler=(target-o.location).to_track_quat('-Z','Y').to_euler()
  area('Key',(-1.2,-1.6,2.1),105,.95);area('Fill',(1.45,-.5,1.1),30,1.2)
  sc.world=bpy.data.worlds.new('Studio');sc.world.use_nodes=True;sc.world.node_tree.nodes['Background'].inputs[0].default_value=(.22,.22,.22,1);sc.world.node_tree.nodes['Background'].inputs[1].default_value=.22
  cam.data.type='ORTHO';cam.data.ortho_scale=1.36*sz;cam.location=target+Vector((0.,-sign*3.2,.15))*sz;cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
  timing(sc,320,16);sc.render.image_settings.file_format='PNG';sc.view_settings.view_transform='AgX'
  bpy.context.view_layer.update()
  ref=C['cameras'][str(sign)]
  def scene_witness():
   cw=np.asarray(cam.matrix_world,dtype=float);vm=np.asarray(cam.matrix_world.normalized().inverted(),dtype=float)
   assert np.array_equal(cw,np.array(ref['camera_world'])) and np.array_equal(vm,np.array(ref['view_matrix'])) and cam.data.ortho_scale==ref['ortho_scale']
   checks=[]
   for q in (mi,ma,target,target+Vector((.03,0,0)),target+Vector((0,0,.03))):
    r=world_to_camera_view(sc,cam,q);v=vm@np.r_[list(q),1];uv=np.array([.5+v[0]/cam.data.ortho_scale,.5+v[1]/cam.data.ortho_scale]);checks.append(float(np.max(abs(np.array([r.x,r.y])-uv))))
   assert max(checks)<1e-6
   return dict(camera=ref,projection_error=checks,lights={n:{'matrix':[list(z) for z in sc.objects[n].matrix_world],'energy':sc.objects[n].data.energy,'size':sc.objects[n].data.size,'shape':sc.objects[n].data.shape} for n in ('Key','Fill')},ground={'matrix':[list(z) for z in ground.matrix_world],'material':sockets(mat.node_tree.nodes)},world=sockets(sc.world.node_tree.nodes),render=dict(engine=sc.render.engine,samples=sc.cycles.samples,seed=sc.cycles.seed,denoise=sc.cycles.use_denoising,adaptive=sc.cycles.use_adaptive_sampling,threads=sc.render.threads,device=sc.cycles.device,view=sc.view_settings.view_transform,exposure=sc.view_settings.exposure,gamma=sc.view_settings.gamma,look=sc.view_settings.look,res=[sc.render.resolution_x,sc.render.resolution_y,sc.render.resolution_percentage],compositor=sc.use_nodes))
  witness=scene_witness();oldgraph=proof['base_graph'];current_graph=oldgraph
  for label in ('A','B'):
   if label=='B':
    # Prior A post-render cache and exact old image already passed. No re-import/recalc.
    graph=addG(jar_mat.node_tree,im,nm);current_graph={'nodes':graph['new_nodes'],'edges':graph['new_edges']};proof=dict(proof,adapter_graph=graph)
    bpy.context.view_layer.update()
   pre=cache_state(d,proof,ob,jar_mat,sc,current_graph)
   put(f'cache-{label}-{sign:+d}-before.json',pre);require_cache(pre);assert scene_witness()==witness
   path=OUT/f'{label}-{sign:+d}.png';assert not path.exists();sc.render.filepath=str(path);assert time.monotonic()-renderstart<120
   t=time.monotonic();bpy.ops.render.render(write_still=True);secs=time.monotonic()-t
   same=None;timing_values=None
   if label=='A':
    same,actual_time,old_time=pm.exact(path.read_bytes(),(BEST/f'shoulder-{sign:+d}.png').read_bytes());timing_values={'actual':actual_time,'old':old_time,'helper_sha':TIME_HELPER_SHA}
   post=cache_state(d,proof,ob,jar_mat,sc,current_graph);put(f'cache-{label}-{sign:+d}-after.json',post);same_scene=scene_witness()==witness
   row=dict(file=path.name,sign=sign,variant=label,seconds=secs,sha=FILE(path),baseline_non_time_IDAT_exact=same,baseline_timing_values=timing_values,geometry_and_graph=proof,scene=witness,cache_before=pre,cache_after=post,scene_after_equal=same_scene);require_keys(row,SCHEMAS['render_row']);rep['renders'].append(row)
   rep['wall_s']=time.monotonic()-renderstart;put('render-evidence.json',rep)
   assert (same if label=='A' else True) and rep['wall_s']<=120 and same_scene
   require_cache(post)
 rep['all_pass']=True;rep['after_locks']=locks();require_keys(rep,SCHEMAS['render']);assert set(rep['loop_source_sha'])=={'1','-1'} and [(e['sign'],e['variant']) for e in rep['renders']]==[(1,'A'),(1,'B'),(-1,'A'),(-1,'B')];put('render-evidence.json',rep)
assert not SYN
actual()
