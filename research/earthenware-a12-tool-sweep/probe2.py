from pathlib import Path
import math,time,hashlib,json,resource
import numpy as np
import bpy
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
ROOT=Path(__file__).resolve().parent; START=time.monotonic(); CPU=time.process_time()
SHA=lambda b:hashlib.sha256(b).hexdigest(); FSH=lambda p:SHA(p.read_bytes()); ASH=lambda a:SHA(np.ascontiguousarray(a).tobytes())
PLAN_SHA='0e28dff3a65a5baa22326500001fc74d1c57612d54788f345e3d2056a612f8bf'
assert FSH(ROOT/'PLAN.md')==PLAN_SHA
PLAN2_SHA='888cad16ef298069592d8431dfca3bdde3285b90cf72ed7c1961ae465c78b030'
assert FSH(ROOT/'PLAN2.md')==PLAN2_SHA and FSH(ROOT/'probe.py')=='870d7feee98c9bfc13cc8bbc0c02736426632755fde622c2d3f89bbc58e4025f'
assert not any((ROOT/k).exists() for k in ('evidence.json','actual-evidence.json','fields.npz','A-48.png','B-48.png','A-384.png','B-384.png'))
SOURCE=ROOT.parent/'propmesh-metric-coupon-private-20261225/A7/fields.npz'; SRC_SHA='931406d554f5568b563f34ac5f8adf4b89b6fd55dd071a62dc47639718ebc5a8'; MATRIX_SHA='02d2b37390138708f0b336eacd1949b8452b58e351892dd5331b0f9d16e7a498'
BEST=ROOT.parent/'propmesh-shoulder-private-20261225/shoulder.glb'; BEST_SHA='1ce63031ec96d459b773bd6fb6964687f61707536069a204ca0fb2f3a3eb32ed'
assert FSH(SOURCE)==SRC_SHA and FSH(BEST)==BEST_SHA and bpy.app.version==(4,3,2)
REPORT={'plan_sha256':PLAN_SHA,'plan2_sha256':PLAN2_SHA,'original_plan_analytic_HOLD':{'sag_m':.002052696803258862,'global_gap_m':.003947303196741138,'original_source_executed':False,'nominal_min_local_gap_m':.0058125},'source_sha256':FSH(Path(__file__)),'source_A7_sha256':SRC_SHA,'best_shoulder_sha256':BEST_SHA,'Blender':bpy.app.version_string,'renders':[],'gates':{}}
def save():
 REPORT['wall_s']=time.monotonic()-START;REPORT['cpu_s']=time.process_time()-CPU;REPORT['rss_KiB']=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss;(ROOT/'actual-evidence.json').write_text(json.dumps(REPORT,indent=2,allow_nan=False))
def need(v,name):
 if not bool(v):raise AssertionError(name)

def topology(nrow,ncol):
 v=np.arange(nrow*ncol,dtype=np.int32).reshape(nrow,ncol);off=nrow*ncol
 a=v[:-1,:-1].ravel();b=v[:-1,1:].ravel();c=v[1:,:-1].ravel();d=v[1:,1:].ravel()
 front=np.stack((np.stack((a,b,d),1),np.stack((a,d,c),1)),1).reshape(-1,3)
 bd=np.r_[v[0,:],v[1:,-1],v[-1,-2::-1],v[-2:0:-1,0]];j=np.roll(bd,-1)
 sides=np.stack((np.stack((j,bd,bd+off),1),np.stack((j,bd+off,j+off),1)),1).reshape(-1,3)
 allf=np.vstack((front,front[:,::-1]+off,sides));return front,bd,allf

def shell(X,Y,Z,back):
 return np.vstack((np.stack((X,Y,Z),-1).reshape(-1,3),np.stack((X,Y,back),-1).reshape(-1,3)))
def area2(P,F):
 tri=P[F,:2].astype(np.float64);a=tri[:,1]-tri[:,0];b=tri[:,2]-tri[:,0];return a[:,0]*b[:,1]-a[:,1]*b[:,0]
def signedvol(P,F):
 a=P[F].astype(np.float64);n=np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0]);return float(np.einsum('ij,ij->i',a[:,0],n).sum()/6.)
def area(P,F):
 a=P[F].astype(np.float64);return .5*np.linalg.norm(np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0]),axis=1)
def links(P,F):
 n=len(P);x=F.astype(np.int64)
 # Unique directed vertex link arcs v,u->v,w; the end arcs must form exactly one cycle per vertex.
 v=np.r_[x[:,0],x[:,1],x[:,2]];a=np.r_[x[:,1],x[:,2],x[:,0]];b=np.r_[x[:,2],x[:,0],x[:,1]]
 k=v*n+a;z=v*n+b;order=np.argsort(k);k=k[order];z=z[order];v=v[order]
 need(np.all(k[1:]>k[:-1]),'link duplicate neighbor')
 idx=np.searchsorted(k,z);need((idx<len(k)).all(),'link target missing');need(np.array_equal(k[idx],z),'link target missing')
 need(len(np.unique(idx))==len(idx),'link not permutation')
 first=np.r_[0,np.flatnonzero(v[1:]!=v[:-1])+1];last=np.r_[first[1:],len(v)];counts=last-first
 need(len(first)==n and counts.min()>=3,'link isolated or degree')
 mn=np.arange(len(k));next_=idx
 for _ in range(int(math.ceil(math.log2(int(counts.max()))))):
  mn=np.minimum(mn,mn[next_]);next_=next_[next_]
 need(np.array_equal(mn,np.repeat(first,counts)),'multiple vertex link cycles')
 return int(counts.max())

def graph(P,F,front,bd,shape,gap_threshold,check_links=True):
 rows,cols=shape;off=rows*cols
 need(P.shape==(2*off,3) and np.isfinite(P).all(),'finite')
 need(np.array_equal(P[:off,:2],P[off:,:2]),'front/back XY')
 x=P[:off,0].reshape(shape);y=P[:off,1].reshape(shape)
 need(np.all(x==x[:1,:]) and np.all(np.diff(x,axis=1)>0) and np.all(np.diff(y,axis=0)>0),'row/column injectivity')
 a=area2(P,front);need(np.min(a)>0,'front projected orientation')
 need(np.array_equal(F[:len(front)],front),'front F identity')
 minlocal=float(np.min(P[:off,2].astype(np.float64)-P[off:,2].astype(np.float64)));need(minlocal>=.0055,'local gap')
 gap=float(np.min(P[:off,2].astype(np.float64))-np.max(P[off:,2].astype(np.float64)));need(gap>gap_threshold,'global gap')
 ar=area(P,F);need(np.min(ar)>0,'face area')
 edge=np.vstack((F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]));key=np.sort(edge,axis=1);_,inv,n=np.unique(key,axis=0,return_inverse=True,return_counts=True)
 ori=np.bincount(inv,weights=np.where(edge[:,0]>edge[:,1],1.,-1.));need(np.all(n==2) and np.all(ori==0),'edge incidence/orientation')
 need(2*off-len(n)+len(F)==2,'Euler2')
 # Graph grid and side closure exact: directed links + one component from expected connectivity.
 ff,bb,expected=topology(rows,cols);need(np.array_equal(front,ff) and np.array_equal(bd,bb) and np.array_equal(F,expected),'fixed closed shell topology')
 deg=links(P,F) if check_links else None
 vol=signedvol(P,F);need(vol>0,'positive volume')
 return {'vertices':len(P),'faces':len(F),'edge_count':len(n),'Euler':2,'max_link_degree':deg,'min_projection_area2':float(a.min()),'min_face_area':float(ar.min()),'global_gap':gap,'min_local_gap':minlocal,'min_x_spacing':float(np.min(np.diff(x,axis=1))),'min_y_spacing':float(np.min(np.diff(y,axis=0))),'shell_volume':vol}

def material_pair(P0,A,B,F,front,bd,shape,peak=None,gap_threshold=0,actual_report=False):
 off=shape[0]*shape[1];stats=[];ss=[];areas=area2(P0,front)*.5
 for p in (A,B):
  need(np.isfinite(p).all(),'finite')
  need(np.array_equal(p[off:],P0[off:]) and np.array_equal(p[bd],P0[bd]),'boundary/back unchanged')
  need(np.array_equal(p[:off,:2],P0[:off,:2]),'material XY unchanged')
  d=P0[:off,2].astype(np.float64)-p[:off,2].astype(np.float64);need(np.min(d)>=0,'nonnegative material loss')
  support=np.any(d[front]>0,axis=1);need(np.any(support),'support empty')
  need(np.array_equal(p[:off][d==0],P0[:off][d==0]),'non-target unchanged')
  st={'support_triangles':int(support.sum()),'projected_support_area':float(areas[support].sum()),'support_face_sha256':ASH(np.flatnonzero(support)),'peak':float(d.max()),'removed_PL_volume':float(np.sum(areas*d[front].mean(axis=1))),'surface_area_on_support':float(area(p,front[support]).sum()),'closed_shell_difference':signedvol(P0,F)-signedvol(p,F)}
  need(abs(st['removed_PL_volume']-st['closed_shell_difference'])<=1e-5*st['removed_PL_volume'],'independent PL/closed volume')
  if peak is not None:need(abs(st['peak']-peak)<=.03*peak,'target peak')
  stats.append(st);ss.append(support)
 need(np.array_equal(ss[0],ss[1]),'same actual finite support faces')
 need(stats[0]['projected_support_area']==stats[1]['projected_support_area'],'projected support exact')
 errs={k:abs(stats[0][k]-stats[1][k])/max(stats[0][k],stats[1][k]) for k in ('peak','removed_PL_volume','surface_area_on_support')}
 if actual_report:
  REPORT['actual_stats_pregraph']=stats;REPORT['actual_errors_pregraph']=errs;save()
 need(max(errs.values())<=.03,'pair peak/volume/surface area match')
 gs=[graph(p,F,front,bd,shape,gap_threshold) for p in (A,B)]
 return stats,errs,gs,ss[0]

def smooth(a):return a*a*(3.-2.*a)
def cross(t,a):
 return smooth(np.where(t<=a,(t+1)/(a+1),(1-t)/(1-a)))
def cal(S,T,projected_XY,front,embed,target,peak):
 areas=area2(projected_XY,front)*.5
 def h(q):
  z=peak*np.sin(math.pi*S)**q*cross(T,0.);z[0,:]=z[-1,:]=0.;z[:,0]=z[:,-1]=0.;return z
 def V(q):return float(np.dot(areas,embed(h(q)).ravel()[front].mean(axis=1)))
 lo=.25;hi=4.;vlo=V(lo);vhi=V(hi);need(vlo>=target>=vhi,'q bracket')
 for _ in range(60):
  q=(lo+hi)/2
  if V(q)>target:lo=q
  else:hi=q
 q=(lo+hi)/2;return h(q),q,V(q),[vlo,vhi]

def synthetic():
 shape=(3,3);v=np.arange(-1,2,dtype=float)*.001;X,Y=np.meshgrid(v,v);z=np.zeros_like(X);d=z.copy();d[1,1]=.00018
 front,bd,F=topology(*shape);P0=shell(X,Y,z,z-.006);P=shell(X,Y,z-d,z-.006)
 st,er,gs,_=material_pair(P0,P,P,F,front,bd,shape,.00018)
 need(abs(st[0]['projected_support_area']-3e-6)<1e-15,'known synthetic support')
 need(st[0]['support_triangles']==6,'known six triangles')
 need(abs(st[0]['removed_PL_volume']-.18e-9)<1e-18 and abs(st[0]['closed_shell_difference']-.18e-9)<1e-18,'known synthetic volume')
 st32,er32,g32,_=material_pair(P0.astype('f4'),P.astype('f4'),P.astype('f4'),F,front,bd,shape,.00018)
 v=np.linspace(-.004,.004,5);w=np.linspace(-.001,.001,5);X,Y=np.meshgrid(v,w);S,T=np.meshgrid(np.linspace(0,1,5),np.linspace(-1,1,5));shape2=(5,5);f2,b2,F2=topology(*shape2);Z=np.zeros_like(X);P2=shell(X,Y,Z,Z-.006)
 targetH=.00018*np.sin(math.pi*S)**2*cross(T,0);targetH[0,:]=targetH[-1,:]=0;targetH[:,0]=targetH[:,-1]=0
 target=float(np.dot(area2(P2,f2)*.5,targetH.ravel()[f2].mean(axis=1)))
 recovered,q,V,br=cal(S.T,T.T,P2,f2,lambda h:h.T,target,.00018)
 need(abs(q-2)<1e-8 and abs(V-target)<1e-8*target,'known q recovery')
 failures={}
 def neg(name,reason,func):
  try:func()
  except AssertionError as e:need(str(e)==reason,f'{name} wrong failure {str(e)}');failures[name]=str(e);return
  raise AssertionError(f'{name} unexpectedly succeeded')
 neg('q_outside_bracket','q bracket',lambda:cal(S.T,T.T,P2,f2,lambda h:h.T,target*100,.00018))
 M=P.copy();M[bd[0],2]-=.0001;neg('boundary_moved','boundary/back unchanged',lambda:material_pair(P0,P,M,F,front,bd,shape))
 M=P.copy();M[4,2]=.0001;neg('height_addition','nonnegative material loss',lambda:material_pair(P0,P,M,F,front,bd,shape))
 # 5x5 has >1 interior vertex; move loss to a genuinely different non-target support.
 D=np.zeros_like(X);D[2,2]=.00018;A=shell(X,Y,Z-D,Z-.006);D[2,2]=0;D[1,1]=.00018;B=shell(X,Y,Z-D,Z-.006)
 neg('finite_support_changed','same actual finite support faces',lambda:material_pair(P2,A,B,F2,f2,b2,shape2))
 f=front.copy();f[0]=f[0,::-1];ff=F.copy();ff[0]=ff[0,::-1];neg('face_reversed','front projected orientation',lambda:graph(P,ff,f,bd,shape,0))
 M=P.copy();M[4,1]=M[1,1];M[13,1]=M[10,1];neg('row_duplicate','row/column injectivity',lambda:graph(M,F,front,bd,shape,0))
 M=P.copy();M[4,2]=M[13,2]-.0001;neg('negative_gap','local gap',lambda:graph(M,F,front,bd,shape,0))
 M=P.copy();M[4,2]=M[13,2]+.005;neg('positive_but_thin_gap','local gap',lambda:graph(M,F,front,bd,shape,0))
 M=P.copy();M[4,2]=np.nan;neg('nonfinite','finite',lambda:graph(M,F,front,bd,shape,0))
 return {'analytic_f64':st,'actual_f32':st32,'q_recovered':q,'q_volume':V,'q_target':target,'negative_pass':failures,'geometry':gs}

R=.09708874322619415; W=.040; TH=.006; PEAK=.00018; NR=185;NC=321;BEGIN=128;END=192;STRIP=slice(80,105)

def actual():
 matrix=np.load(SOURCE)['matrix'];need(matrix.shape==(321,321) and ASH(matrix)==MATRIX_SHA,'matrix identity')
 rng=np.random.Generator(np.random.PCG64(20261225));ph=rng.uniform(0,2*math.pi,4)
 u=np.linspace(-W/2,W/2,NC);s=np.linspace(0,1,END-BEGIN+1);t=np.linspace(-1,1,25);S,T=np.meshgrid(s,t,indexing='ij')
 vc=np.zeros(NC);width=np.full(NC,.00015);v0=.00030*np.sin(2*math.pi*s)+.00012*np.sin(4*math.pi*s+ph[0])*np.sin(math.pi*s)**2;v0[[0,-1]]=0
 wc=.00015+.00125*np.sin(math.pi*s)**2*(.9+.1*np.sin(4*math.pi*s+ph[1]));wc[[0,-1]]=.00015;vc[BEGIN:END+1]=v0;width[BEGIN:END+1]=wc
 need(width.max()<=.0014+1e-15 and np.all(width>0),'width range')
 V=np.stack([np.r_[np.linspace(-W/2,c-w,81),np.linspace(c-w,c+w,25)[1:],np.linspace(c+w,W/2,81)[1:]] for c,w in zip(vc,width)],axis=1);need(V.shape==(NR,NC),'grid shape')
 U=np.broadcast_to(u[None,:],V.shape);X=R*np.sin(U/R);z_curve=R*np.cos(U/R)-R
 # Bilinear in old material coordinates; u axis is exactly the original 321 columns.
 vf=np.clip((V+W/2)/(W/(NC-1)),0,NC-1);ii=np.clip(np.floor(vf).astype(int),0,NC-2);a=vf-ii;bb=np.arange(NC)[None,:]
 carrier=matrix[ii,bb]*(1-a)+matrix[ii+1,bb]*a
 need(np.max(np.abs(carrier))<=np.max(np.abs(matrix))+1e-15,'carrier interpolation bounds')
 z0=z_curve+carrier;back=z_curve-TH
 front,bd,F=topology(NR,NC);P0=shell(X,V,z0,back).astype('f4')
 def embed(h):
  z=np.zeros_like(V);z[STRIP,BEGIN:END+1]=h.T;return z
 p=np.sin(math.pi*S)**2*(.65+.20*np.cos(6*math.pi*S+ph[2])+.15*np.cos(10*math.pi*S+ph[3]));asym=.25*np.sin(math.pi*S)*np.sin(4*math.pi*S+ph[0]);hB=p*cross(T,asym);hB[0,:]=hB[-1,:]=0.;hB[:,0]=hB[:,-1]=0;hB*=PEAK/hB.max()
 B=embed(hB);target=float(np.dot(area2(P0,front)*.5,B.ravel()[front].mean(axis=1)))
 hA,q,VA,br=cal(S,T,P0,front,embed,target,PEAK);A=embed(hA)
 need(np.max(A)==PEAK and np.max(B)<=PEAK*(1+1e-12),'nominal peak')
 need(np.array_equal(A>0,B>0),'nominal same support vertices')
 pa=shell(X,V,z0-A,back).astype('f4');pb=shell(X,V,z0-B,back).astype('f4')
 REPORT['actual_spec']={'phases':ph.tolist(),'q_A':q,'volume_A_f64':VA,'volume_B_f64':target,'bracket_volume':br,'grid':[NR,NC],'max_width':float(width.max()*2),'peak_nominal':PEAK,'R':R,'TH':TH,'source_matrix_sha256':ASH(matrix),'base_sha256':ASH(P0),'A_sha256':ASH(pa),'B_sha256':ASH(pb),'preflight_global_gap':{k:float(v[:NR*NC,2].astype(float).min()-v[NR*NC:,2].astype(float).max()) for k,v in [('A',pa),('B',pb)]},'preflight_sameXY_min_gap':{k:float(np.min(v[:NR*NC,2].astype(float)-v[NR*NC:,2].astype(float))) for k,v in [('A',pa),('B',pb)]}}
 np.savez_compressed(ROOT/'fields.npz',u=U,v=V,base=P0,A=pa,B=pb,front_faces=front,faces=F,boundary=bd,depth_A=A,depth_B=B,base_height=carrier);REPORT['fields_sha256']=FSH(ROOT/'fields.npz');save()
 st,err,geom,support=material_pair(P0,pa,pb,F,front,bd,(NR,NC),PEAK,0,actual_report=True)
 REPORT['actual_stats']=st;REPORT['actual_errors']=err;REPORT['actual_geometry']=geom;REPORT['actual_support_face_sha256']=ASH(np.flatnonzero(support));REPORT['gates']['actual_geometry']=True;save()
 return pa,pb,F,front,support,vc,width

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
 sc.render.resolution_x=96;sc.render.resolution_y=48;bpy.context.view_layer.update();p=world_to_camera_view(sc,cam,Vector((0,0,0)));qx=world_to_camera_view(sc,cam,Vector((.001016,0,0)));qy=world_to_camera_view(sc,cam,Vector((0,.001016,0)));need(abs((qx.x-p.x)*96-1)<1e-4 and abs((qy.y-p.y)*48-1)<1e-4,'projection scale')
 # Conservative direct cross-coupon shadow exclusion for full 12 degree sun cone.
 delta_z=max(float(np.max(q[:,2])) for q in (A,B))-min(float(np.min(q[:,2])) for q in (A,B));max_lateral=delta_z*math.sin(math.radians(6))/math.sin(math.radians(34));need(max_lateral<.008768,'cross-coupon direct shadow bound')
 REPORT['direct_shadow_bound']={'vertical_span':delta_z,'max_horizontal_x_ray_shift':max_lateral,'tile_gap':.008768};REPORT['gates']['direct_cross_shadow_bound']=True
 REPORT['projection']={'native_W':96,'native_H':48,'per_tile_world_width':.048768,'pixel_world':.001016,'actual_1mm_like_pixel':[float((qx.x-p.x)*96),float((qy.y-p.y)*48)],'tile_centers':[-.024384,.024384],'gap_m':.008768}
 REPORT['gates']['actual_projection']=True;save()
 # Export only privately generated finite support positions/triangles for read-only pixel ROI audit.
 for native in (48,384):
  sc.render.resolution_x=2*native;sc.render.resolution_y=native
  for name in ('A','B'):
   need(time.monotonic()-START<120,'time cap before render')
   for k in ('A','B'):
    for ob in objs[k]:ob.hide_render=(k!=name)
   path=ROOT/f'{name}-{native}.png';need(not path.exists(),'no retry');sc.render.filepath=str(path);t=time.monotonic();bpy.ops.render.render(write_still=True);REPORT['renders'].append({'file':path.name,'sha256':FSH(path),'seconds':time.monotonic()-t});save()
 REPORT['gates']['four_renders_only']=len(REPORT['renders'])==4;save()

try:
 REPORT['synthetic']=synthetic();REPORT['gates']['synthetic']=True;save()
 A,B,F,front,support,vc,width=actual()
 render(A,B,F,front,support,vc,width)
 need(FSH(BEST)==BEST_SHA,'best shoulder unchanged');REPORT['technical_all_pass']=all(REPORT['gates'].values());save()
except Exception as e:
 REPORT['fatal']=repr(e);REPORT['technical_all_pass']=False;save();raise
