from pathlib import Path
import sys,json,time,hashlib
import bpy,numpy as np
from mathutils import Vector
out=Path(__file__).resolve().parent
sys.path.insert(0,str(out))
from png_exact import exact,preflight
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
plan='bc81b8ffce8785ab72bc00ed2c8c2d5944958530e3963be6363a157c9c1b537e'
assert sha(out/'PLAN.md')==plan
continuation_plan='cb1b4a83059bf57f4549c82be596b1e5425d04b5ff348d0e2febe1fd8e2a1f4a'
assert sha(out/'CONTINUATION_PLAN.md')==continuation_plan
assert sha(out/'png_exact.py')=='8728598300cef13dd9033b75bb9d83dcbce3730517f8abaf0be5f27438b0661c'
assert sha(out/'render.py')=='a50aca499fc353b0b6970f4892d2f34e289eaeffc3a482cdfd8e7b469573b6f0'
assert sha(out/'render.log')=='f275467bc4f3ccba87f2de8db5385ff1f73710353cd74d5ac94130459298bba1'
assert sha(out/'render-evidence.json')=='bc3e6cbfff613e0396d91705d6d25cad2c89f7b5021e33abcc6c21c148290548'
assert sha(out/'A-+1.png')=='502b65d7638be24b1c638c92d5b71de852efeafa42e0a7c75eecbdab4fce314a'
assert all(not (out/f).exists() for f in ('B-+1.png','A--1.png','B--1.png'))
preflight_checks=preflight(out)
old=out.parent/'propmesh-shoulder-private-20261225';path=old/'shoulder.glb';base=out.parent/'propmesh-rim-review/base.glb'
assert sha(path)=='1ce63031ec96d459b773bd6fb6964687f61707536069a204ca0fb2f3a3eb32ed'
assert sha(base)=='59e72614bbba5702679280845525869614bb5cd48eb61b23468e048b21293814'
assert sha(old/'render.py')=='3305cbb46e0bdf4db554b174d35b40c9b147dd576f5fcac8932ad32d4404bfd3'
assert sha(old/'shoulder-+1.png')=='091fad586ffc9fc226002237411d6e2ca9ca8cb99e92b53063cc9473fde20413'
assert sha(old/'shoulder--1.png')=='db7c8a4fc77299cc7f1253973ce51250697833a96a996f648f6410a23a15cb35'
assert bpy.app.version==(4,3,2)
def bounds(path):
 bpy.ops.wm.read_factory_settings(use_empty=True)
 bpy.ops.import_scene.gltf(filepath=str(path))
 objs=[o for o in bpy.context.scene.objects if o.type=='MESH'];assert len(objs)==1
 points=[o.matrix_world@Vector(b) for o in objs for b in o.bound_box]
 mi=Vector(tuple(min(q[i] for q in points) for i in range(3)));ma=Vector(tuple(max(q[i] for q in points) for i in range(3)));return mi,ma
mi,ma=bounds(base);target=(mi+ma)*.5;sz=max(ma-mi)
start=time.monotonic();evidence=json.loads((out/'render-evidence.json').read_text())
assert len(evidence['renders'])==1 and evidence['renders'][0]['file']=='A-+1.png'
assert evidence['bounds_frozen_from_base']==[list(mi),list(ma)] and evidence['ortho_scale']==1.36*sz
evidence['original_wall_s']=evidence['wall_s'];evidence['continuation_plan_sha256']=continuation_plan;evidence['continuation_source_sha256']=sha(Path(__file__));evidence['original_evidence_sha256']=sha(out/'render-evidence.json');evidence['comparator_preflight']=preflight_checks;evidence['renders'][0]['strict_nontime_payload_equal']=True
def write():
 evidence['wall_s']=time.monotonic()-start;(out/'continuation-evidence.json').write_text(json.dumps(evidence,indent=2,allow_nan=False))
def canon(v):
 if isinstance(v,(bool,str,float,int)) or v is None:return v
 if isinstance(v,bpy.types.ID):return (type(v).__name__,v.name)
 try:return [canon(x) for x in v]
 except TypeError:return str(v)
def state(mat):
 nt=mat.node_tree;d={}
 for n in nt.nodes:
  x={'type':n.bl_idname,'socket_values':{a.identifier:canon(getattr(a,'default_value',None)) for a in n.inputs}}
  if n.bl_idname=='ShaderNodeTexImage':
   im=n.image;assert im.packed_file is not None
   x['image']={'sha256':hashlib.sha256(im.packed_file.data).hexdigest(),'colorspace':im.colorspace_settings.name,'size':list(im.size),'name':im.name};x['mode']=[n.interpolation,n.extension,n.projection,n.projection_blend]
  if n.bl_idname=='ShaderNodeNormalMap':x['space']=[n.space,n.uv_map]
  if n.bl_idname=='ShaderNodeBsdfPrincipled':x['bsdf']=[n.distribution,n.subsurface_method]
  d[n.name]=x
 return {'nodes':d,'links':sorted([l.from_node.name,l.from_socket.identifier,l.to_node.name,l.to_socket.identifier] for l in nt.links)}
def fget(col,prop,width,dt):
 a=np.empty(len(col)*width,dtype=dt);col.foreach_get(prop,a);return hashlib.sha256(a.tobytes()).hexdigest()
def geom(o):
 m=o.data;m.calc_loop_triangles();return {'matrix':canon(o.matrix_world),'v':len(m.vertices),'t':len(m.loop_triangles),'position':fget(m.vertices,'co',3,np.float32),'vertex_normal':fget(m.vertices,'normal',3,np.float32),'triangle_index':fget(m.loop_triangles,'vertices',3,np.int32),'loop_index':fget(m.loops,'vertex_index',1,np.int32),'poly_material_index':fget(m.polygons,'material_index',1,np.int32),'uv':{l.name:fget(l.uv,'vector',2,np.float32) for l in m.uv_layers},'corner_normal':fget(m.corner_normals,'vector',3,np.float32)}
contracts={1:evidence['renders'][0]['live_contract']}
write()
for sign in (1,-1):
 for label in ('A','B'):
  if sign==1 and label=='A':continue
  assert (label,sign) in (('B',1),('A',-1),('B',-1))
  assert not (out/f'{label}-{sign:+d}.png').exists()
  bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene
  bpy.ops.import_scene.gltf(filepath=str(path))
  objs=[o for o in sc.objects if o.type=='MESH'];assert len(objs)==1;jar=objs[0]
  assert len(jar.data.materials)==1;material=jar.data.materials[0];pbr=[n for n in material.node_tree.nodes if n.bl_idname=='ShaderNodeBsdfPrincipled'];assert len(pbr)==1;bsdf=pbr[0]
  diffuse=bsdf.inputs['Diffuse Roughness'];assert diffuse.default_value==0.0 and not diffuse.is_linked
  assert all(bsdf.inputs[x].is_linked for x in ('Base Color','Normal','Roughness'))
  assert bsdf.inputs['IOR'].default_value==1.5 and bsdf.inputs['Specular IOR Level'].default_value==.5
  orig=state(material)
  if label=='B':diffuse.default_value=.541
  changed=state(material);expected=json.loads(json.dumps(orig));
  if label=='B':expected['nodes'][bsdf.name]['socket_values'][diffuse.identifier]=float(diffuse.default_value);assert abs(float(diffuse.default_value)-.541)<1e-6
  # JSON normalized tuples and floats to compare exact node/link/image payload.
  assert json.loads(json.dumps(changed))==expected
  bpy.ops.mesh.primitive_plane_add(size=20*sz,location=(0,0,0));ground=bpy.context.object
  mat=bpy.data.materials.new('Ground');mat.use_nodes=True;mat.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.25,.24,.22,1);ground.data.materials.append(mat)
  bpy.ops.object.camera_add();cam=bpy.context.object;cam.data.clip_start=.001;sc.camera=cam
  def area(name,of,energy,size):
   d=bpy.data.lights.new(name,'AREA');d.energy=energy*sz*sz;d.shape='DISK';d.size=size*sz
   o=bpy.data.objects.new(name,d);sc.collection.objects.link(o);o.location=target+Vector((sign*of[0],sign*of[1],of[2]))*sz;o.rotation_euler=(target-o.location).to_track_quat('-Z','Y').to_euler()
  area('Key',(-1.2,-1.6,2.1),105,.95);area('Fill',(1.45,-.5,1.1),30,1.2)
  sc.world=bpy.data.worlds.new('Studio');sc.world.use_nodes=True;sc.world.node_tree.nodes['Background'].inputs[0].default_value=(.22,.22,.22,1);sc.world.node_tree.nodes['Background'].inputs[1].default_value=.22
  cam.data.type='ORTHO';cam.data.ortho_scale=1.36*sz;cam.location=target+Vector((0.,-sign*3.2,.15))*sz;cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
  sc.render.engine='CYCLES';sc.cycles.device='CPU';sc.cycles.samples=16;sc.cycles.use_denoising=False;sc.cycles.seed=17;sc.render.threads_mode='FIXED';sc.render.threads=2
  sc.render.image_settings.file_format='PNG';sc.view_settings.view_transform='AgX';sc.render.resolution_x=320;sc.render.resolution_y=320;sc.render.resolution_percentage=100
  bpy.context.view_layer.update()
  proof={'geom':geom(jar),'material_unmodified':orig,'ground_geom':geom(ground),'ground_mat':state(mat),'camera':{'matrix':canon(cam.matrix_world),'scale':cam.data.ortho_scale,'type':cam.data.type},'lights':{o.name:{'matrix':canon(o.matrix_world),'energy':o.data.energy,'shape':o.data.shape,'size':o.data.size,'color':list(o.data.color)} for o in sc.objects if o.type=='LIGHT'},'world':[canon(sc.world.node_tree.nodes['Background'].inputs[i].default_value) for i in (0,1)],'renderer':[sc.render.engine,sc.cycles.device,sc.cycles.samples,sc.cycles.use_denoising,sc.cycles.seed,sc.render.threads_mode,sc.render.threads,sc.view_settings.view_transform,sc.render.resolution_x,sc.render.resolution_y]}
  if label=='A':contracts[sign]=proof
  else:assert json.dumps(contracts[sign],sort_keys=True)==json.dumps(proof,sort_keys=True)
  p=out/f'{label}-{sign:+d}.png';sc.render.filepath=str(p);t=time.monotonic();assert t-start<100
  bpy.ops.render.render(write_still=True);actual=sha(p);reference=sha(old/f'shoulder-{sign:+d}.png') if label=='A' else None
  evidence['renders'].append(dict(file=p.name,seconds=time.monotonic()-t,sha256=actual,reference_sha256=reference,control_byte_equal=(actual==reference) if label=='A' else None,live_contract=proof,changed_diffuse=float(diffuse.default_value),live_actual_material=changed));write()
  if label=='A':
   ok=exact(p.read_bytes(),(old/f'shoulder-{sign:+d}.png').read_bytes());evidence['renders'][-1]['strict_nontime_payload_equal']=ok;write();assert ok,'A reverse differs outside precisely named timing metadata'
assert sha(path)==evidence['asset_sha256']
assert len(evidence['renders'])==4
assert sha(out/'A-+1.png')=='502b65d7638be24b1c638c92d5b71de852efeafa42e0a7c75eecbdab4fce314a'
assert sha(out/'render-evidence.json')==evidence['original_evidence_sha256']
evidence['render_contract_pass']=True;write()
