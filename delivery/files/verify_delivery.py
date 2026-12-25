"""Open delivery independently and render one matched existing front benchmark.
Usage: blender -b --python-exit-code 1 --python verify_delivery.py -- FRESH_DELIVERY_FOLDER
"""
from pathlib import Path
import sys,json,time,hashlib
import numpy as np
import bpy
d=Path(sys.argv[sys.argv.index('--')+1]).resolve()
report=json.loads((d/'dimensions.json').read_text())
out=d/'verification.png';assert not out.exists()
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(d/'jar.glb'))
objects=[o for o in bpy.context.scene.objects if o.type=='MESH']
assert len(objects)==1,[(o.name,len(o.data.vertices)) for o in objects]
ob=objects[0]
assert len(ob.data.polygons)==report['native_triangles']
assert len(ob.data.uv_layers)==len(report['uv_layers'])
pts=np.empty(len(ob.data.vertices)*3,np.float32);ob.data.vertices.foreach_get('co',pts)
pts=pts.reshape(-1,3).astype(np.float64);w=np.asarray(ob.matrix_world,dtype=np.float64)
pts=pts@w[:3,:3].T+w[:3,3];dims=pts.max(0)-pts.min(0)
assert np.allclose(dims,report['dimensions_xyz_m'],atol=1.e-6,rtol=0)
glb={'triangle_count':len(ob.data.polygons),'imported_vertices':len(ob.data.vertices),'dimensions_m':dims.tolist(),'uv_layer_count':len(ob.data.uv_layers),'attributes':[a.name for a in ob.data.attributes]}
print('FRESH_GLTF',json.dumps(glb),flush=True)
# GLB carries geometry and three UVs, while the native file reconstructs the
# retained mixed material and normal/Bump graph using the delivered images.
bpy.ops.wm.open_mainfile(filepath=str(d/'jar.blend'))
sc=bpy.context.scene;ob,=[o for o in sc.objects if o.type=='MESH' and o.name.startswith('earthenware-jar')]
assert len(ob.data.polygons)==report['native_triangles']
assert len(ob.data.vertices)==report['native_vertex_count']
assert [u.name for u in ob.data.uv_layers]==report['uv_layers']
assert sc.unit_settings.system=='METRIC' and sc.unit_settings.scale_length==1.
points=np.empty(len(ob.data.vertices)*3,np.float32);ob.data.vertices.foreach_get('co',points)
points=points.reshape(-1,3).astype(np.float64);w=np.asarray(ob.matrix_world,dtype=np.float64)
points=points@w[:3,:3].T+w[:3,3];native_dims=points.max(0)-points.min(0)
assert np.array_equal(native_dims,np.asarray(report['dimensions_xyz_m']))
checked=[]
for texture in report['textures']:
 f=d/'textures'/texture['name'];assert f.is_file()
 assert hashlib.sha256(f.read_bytes()).hexdigest()==texture['sha256']
 im,=[i for i in bpy.data.images if Path(bpy.path.abspath(i.filepath)).name==f.name]
 assert Path(bpy.path.abspath(im.filepath)).resolve()==f.resolve()
 assert len(im.pixels)>0 and list(im.size)==texture['dimensions'] and im.colorspace_settings.name=='Non-Color' and im.has_data
 for mat in ob.data.materials:
  assert any(n.bl_idname=='ShaderNodeTexImage' and n.image==im and n.outputs['Color'].is_linked for n in mat.node_tree.nodes)
 checked.append(f.name)
# Exactly one actual render of original front setup. No art revision, no new pass.
sc.render.filepath=str(out);t=time.monotonic();bpy.ops.render.render(write_still=True)
assert out.is_file()
res={'status':'fresh deliverable reopened and rendered','glb':glb,'native_dimensions_m':native_dims.tolist(),
 'native_mesh_vertices':len(ob.data.vertices),'uv_layers':report['uv_layers'],'textures_reopened':checked,
 'render_s':time.monotonic()-t,'render_sha256':hashlib.sha256(out.read_bytes()).hexdigest(),'size':[sc.render.resolution_x,sc.render.resolution_y],
 'shader_scope':'native Blender exact graph with 16-bit linear maps quantized from original float fields'}
(d/'verification.json').write_text(json.dumps(res,indent=2)+'\n')
print('DELIVERY_FRESH_VERIFY',json.dumps(res),flush=True)
