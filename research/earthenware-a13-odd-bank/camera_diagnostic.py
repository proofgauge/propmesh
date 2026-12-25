from pathlib import Path
import bpy,json,hashlib,time,math
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
P=Path(__file__).resolve().parent
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(P/'actual-evidence.json')=='a4b6b4a72544144055bba62a7f1975133ee9f12f08edc97835c467f81699870f'
assert sha(P/'actual.log')=='79d9fd5cb3702899aa91d9a3b4b2eb083595efe3d70819969b8207da92e49bbe'
assert sha(P/'probe.py')=='d118366e5a20ee9fd0b775666bac832179d8c5acd380e21a66465f55bfd1019d'
assert sha(P/'fields.npz')=='6904af67c46357533c1d9ae6cdd63eb6bec375381cca15be3893576efaed04c0'
assert bpy.app.version==(4,3,2)
t=time.monotonic();bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene
cd=bpy.data.cameras.new('fixed');cam=bpy.data.objects.new('fixed',cd);sc.collection.objects.link(cam);cam.location=(0,0,.15);cam.rotation_euler=(-cam.location).to_track_quat('-Z','Y').to_euler();cd.type='ORTHO';cd.ortho_scale=.097536;cd.clip_start=.001;cd.clip_end=1;sc.camera=cam
sc.render.resolution_percentage=100;sc.render.resolution_x=96;sc.render.resolution_y=48;bpy.context.view_layer.update()
step=.001016
points={'O':(0,0,0),'X+':(step,0,0),'X-':(-step,0,0),'Y+':(0,step,0),'Y-':(0,-step,0),'left_tile':(-.024384,0,0),'right_tile':(.024384,0,0),'left_outer':(-.048768,0,0),'right_outer':(.048768,0,0),'bottom':(0,-.024384,0),'top':(0,.024384,0),'corner_BL':(-.048768,-.024384,0),'corner_TR':(.048768,.024384,0),'bank_zdepth':(step,step,-.006)}
def measure(name):
 frame=cam.data.view_frame(scene=sc); xs=[v.x for v in frame];ys=[v.y for v in frame];xmin,xmax=min(xs),max(xs);ymin,ymax=min(ys),max(ys)
 inv=cam.matrix_world.inverted();q=cam.matrix_world.to_quaternion();r={};
 for k,v in points.items():
  local=inv@Vector(v);projection=world_to_camera_view(sc,cam,Vector(v));ind=[(local.x-xmin)/(xmax-xmin),(local.y-ymin)/(ymax-ymin)]
  r[k]={'world':v,'camera_local':list(local),'blender_ndc':list(projection),'pixel_bottom_origin':[float(projection.x*96),float(projection.y*48)],'independent_frame_projection':[float(ind[0]*96),float(ind[1]*48)],'error_px':[float((projection.x-ind[0])*96),float((projection.y-ind[1])*48)]}
 o=r['O']['pixel_bottom_origin'];dx=[r['X+']['pixel_bottom_origin'][k]-o[k] for k in (0,1)];dy=[r['Y+']['pixel_bottom_origin'][k]-o[k] for k in (0,1)]
 return {'name':name,'rotationEuler':list(cam.rotation_euler),'quaternion':list(q),'matrix_world':[list(row) for row in cam.matrix_world],'camera_world_basis':{k:list(q@Vector(v)) for k,v in {'right':(1,0,0),'up':(0,1,0),'back':(0,0,1)}.items()},'sensor_fit':cd.sensor_fit,'ortho_scale':cd.ortho_scale,'frame_local_corners':[list(v) for v in frame],'actual_camera_frame_m':[xmax-xmin,ymax-ymin],'actual_pixels_per_m':[96/(xmax-xmin),48/(ymax-ymin)],'pixel_delta_x_world':dx,'pixel_delta_y_world':dy,'plan_axis_projection_pass':abs(dx[0]-1)<1e-4 and abs(dy[1]-1)<1e-4 and abs(dx[1])<1e-4 and abs(dy[0])<1e-4,'points':r}
original=measure('exact original untouched camera')
# Counterfactual in camera-only fixture: no geometry loaded or rendered, preserve dimensions/locale.
cam.rotation_euler=(0,0,0);bpy.context.view_layer.update();aligned=measure('explicit face-on identity orientation counterfactual')
result={'probe_source_sha256':sha(Path(__file__)),'A13_geometry_file_sha256':sha(P/'fields.npz'),'no_geometry_loaded':not bool([o for o in sc.objects if o.type=='MESH']),'render_count':0,'resolution':[sc.render.resolution_x,sc.render.resolution_y],'pixel_aspect':[sc.render.pixel_aspect_x,sc.render.pixel_aspect_y],'plan_FOV_m':[.097536,.048768],'plan_pixel_m':step,'original':original,'aligned_counterfactual':aligned,'elapsed_s':time.monotonic()-t}
(P/'camera-diagnostic.json').write_text(json.dumps(result,indent=2,allow_nan=False));print(json.dumps(result,indent=2))
