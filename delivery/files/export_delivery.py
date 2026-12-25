"""Export the retained midpoint front benchmark without altering its object.
No network; Python stdlib, NumPy/SciPy in Blender 4.3.2. Existing exact source is
run to build the scene; only the final render is replaced by export.
Usage: blender -b --python-exit-code 1 --python export_delivery.py -- SOURCE_ROOT OUTPUT_DIR
"""
from pathlib import Path
import sys,hashlib,ast,shutil,json,struct,zlib,os
import numpy as np
import bpy
args=sys.argv[sys.argv.index('--')+1:]
assert len(args)==2
root=Path(args[0]).resolve();dst=Path(args[1]).resolve()
assert dst.is_dir() and not (dst/'jar.blend').exists()
src=root/'generate_original.py'
raw=src.read_bytes()
assert hashlib.sha256(raw).hexdigest()=='344e38fa435626ddc63da5eefcce7cfc28c9d71ad0364ea08f8fb3e8a35ce4ea'
s=raw.decode('utf-8')
mark='# One actual candidate image, compare to the prior same 125 mm A/B diagnostic.'
assert s.count(mark)==1
# Original execution uses exact own earlier inputs at their original relative paths.
sys.argv=[sys.argv[0],'--',str(root),str(dst/'not-rendered.png'),'640']
scope={'__name__':'__main__','__file__':str(src)}
exec(compile(s[:s.index(mark)],str(src),'exec'),scope)
globals().update({k:scope[k] for k in ('sc','ob','cut','col_img','height_img','inner_color','inner_height')})
# The saved benchmark's Blender coordinates already represent meters.
sc.unit_settings.system='METRIC';sc.unit_settings.scale_length=1.
td=dst/'textures';td.mkdir()
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def chunk(kind,data):
 return struct.pack('>I',len(data))+kind+data+struct.pack('>I',zlib.crc32(kind+data)&0xffffffff)
def png16(path,a):
 # Native arrays from Blender are bottom-up; PNG rows are top-down. Linear
 # channels use no gamma declaration. 16-bit UNORM stores existing data, not light.
 aa=np.rint(np.clip(a[::-1],0,1)*65535.).astype('>u2')
 h,w=aa.shape[:2];channels=1 if aa.ndim==2 else aa.shape[2]
 assert channels in (1,3,4)
 rows=aa.view(np.uint8).reshape(h,-1)
 co=zlib.compressobj(6)
 prior=np.zeros(rows.shape[1],np.uint8);pieces=[]
 for row in rows:
  # Up-filter stream, exact bytes.
  diff=np.subtract(row,prior,dtype=np.uint8)
  pieces.append(co.compress(b'\x02'+diff.tobytes()))
  prior=row
 pieces.append(co.flush())
 path.write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>2I5B',w,h,16,{1:0,3:2,4:6}[channels],0,0,0))+chunk(b'IDAT',b''.join(pieces))+chunk(b'IEND',b''))
def png8_rgb(path,a):
 # Auxiliary standard sRGB color preview; the native shader uses the 16-bit
 # packed linear RGB/A roughness texture instead.
 c=np.where(a<=.0031308,12.92*a,1.055*np.power(np.maximum(a,0),1./2.4)-.055)
 rgb=np.rint(np.clip(c[::-1],0,1)*255.).astype(np.uint8);h,w=rgb.shape[:2]
 rows=rgb.reshape(h,-1);co=zlib.compressobj(6);prior=np.zeros(rows.shape[1],np.uint8);pieces=[]
 for row in rows:
  pieces.append(co.compress(b'\x02'+np.subtract(row,prior,dtype=np.uint8).tobytes()));prior=row
 pieces.append(co.flush())
 path.write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>2I5B',w,h,8,2,0,0,0))+chunk(b'sRGB',b'\x00')+chunk(b'IDAT',b''.join(pieces))+chunk(b'IEND',b''))
def image_array(im):
 w,h=map(int,im.size);r=np.empty(w*h*4,np.float32);im.pixels.foreach_get(r);return r.reshape(h,w,4)
records=[]
new_images=[]
for im,label,height in [(col_img,'outer-clay-rgb-roughness',False),(height_img,'outer-height',True),(inner_color,'inner-clay-rgb-roughness',False),(inner_height,'inner-height',True)]:
 a=image_array(im);path=td/(label+'.png')
 png16(path,a[:,:,0] if height else a)
 if not height:png8_rgb(td/(label.replace('-clay-rgb-roughness','-basecolor-srgb')+'.png'),a[:,:,:3])
 # Replace only data's file encoding, preserving map nodes/UV/masks and shading.
 new=bpy.data.images.load(str(path),check_existing=False);new.colorspace_settings.name='Non-Color';new.alpha_mode='CHANNEL_PACKED'
 new_pixels=image_array(new)
 d=float(np.max(np.abs(new_pixels[:,:,0]-a[:,:,0]))) if height else float(np.max(np.abs(new_pixels-a)))
 assert d<=2.5e-5,(label,d)
 for mat in cut.materials:
  for node in mat.node_tree.nodes:
   if node.bl_idname=='ShaderNodeTexImage' and node.image==im:node.image=new
 new.filepath='//textures/'+path.name
 new_images.append(new)
 records.append({'name':path.name,'dimensions':list(map(int,im.size)),'png_bit_depth':16,'linear':True,'max_normalized_roundtrip_error':d,'sha256':sha(path),'bytes':path.stat().st_size})
 bpy.data.images.remove(im)
 del a,new_pixels
 print('EXPORTED_TEXTURE',records[-1],flush=True)
# Embedded original own images keep all pre-existing texture/material inputs.
for im in tuple(bpy.data.images):
 if im in new_images or im.type=='RENDER_RESULT' or im.users==0:continue
 if not im.packed_file:
  im.pack()
# Keep exact native geometry, graph, all of original 3 UVs and attribute masks.
# The studio controls are in the scene; only jar object is exported to GLB.
pv=np.empty(len(cut.vertices)*3,np.float32);cut.vertices.foreach_get('co',pv);pv=pv.reshape(-1,3)
from mathutils import Vector
world=np.asarray(ob.matrix_world,dtype=np.float64)
pw=(pv.astype(np.float64)@world[:3,:3].T+world[:3,3])
dims=pw.max(0)-pw.min(0)
report={'source':'retained visual-midpoint-front-benchmark-20261225 exact generator','native_vertex_count':len(cut.vertices),'native_triangles':len(cut.polygons),'bounds_min_m':pw.min(0).tolist(),'bounds_max_m':pw.max(0).tolist(),'dimensions_xyz_m':dims.tolist(),'uv_layers':[u.name for u in cut.uv_layers],'textures':records,'shape_units':'meter; glTF +Y up, Blender +Z up','glb_shading':'geometry with UVs, material slots, custom mask attributes; native Blender scene carries actual mixed material; separate 16-bit PNG linear RGB/roughness A and height maps (h=(v-0.5)*0.002 m)','geometry_changed':False,'photo_assets_included':False,'material_encoding_only':'16-bit lossless PNG quantization of prior float texture values, actual source generator retained for original float fields'}
(dst/'dimensions.json').write_text(json.dumps(report,indent=2)+'\n')
# Save exact native mesh/node graph and external images with relative paths.
sc.render.filepath='//verification.png'
bpy.ops.wm.save_as_mainfile(filepath=str(dst/'jar.blend'),compress=True,relative_remap=False)
print('NATIVE_SCENE_SAVED', (dst/'jar.blend').stat().st_size,flush=True)
# glTF standard cannot carry the whole Blender shader graph. Preserve all
# original UVs and material assignments in the portable shape; custom masks
# are exported under glTF's underscore-names. No shape simplification/quantization.
for a in ('clayExternalMask','clayInnerUpperMask','upperOuterIsotropicNormals'):
 old=cut.attributes[a];new=cut.attributes.new(name='_'+a,type='FLOAT',domain='POINT')
 v=np.empty(len(old.data),np.float32);old.data.foreach_get('value',v);new.data.foreach_set('value',v)
for o in bpy.context.selected_objects:o.select_set(False)
ob.select_set(True);bpy.context.view_layer.objects.active=ob
bpy.ops.export_scene.gltf(filepath=str(dst/'jar.glb'),check_existing=False,use_selection=True,export_format='GLB',export_materials='PLACEHOLDER',export_texcoords=True,export_normals=True,export_tangents=False,export_attributes=True,export_vertex_color='NONE',export_all_vertex_colors=False,export_shared_accessors=True,export_yup=True,export_animations=False,export_cameras=False,export_lights=False,export_draco_mesh_compression_enable=False,export_copyright='MIT License - proofgauge, authored procedural asset')
print('GLB_SAVED', (dst/'jar.glb').stat().st_size,flush=True)
# Check actual GLB content (no render). The original face sum and transformed
# coordinate bounds must be preserved; all UV layers and the masks are present.
with (dst/'jar.glb').open('rb') as file:
 magic,version,full=struct.unpack('<4sII',file.read(12));n,kind=struct.unpack('<I4s',file.read(8));g=json.loads(file.read(n))
assert magic==b'glTF' and version==2 and full==(dst/'jar.glb').stat().st_size
prims=[p for m in g['meshes'] for p in m['primitives']]
assert len(prims)>=1 and sum(g['accessors'][p['indices']]['count']//3 for p in prims)==len(cut.polygons)
pos_acc=[g['accessors'][p['attributes']['POSITION']] for p in prims]
lo=np.min([a['min'] for a in pos_acc],axis=0);hi=np.max([a['max'] for a in pos_acc],axis=0)
glb_dims=hi-lo
assert np.allclose(sorted(glb_dims),sorted(dims),atol=1e-6,rtol=0),(glb_dims,dims)
report['glb_geometry']={'triangles':sum(g['accessors'][p['indices']]['count']//3 for p in prims),'dims_xyz_m':glb_dims.tolist(),'primitive_attributes':[list(p['attributes']) for p in prims],'sha256':sha(dst/'jar.glb'),'bytes':(dst/'jar.glb').stat().st_size}
assert all(all('TEXCOORD_'+str(i) in p['attributes'] for i in range(len(cut.uv_layers))) for p in prims)
report['native_blend']={'sha256':sha(dst/'jar.blend'),'bytes':(dst/'jar.blend').stat().st_size}
(dst/'dimensions.json').write_text(json.dumps(report,indent=2)+'\n')
print('DELIVERY_EXPORT',json.dumps(report),flush=True)
