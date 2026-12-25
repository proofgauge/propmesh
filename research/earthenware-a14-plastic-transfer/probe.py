from pathlib import Path
import math,time,hashlib,json,resource,sys
import numpy as np
import bpy
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
ROOT=Path(__file__).resolve().parent;START=time.monotonic();CPU=time.process_time()
SHA=lambda b:hashlib.sha256(b).hexdigest();FSH=lambda p:SHA(p.read_bytes());ASH=lambda a:SHA(np.ascontiguousarray(a).tobytes())
PLAN_SHA='413268d9537422dfdeb9067b2a2740fb915cd2e3c8a6a5b7f2d166b7ea74ac46'
SOURCE=ROOT.parent/'propmesh-metric-coupon-private-20261225/A7/fields.npz';SRC_SHA='931406d554f5568b563f34ac5f8adf4b89b6fd55dd071a62dc47639718ebc5a8';MATRIX_SHA='02d2b37390138708f0b336eacd1949b8452b58e351892dd5331b0f9d16e7a498'
BEST=ROOT.parent/'propmesh-shoulder-private-20261225/shoulder.glb';BEST_SHA='1ce63031ec96d459b773bd6fb6964687f61707536069a204ca0fb2f3a3eb32ed'
OLD=ROOT.parent/'propmesh-odd-bank-private-20261225/fields.npz';OLD_SHA='6904af67c46357533c1d9ae6cdd63eb6bec375381cca15be3893576efaed04c0'
assert FSH(ROOT/'PLAN.md')==PLAN_SHA and FSH(SOURCE)==SRC_SHA and FSH(BEST)==BEST_SHA and FSH(OLD)==OLD_SHA and bpy.app.version==(4,3,2)
assert not any((ROOT/k).exists() for k in ('actual-evidence.json','fields.npz','A-plus.png','A-minus.png','B-plus.png','B-minus.png','synthetic-evidence.json'))
REPORT={'plan_sha256':PLAN_SHA,'source_sha256':FSH(Path(__file__)),'source_A7_sha256':SRC_SHA,'best_shoulder_sha256':BEST_SHA,'A13_fields_sha256':OLD_SHA,'Blender':bpy.app.version_string,'renders':[],'gates':{}}
def save():
 REPORT['wall_s']=time.monotonic()-START;REPORT['cpu_s']=time.process_time()-CPU;REPORT['rss_KiB']=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
 (ROOT/'actual-evidence.json').write_text(json.dumps(REPORT,indent=2,allow_nan=False))
def need(v,name):
 if not bool(v):raise AssertionError(name)
def bit(a,b):
 return a.dtype==b.dtype and a.shape==b.shape and np.array_equal(np.ascontiguousarray(a).view(np.uint8),np.ascontiguousarray(b).view(np.uint8))
def topology(nrow,ncol,mirror=None):
 v=np.arange(nrow*ncol,dtype=np.int32).reshape(nrow,ncol);off=nrow*ncol
 a=v[:-1,:-1].ravel();b=v[:-1,1:].ravel();c=v[1:,:-1].ravel();d=v[1:,1:].ravel()
 f=np.stack((np.stack((a,b,d),1),np.stack((a,d,c),1)),1)
 if mirror is not None:
  lo,center,hi=mirror;need(center-lo==hi-center,'mirror row count')
  alt=np.stack((np.stack((a,b,c),1),np.stack((b,d,c),1)),1)
  rows=np.repeat(np.arange(nrow-1),ncol-1);change=(rows>=center)&(rows<hi);f[change]=alt[change]
 front=f.reshape(-1,3)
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

def graph(P,F,front,bd,shape,gap_threshold,check_links=True,mirror=None):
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
 ff,bb,expected=topology(rows,cols,mirror);need(np.array_equal(front,ff) and np.array_equal(bd,bb) and np.array_equal(F,expected),'fixed closed shell topology')
 deg=links(P,F) if check_links else None
 vol=signedvol(P,F);need(vol>0,'positive volume')
 return {'vertices':len(P),'faces':len(F),'edge_count':len(n),'Euler':2,'max_link_degree':deg,'min_projection_area2':float(a.min()),'min_face_area':float(ar.min()),'global_gap':gap,'min_local_gap':minlocal,'min_x_spacing':float(np.min(np.diff(x,axis=1))),'min_y_spacing':float(np.min(np.diff(y,axis=0))),'shell_volume':vol}

R=.09708874322619415;TH=.006;D=.00008;L=.004
QX=2.**-40;QY=QZ=2.**-32;K=round(.0000625/QY);W=8*K*QY
N=320;PIX=.0000635;FOV=N*PIX
def ticks(a,q,why):
 a=np.asarray(a,dtype=np.float64);need(np.isfinite(a).all(),why+' finite');z=np.rint(a/q).astype(np.int64);need(np.array_equal(z*q,a),why);return z

def make(u,v,Z,back):
 nr,nc=Z.shape;X=np.broadcast_to((R*np.sin(u/R))[None,:],Z.shape);Y=np.broadcast_to(v[:,None],Z.shape)
 O=shell(X,Y,Z,back).astype('f4');front,bd,F=topology(nr,nc);mid=nr//2
 need(np.array_equal(ticks(v[mid-25:mid+26].astype('f4'),QY,'exact local row ticks'),np.arange(-25,26)*K),'exact uniform v')
 neg=np.zeros((nr,nc),np.int64);pos=np.zeros_like(neg)
 s=(u+L/2)/L;p=np.zeros_like(s);inside=(s>0)&(s<1);p[inside]=np.sin(np.pi*s[inside])**4
 j=np.arange(-7,8);f=(1.-(j/8.)**2)**3;n=np.floor(D*f[:,None]*p[None,:]/(2*QZ)).astype(np.int64)
 neg[mid+j,:]=2*n;pos[mid+j-16,:]=n;pos[mid+j+16,:]=n
 active=(neg+pos)>0;C=O.copy();zz=C[:nr*nc,2].reshape(nr,nc);zz[active]=(np.rint(zz[active].astype(float)/QZ).astype(np.int64)*QZ).astype('f4')
 A=C.copy();B=C.copy();zA=A[:nr*nc,2].reshape(nr,nc);zB=B[:nr*nc,2].reshape(nr,nc);zc=C[:nr*nc,2].reshape(nr,nc)
 loss=neg>0;gain=pos>0
 zA[loss]=((ticks(zc[loss],QZ,'carrier central z tick')-neg[loss])*QZ).astype('f4')
 zB[loss]=zA[loss];zB[gain]=((ticks(zc[gain],QZ,'carrier bank z tick')+pos[gain])*QZ).astype('f4')
 return O,C,A,B,front,bd,F,neg,pos

def carrier_gate(O,C,active):
 m=active.ravel();off=len(m);need(bit(O[off:],C[off:]) and bit(O[:off,:2],C[:off,:2]),'carrier back and chart exact')
 need(bit(O[:off][~m],C[:off][~m]),'carrier non-target unchanged')
 dz=C[:off,2].astype(float)-O[:off,2].astype(float);need(np.max(np.abs(dz[m]))<=QZ/2,'carrier quantization bound')
 ticks(C[:off,2][m],QZ,'carrier active z tick')
 return float(np.max(np.abs(dz)))

def weights(C,front,neg,pos):
 shape=neg.shape;off=neg.size;active=(neg+pos).ravel()>0;support=np.any(active[front],axis=1);Fs=front[support];need(len(Fs)>0,'support nonempty')
 ii=np.unique(Fs);ix=np.zeros(off,np.int64);iy=np.zeros_like(ix);ix[ii]=ticks(C[ii,0],QX,'actual x dyadic');iy[ii]=ticks(C[ii,1],QY,'actual y dyadic')
 X=ix[Fs];Y=iy[Fs];det=(X[:,1]-X[:,0])*(Y[:,2]-Y[:,0])-(Y[:,1]-Y[:,0])*(X[:,2]-X[:,0])
 need(np.all(det>0),'integer projected orientation');w=np.zeros(off,np.int64);np.add.at(w,Fs.ravel(),np.repeat(det,3));wg=w.reshape(shape)
 r,c=np.nonzero(neg);need(np.all(wg[r,c]>0) and np.array_equal(wg[r,c],wg[r-16,c]) and np.array_equal(wg[r,c],wg[r+16,c]),'integer triplet PL weights')
 return w,support,det

def derivative_gate(delta,X,Y,front,shape):
 d=delta.reshape(shape);x=X.reshape(shape)[0];y=Y.reshape(shape)[:,0];nr,nc=shape;mid=nr//2
 need(np.all(np.diff(x)>0) and np.all(np.diff(y)>0),'derivative ordered chart')
 # Actual perturbation only, not prior grain. Longitudinal event endpoints at +/-2mm arc, nearest columns to projected x.
 tips=np.flatnonzero(np.max(np.abs(d),axis=0)>0);need(len(tips)>0,'derivative nonempty')
 il,ir=tips[0],tips[-1];need(il>0 and ir<nc-1,'event tips interior')
 transverse=[mid-24,mid-8,mid+8,mid+24];sy=[]
 for j in transverse:
  sy.extend([float(np.max(np.abs(d[j]-d[j-1])/(y[j]-y[j-1]))),float(np.max(np.abs(d[j+1]-d[j])/(y[j+1]-y[j])))])
 sx=max(float(np.max(np.abs(d[:,il]-d[:,il-1])/(x[il]-x[il-1]))),float(np.max(np.abs(d[:,ir+1]-d[:,ir])/(x[ir+1]-x[ir]))))
 need(max(sy)<=.018 and sx<=.001,'seam slope')
 pp=np.stack((X,Y,delta),axis=1)[front].astype(float);a=pp[:,1]-pp[:,0];b=pp[:,2]-pp[:,0];norm=np.cross(a,b)
 need(np.all(norm[:,2]>0),'derivative face orientation')
 grad=np.linalg.norm(norm[:,:2],axis=1)/norm[:,2];need(float(grad.max())<=.30,'triangle gradient cap')
 dx=np.diff(x);dy=np.diff(y)
 Hxx=2*(np.diff(d,axis=1)[:,1:]/dx[None,1:]-np.diff(d,axis=1)[:,:-1]/dx[None,:-1])/(dx[:-1]+dx[1:])[None,:]
 Hyy=2*(np.diff(d,axis=0)[1:,:]/dy[1:,None]-np.diff(d,axis=0)[:-1,:]/dy[:-1,None])/(dy[:-1]+dy[1:])[:,None]
 Hxy=(d[2:,2:]-d[:-2,2:]-d[2:,:-2]+d[:-2,:-2])/((y[2:]-y[:-2])[:,None]*(x[2:]-x[:-2])[None,:])
 hh=np.sqrt(Hxx[1:-1,:]**2+Hyy[:,1:-1]**2+2*Hxy**2)/1000
 need(float(hh.max())<=2.1,'Hessian cap')
 return {'triangle_gradient':float(grad.max()),'Hessian_Frobenius_per_mm':float(hh.max()),'Hxx_Hyy_Hxy_abs_max_per_mm':[float(np.max(np.abs(z))/1000) for z in (Hxx,Hyy,Hxy)],'transverse_seam_slope':max(sy),'longitudinal_tip_slope':sx}

def proof(O,C,A,B,front,bd,F,neg,pos,with_graph=True):
 off=neg.size;shape=neg.shape;act=(neg+pos).ravel()>0;loss=neg.ravel()>0;gain=pos.ravel()>0
 cq=carrier_gate(O,C,act)
 for p in (A,B):
  need(np.isfinite(p).all(),'finite')
  need(bit(p[off:],C[off:]) and bit(p[bd],C[bd]) and bit(p[:off,:2],C[:off,:2]),'candidate fixed chart/back/boundary')
  need(bit(p[:off][~act],C[:off][~act]),'candidate non-target changed')
 dzA=A[:off,2].astype(float)-C[:off,2].astype(float);dzB=B[:off,2].astype(float)-C[:off,2].astype(float)
 need(np.min(dzA)<=0 and np.max(dzA)<=0,'A negative only')
 need(bit(A[:off][loss],B[:off][loss]),'central groove changed')
 need(np.array_equal(dzA<0,loss) and np.array_equal(dzB<0,loss) and np.array_equal(dzB>0,gain),'support/sign IDs')
 peak=float(-dzA.min());rise=float(dzB.max())
 need(0<=D-peak<2*QZ and rise*2==peak and max(peak,rise)<=.000081,'matched physical peak')
 need(np.array_equal(np.flatnonzero(dzA==-peak),np.flatnonzero(neg.ravel()==neg.max())),'peak location expected')
 ta=ticks(dzA,QZ,'A change actual ticks');tb=ticks(dzB,QZ,'B change actual ticks')
 need(np.array_equal(ta,-neg.ravel()),'central expected ticks')
 need(np.array_equal(tb,-neg.ravel()+pos.ravel()),'actual positive bank ticks')
 w,support,det=weights(C,front,neg,pos)
 nt=sum(int(a)*int(b) for a,b in zip(w,neg.ravel()) if b);pt=sum(int(a)*int(b) for a,b in zip(w,pos.ravel()) if b)
 r,c=np.nonzero(neg);wg=w.reshape(shape);left=sum(int(wg[i-16,j])*int(pos[i-16,j]) for i,j in zip(r,c));right=sum(int(wg[i+16,j])*int(pos[i+16,j]) for i,j in zip(r,c))
 need(nt>0 and nt==pt and left==right and 2*left==nt,'signed integer volume exact')
 volunit=QX*QY*QZ/6.;ex=nt*volunit;exleft=left*volunit
 ar=area2(C,front)*.5
 integ=lambda d:float(np.sum(ar*d[front].mean(axis=1)))
 nother=np.maximum(-dzB,0);pother=np.maximum(dzB,0)
 leftm=np.zeros(shape,bool);rightm=np.zeros(shape,bool);leftm[r-16,c]=True;rightm[r+16,c]=True
 obs={'A_negative':integ(-dzA),'B_negative':integ(nother),'B_positive':integ(pother),'B_left':integ(np.where(leftm.ravel(),pother,0)),'B_right':integ(np.where(rightm.ravel(),pother,0))}
 need(max(abs(obs[k]-(exleft if k in ('B_left','B_right') else ex))/(exleft if k in ('B_left','B_right') else ex) for k in obs)<=1e-8,'f64 direct vs integer volume')
 vols={n:signedvol(p,F) for n,p in (('O',O),('C',C),('A',A),('B',B))}
 need(abs(vols['B']-vols['C'])*1e9<=1e-7,'shell conservation absolute')
 need(abs((vols['C']-vols['A'])-obs['A_negative'])/obs['A_negative']<=1e-5,'shell loss vs PL volume')
 ars=[float(area(p,front[support]).sum()) for p in (A,B)]
 areadiff=abs(ars[1]-ars[0])/max(ars);need(areadiff<=.03,'matched union support area')
 onlycentral=np.all(loss[front],axis=1);need(bit(A[front[onlycentral]],B[front[onlycentral]]),'central face coordinates exact')
 derivatives={k:derivative_gate(d,C[:off,0].astype(float),C[:off,1].astype(float),front,shape) for k,d in (('A',dzA),('B',dzB))}
 geom={k:graph(p,F,front,bd,shape,0,check_links=(k=='C')) for k,p in (('C',C),('A',A),('B',B))} if with_graph else None
 return {'carrier_max_quantization_m':cq,'negative_peak_m':peak,'ridge_peak_m':rise,'integer_negative':str(nt),'integer_positive':str(pt),'integer_left':str(left),'integer_right':str(right),'integer_net_B':str(pt-nt),'integer_PL_weights_sha256':ASH(w),'unit_m3':volunit,'direct_volume_mm3':{k:v*1e9 for k,v in obs.items()},'exact_negative_mm3':ex*1e9,'closed_shell_m3':vols,'net_B_shell_difference_mm3':(vols['B']-vols['C'])*1e9,'common_union_actual_surface_area_m2':ars,'surface_area_relative_difference':areadiff,'support_vertex_count':int(act.sum()),'support_faces':int(support.sum()),'central_face_count':int(onlycentral.sum()),'support_face_SHA256':ASH(np.flatnonzero(support)),'derivatives':derivatives,'geometry':geom}

# Camera setup matching the old material/AgX and actual signed projection convention.
def scene_setup():
 bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene
 mat=bpy.data.materials.new('same own A7 clay');mat.use_nodes=True;bs=mat.node_tree.nodes.get('Principled BSDF');bs.inputs['Base Color'].default_value=(.39852428,.15755957,.06974396,1);bs.inputs['Roughness'].default_value=.92;bs.inputs['Metallic'].default_value=0;bs.inputs['Diffuse Roughness'].default_value=0
 need(bs.inputs['IOR'].default_value==1.5 and not any(bs.inputs[k].is_linked for k in ('Base Color','Roughness','Normal','Metallic','Diffuse Roughness','IOR')),'material unchanged')
 cd=bpy.data.cameras.new('fixed');cam=bpy.data.objects.new('fixed',cd);sc.collection.objects.link(cam);cam.location=(0,0,.15);cam.rotation_euler=(-cam.location).to_track_quat('-Z','Y').to_euler();cd.type='ORTHO';cd.ortho_scale=FOV;cd.clip_start=.001;cd.clip_end=1;sc.camera=cam
 world=bpy.data.worlds.new('dim');world.use_nodes=True;world.node_tree.nodes['Background'].inputs[0].default_value=(.22,.22,.22,1);world.node_tree.nodes['Background'].inputs[1].default_value=.22;sc.world=world
 ld=bpy.data.lights.new('fixed key','SUN');ld.energy=2;ld.angle=math.radians(12);lo=bpy.data.objects.new('fixed key',ld);sc.collection.objects.link(lo)
 sc.render.engine='CYCLES';sc.cycles.device='CPU';sc.cycles.samples=64;sc.cycles.use_adaptive_sampling=False;sc.cycles.use_denoising=False;sc.cycles.seed=17;sc.cycles.max_bounces=4;sc.render.threads_mode='FIXED';sc.render.threads=2;sc.render.resolution_percentage=100;sc.render.resolution_x=N;sc.render.resolution_y=N
 sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGBA';sc.render.image_settings.color_depth='8';sc.render.film_transparent=True;sc.view_settings.view_transform='AgX';sc.view_settings.look='None';sc.view_settings.exposure=0;sc.view_settings.gamma=1
 sc.use_nodes=True;nt=sc.node_tree;nt.nodes.clear();rl=nt.nodes.new('CompositorNodeRLayers');comp=nt.nodes.new('CompositorNodeComposite');nt.links.new(rl.outputs['Image'],comp.inputs['Image']);out=nt.nodes.new('CompositorNodeOutputFile');out.base_path=str(ROOT);out.format.file_format='OPEN_EXR';out.format.color_mode='RGBA';out.format.color_depth='32';out.format.exr_codec='ZIP';out.file_slots.clear();inp=out.file_slots.new('linear-');nt.links.new(rl.outputs['Image'],inp);sc.frame_set(1)
 bpy.context.view_layer.update()
 return sc,cam,mat,lo,out

def projection(sc,cam):
 need(sc.render.pixel_aspect_x==sc.render.pixel_aspect_y==1,'square pixels')
 frame=cam.data.view_frame(scene=sc);xs=[p.x for p in frame];ys=[p.y for p in frame];b=[min(xs),max(xs),min(ys),max(ys)];inv=cam.matrix_world.inverted()
 def pix(v):
  p=world_to_camera_view(sc,cam,Vector(v));q=inv@Vector(v);a=np.array([p.x*N,p.y*N]);z=np.array([(q.x-b[0])/(b[1]-b[0])*N,(q.y-b[2])/(b[3]-b[2])*N]);need(np.max(np.abs(a-z))<1e-4,'independent camera projection');return a
 o=pix((0,0,0));px=pix((PIX,0,0));py=pix((0,PIX,0));need(np.max(np.abs(o-N/2))<1e-4 and np.max(np.abs(px-o-[-1,0]))<1e-4 and np.max(np.abs(py-o-[0,-1]))<1e-4,'signed actual camera projection')
 for v in ((0,0,-.006),(FOV/2,FOV/2,0),(-FOV/2,-FOV/2,0)):
  need(np.max(np.abs(pix(v)-(N/2-np.array(v[:2])/PIX)))<1e-4,'camera boundary')
 return {'center':o.tolist(),'delta_x':(px-o).tolist(),'delta_y':(py-o).tolist(),'bounds':b,'matrix_world':[list(row) for row in cam.matrix_world],'pixel_m':PIX}

def average16(a):
 need(a.shape==(320,320,4) and np.isfinite(a).all(),'native linear input shape finite')
 return a.astype(np.float64).reshape(20,16,20,16,4).mean(axis=(1,3)).astype('f4')
def display(a,sc,path):
 h,w=a.shape[:2];im=bpy.data.images.new('linear area proxy',width=w,height=h,alpha=True,float_buffer=True);im.colorspace_settings.name='Linear Rec.709';im.pixels.foreach_set(np.ascontiguousarray(a,dtype=np.float32).ravel());im.update();im.save_render(str(path),scene=sc);bpy.data.images.remove(im)
def readimg(path,w,h,raw=False):
 im=bpy.data.images.load(str(path),check_existing=False);need(tuple(im.size)==(w,h),'image size')
 if raw:im.colorspace_settings.name='Non-Color'
 a=np.empty(w*h*4,np.float32);im.pixels.foreach_get(a);bpy.data.images.remove(im);return a.reshape(h,w,4)
def color_preflight(sc):
 c=np.empty((320,320,4),np.float32);c[:]=(.25,.5,.75,1);a=average16(c);need(np.all(a==np.array([.25,.5,.75,1],np.float32)),'constant linear integration')
 c[16,31,0]+=.5;b=average16(c);err=b-a;need(np.count_nonzero(err)==1 and err[1,1,0]==.5/256,'one pixel native area and mapping')
 # Two generated constant images, no Cycles rendering, same AgX display conversion independent size.
 pp=ROOT/'synthetic-constant320.png';qq=ROOT/'synthetic-constant20.png'
 c[:]=(.25,.5,.75,1);display(c,sc,pp);display(a,sc,qq)
 p=readimg(pp,320,320,True);q=readimg(qq,20,20,True)
 need(float(np.max(np.abs(p-p[:1,:1])))<=1/255+1e-7 and float(np.max(np.abs(q-p[:1,:1])))<=1/255+1e-7,'display conversion constant native/hero')
 return {'constant_macro_rgba':p[0,0].tolist(),'constant_native_rgba':q[0,0].tolist(),'one_pixel_change':float(err[1,1,0]),'display_input_constant_linear':[.25,.5,.75,1],'no_synthetic_render':True,'png_SHA256':[FSH(pp),FSH(qq)]}

def synthetic():
 u=np.linspace(-.002125,.002125,35);v=np.arange(-25,26)*K*QY;Z=np.zeros((len(v),len(u)),np.float32);back=Z-.006
 O,C,A,B,front,bd,F,neg,pos=make(u,v,Z,back);shape=neg.shape;off=neg.size
 valid=proof(O,C,A,B,front,bd,F,neg,pos);fails={}
 def no(name,why,func):
  try:func()
  except AssertionError as e:
   need(str(e)==why,name+' wrong rejection '+str(e));fails[name]=str(e);return
  raise AssertionError(name+' accepted unexpectedly')
 # Geometry and conservation negatives, not mutable gates. Use dedicated gate for each.
 mid=shape[0]//2;cc=shape[1]//2;i=mid*shape[1]+cc;li=i-16*shape[1];ri=i+16*shape[1]
 Cbad=C.copy();Cbad[li,1]+=QY*4096;no('row_spacing_weight','integer triplet PL weights',lambda:weights(Cbad,front,neg,pos))
 ff=front.copy();row=mid;col=cc;idx=2*(row*(shape[1]-1)+col);a=row*shape[1]+col;b=a+1;c=a+shape[1];d=c+1;ff[idx:idx+2]=[[a,b,c],[b,d,c]];no('diagonal_weight','integer triplet PL weights',lambda:weights(C,ff,neg,pos))
 b=B.copy();b[li,2]-=QZ;no('one_tick_bank','actual positive bank ticks',lambda:proof(O,C,A,b,front,bd,F,neg,pos,False))
 b=B.copy();b[i,2]-=QZ;no('central_changed','central groove changed',lambda:proof(O,C,A,b,front,bd,F,neg,pos,False))
 a=A.copy();a[li,2]+=QZ;no('positive_A','A negative only',lambda:proof(O,C,a,B,front,bd,F,neg,pos,False))
 a=A.copy();b=B.copy();a[i,2]-=2*QZ;b[i,2]=a[i,2];b[li,2]+=QZ;b[ri,2]+=QZ;no('peak_changed','matched physical peak',lambda:proof(O,C,a,b,front,bd,F,neg,pos,False))
 b=B.copy();b[1*shape[1]+1,2]+=QZ;no('nontarget_changed','candidate non-target changed',lambda:proof(O,C,A,b,front,bd,F,neg,pos,False))
 c=C.copy();c[i,2]+=QZ;no('carrier_excess_quantization','carrier quantization bound',lambda:carrier_gate(O,c,(neg+pos)>0))
 ff=front.copy();ff[0]=ff[0,::-1];f=F.copy();f[0]=ff[0];no('reversed_face','front projected orientation',lambda:graph(A,f,ff,bd,shape,0))
 m=A.copy();m[i,1]=m[i-shape[1],1];m[off+i,1]=m[off+i-shape[1],1];no('duplicate_row','row/column injectivity',lambda:graph(m,F,front,bd,shape,0))
 m=A.copy();m[i,2]=m[off+i,2]-.0001;no('crossing_back','local gap',lambda:graph(m,F,front,bd,shape,0))
 m=A.copy();m[i,2]=m[off+i,2]+.005;no('positive_thin_wall','local gap',lambda:graph(m,F,front,bd,shape,0))
 delta=A[:off,2].astype(float)-C[:off,2].astype(float);X=C[:off,0].astype(float);Y=C[:off,1].astype(float)
 z=delta.copy();z[i]-=.0005;no('excess_slope','triangle gradient cap',lambda:derivative_gate(z,X,Y,front,shape))
 z=delta.copy();z[(mid+7)*shape[1]+cc]-=.000005;no('excess_seam','seam slope',lambda:derivative_gate(z,X,Y,front,shape))
 m=A.copy();m[i,2]=np.nan;no('nonfinite','finite',lambda:graph(m,F,front,bd,shape,0))
 need(len(fails)==15,'all negative controls')
 sc,cam,*_=scene_setup();pr=projection(sc,cam);cp=color_preflight(sc)
 return {'geometry_positive':valid,'negative_rejections':fails,'camera':pr,'color_integration':cp}

def actual():
 matrix=np.load(SOURCE)['matrix'];need(matrix.shape==(321,321) and ASH(matrix)==MATRIX_SHA,'source matrix exact')
 u=np.linspace(-.02,.02,321);local=np.arange(-25,26)*K*QY;v=np.r_[np.linspace(-.02,local[0],136),local[1:],np.linspace(local[-1],.02,136)[1:]]
 need(len(v)==321,'actual 321 rows')
 U,V=np.meshgrid(u,v);z_curve=R*np.cos(U/R)-R;vf=np.clip((V+.02)/(.04/320),0,320);ii=np.clip(np.floor(vf).astype(int),0,319);alpha=vf-ii;bb=np.arange(321)[None,:];carrier=matrix[ii,bb]*(1-alpha)+matrix[ii+1,bb]*alpha
 need(np.max(np.abs(carrier))<=np.max(np.abs(matrix))+1e-15,'matrix interpolation range');Z=(z_curve+carrier).astype('f4');back=(z_curve-TH).astype('f4')
 O,C,A,B,front,bd,F,neg,pos=make(u,v,Z,back)
 # Preserve the first actual candidate before any gate decision; no retries.
 np.savez_compressed(ROOT/'fields.npz',u=u,v=v,original=O,carrier=C,A=A,B=B,front_faces=front,boundary=bd,faces=F,negative_ticks=neg,positive_ticks=pos,base_height=carrier)
 REPORT['fields_sha256']=FSH(ROOT/'fields.npz');REPORT['spec']={'matrix_sha256':ASH(matrix),'own_depth_m':D,'own_length_m':L,'nominal_halfwidth_m':.0005,'actual_halfwidth_m':W,'grain_range_m':[float(matrix.min()),float(matrix.max())],'original_SHA256':ASH(O),'carrier_SHA256':ASH(C),'A_SHA256':ASH(A),'B_SHA256':ASH(B),'vertices':len(A),'faces':len(F),'old_A13_rerun':False,'seed_provenance_no_random_draw':20261225};save()
 REPORT['actual_geometry']=proof(O,C,A,B,front,bd,F,neg,pos);REPORT['gates']['actual_geometry']=True;save()
 return C,A,B,front,F,neg,pos

def pngraw(path):
 import struct,zlib
 b=path.read_bytes();need(b[:8]==b'\x89PNG\r\n\x1a\n','PNG signature');off=8;data=[];wh=None
 while off<len(b):
  n=struct.unpack('>I',b[off:off+4])[0];tag=b[off+4:off+8];body=b[off+8:off+8+n];crc=struct.unpack('>I',b[off+8+n:off+12+n])[0];need(zlib.crc32(tag+body)==crc,'PNG CRC');off+=12+n
  if tag==b'IHDR':
   w,h,depth,typ,cm,fm,interlace=struct.unpack('>IIBBBBB',body);need((depth,typ,cm,fm,interlace)==(8,6,0,0,0),'PNG native RGBA8');wh=(w,h)
  elif tag==b'IDAT':data.append(body)
  elif tag==b'IEND':break
 w,h=wh;buf=zlib.decompress(b''.join(data));stride=w*4;need(len(buf)==h*(stride+1),'PNG expected size');arr=np.empty((h,stride),np.uint8);prev=bytearray(stride)
 def paeth(a,b,c):
  p=a+b-c;pa=abs(p-a);pb=abs(p-b);pc=abs(p-c);return a if pa<=pb and pa<=pc else (b if pb<=pc else c)
 for i in range(h):
  filt=buf[i*(stride+1)];row=bytearray(buf[i*(stride+1)+1:(i+1)*(stride+1)])
  if filt==1:
   for j in range(4,stride):row[j]=(row[j]+row[j-4])&255
  elif filt==2:
   for j in range(stride):row[j]=(row[j]+prev[j])&255
  elif filt==3:
   for j in range(stride):row[j]=(row[j]+(((row[j-4] if j>=4 else 0)+prev[j])//2))&255
  elif filt==4:
   for j in range(stride):row[j]=(row[j]+paeth(row[j-4] if j>=4 else 0,prev[j],prev[j-4] if j>=4 else 0))&255
  else:need(filt==0,'PNG valid filter')
  arr[i]=np.frombuffer(row,np.uint8);prev=row
 return arr.reshape(h,w,4)[::-1].copy()

def setup_mesh(sc,name,P,F,nfront,mat):
 me=bpy.data.meshes.new(name);me.from_pydata(P.tolist(),[],F.tolist());me.update();flags=np.zeros(len(F),bool);flags[:2*nfront]=True;me.polygons.foreach_set('use_smooth',flags);me.materials.append(mat)
 co=np.empty_like(P);me.vertices.foreach_get('co',co.ravel());need(bit(P,co),'actual Blender f32 XYZ exact')
 me.calc_loop_triangles();fi=np.empty(len(me.loop_triangles)*3,np.int32);me.loop_triangles.foreach_get('vertices',fi);need(np.array_equal(fi.reshape(-1,3),F),'actual Blender F exact')
 ob=bpy.data.objects.new(name,me);sc.collection.objects.link(ob);no=np.empty_like(P);me.vertices.foreach_get('normal',no.ravel());need(np.isfinite(no).all(),'Blender normals finite')
 return ob,no

def clip(poly,axis,bound,keepmore):
 ans=[]
 for a,b in zip(poly,poly[1:]+poly[:1]):
  ina=a[axis]>=bound if keepmore else a[axis]<=bound;inb=b[axis]>=bound if keepmore else b[axis]<=bound
  if ina:ans.append(a)
  if ina!=inb:
   f=(bound-a[axis])/(b[axis]-a[axis]);ans.append(a+(b-a)*f)
 return ans
def projected_mask(P,Fs):
 mask=np.zeros((N,N),bool);V=N/2-P[:,:2].astype(float)/PIX
 for tri in V[Fs]:
  lo=np.maximum(np.floor(tri.min(0)).astype(int),0);hi=np.minimum(np.floor(tri.max(0)).astype(int),N-1)
  for j in range(lo[1],hi[1]+1):
   for i in range(lo[0],hi[0]+1):
    pol=list(tri)
    for ax,b,more in ((0,i,True),(0,i+1,False),(1,j,True),(1,j+1,False)):
     if not pol:break
     pol=clip(pol,ax,b,more)
    if len(pol)>=3:
     a=np.asarray(pol);aa=abs(float(np.sum(a[:,0]*np.roll(a[:,1],-1)-a[:,1]*np.roll(a[:,0],-1))))*.5
     if aa>1e-12:mask[j,i]=True
 return mask
def grow(m,r):
 p=np.pad(m,r);out=np.zeros_like(m)
 for i in range(2*r+1):
  for j in range(2*r+1):out|=p[i:i+m.shape[0],j:j+m.shape[1]]
 return out
def native_mask(m):
 return m.reshape(20,16,20,16).any(axis=(1,3))
def largest(m):
 left=set(map(tuple,np.argwhere(m)));big=0
 while left:
  q=[left.pop()];sz=0
  while q:
   y,x=q.pop();sz+=1
   for p in ((y-1,x),(y+1,x),(y,x-1),(y,x+1)):
    if p in left:left.remove(p);q.append(p)
  big=max(big,sz)
 return big
def score_mask(pa,pb,masks,clean):
 diff=np.max(np.abs(pa[...,:3].astype(float)-pb[...,:3].astype(float)),axis=2)/255
 need(np.count_nonzero(clean)>0,'clean ROI nonempty')
 p99=float(np.quantile(diff[clean],.99));threshold=max(3/255,p99);ss={}
 for name,m in masks.items():
  above=m&(diff>threshold);ss[name]={'support_pixels':int(m.sum()),'above':int(above.sum()),'largest4':largest(above),'mae':float(diff[m].mean()) if np.any(m) else 0.,'maximum':float(diff[m].max()) if np.any(m) else 0.}
 return {'clean_pixels':int(clean.sum()),'clean_p99':p99,'threshold':threshold,'masks':ss}

def interpolated_normals(C,norm,xq,yq,shape):
 xs=C[:shape[1],0].astype(float);ys=C[:np.prod(shape),1].reshape(shape)[:,0].astype(float)
 i=np.searchsorted(xs,xq,side='right')-1;j=np.searchsorted(ys,yq,side='right')-1;need(np.all((i>=0)&(i<shape[1]-1)&(j>=0)&(j<shape[0]-1)),'ROI physical chart')
 dx=(xq-xs[i])/(xs[i+1]-xs[i]);dy=(yq-ys[j])/(ys[j+1]-ys[j])
 a=j*shape[1]+i;b=a+1;c=a+shape[1];d=c+1
 n=np.where((dx>=dy)[:,None],norm[a]*(1-dx)[:,None]+norm[b]*(dx-dy)[:,None]+norm[d]*dy[:,None],norm[a]*(1-dy)[:,None]+norm[c]*(dy-dx)[:,None]+norm[d]*dx[:,None])
 return n/np.linalg.norm(n,axis=1)[:,None]

def eval_images(C,front,neg,pos,normals,raws,pngs,natives):
 shape=neg.shape;off=neg.size;rows=np.arange(shape[0])[:,None];mid=shape[0]//2
 ml=(pos>0)&(rows<mid);mr=(pos>0)&(rows>mid);mt=neg>0
 masks={k:projected_mask(C,front[np.any(m.ravel()[front],axis=1)]) for k,m in (('left',ml),('right',mr),('central',mt))}
 union=masks['left']|masks['right']|masks['central'];clean=~grow(union,2);nom={k:native_mask(v) for k,v in masks.items()};nom['banks']=nom['left']|nom['right'];nclean=~native_mask(grow(union,2))
 results={};allpol=True;allmacro=True;allnative=True
 for sign in ('plus','minus'):
  ls=1 if sign=='plus' else -1;light=np.array((0,ls*math.cos(math.radians(40)),math.sin(math.radians(40))))
  sa=score_mask(pngs[('A',sign)],pngs[('B',sign)],{'left':masks['left'],'right':masks['right']},clean);sn=score_mask(natives[('A',sign)],natives[('B',sign)],nom,nclean)
  macro=all(sa['masks'][k]['largest4']>=2 for k in ('left','right'));nat=sn['masks']['banks']['largest4']>=2;allmacro&=macro;allnative&=nat
  dl=(raws[('B',sign)][...,:3].astype(float)-raws[('A',sign)][...,:3].astype(float))@np.array([.2126,.7152,.0722])
  flanks=[]
  for v in (-2.5*W,-1.5*W,1.5*W,2.5*W):
   cx=int(math.floor(N/2));cy=int(math.floor(N/2-v/PIX));xx,yy=np.meshgrid(np.arange(cx-1,cx+2),np.arange(cy-1,cy+2));xq=(N/2-xx.ravel()-.5)*PIX;yq=(N/2-yy.ravel()-.5)*PIX
   a=interpolated_normals(C,normals['A'],xq,yq,shape);b=interpolated_normals(C,normals['B'],xq,yq,shape);pred=float(np.mean((b-a)@light));obs=float(np.mean(dl[yy,xx]));ok=pred!=0 and obs!=0 and pred*obs>0
   allpol&=ok;flanks.append({'v_m':v,'pixel_xy_bottom':[cx,cy],'normal_cosine_delta':pred,'scene_linear_luma_delta':obs,'sign_match':bool(ok)})
  results[sign]={'macro_visibility':sa,'native_footprint_proxy_visibility':sn,'macro_visible':bool(macro),'native_proxy_visible':bool(nat),'flanks':flanks}
 for a,b in zip(results['plus']['flanks'],results['minus']['flanks']):
  allpol&=a['normal_cosine_delta']*b['normal_cosine_delta']<0 and a['scene_linear_luma_delta']*b['scene_linear_luma_delta']<0
 for sign in ('plus','minus'):
  fl=results[sign]['flanks']
  for j in (0,2):allpol&=fl[j]['normal_cosine_delta']*fl[j+1]['normal_cosine_delta']<0 and fl[j]['scene_linear_luma_delta']*fl[j+1]['scene_linear_luma_delta']<0
 return {'results':results,'macro_causal_polarity_pass':bool(allpol),'macro_pixel_gate_pass':bool(allmacro),'native_footprint_proxy_gate_pass':bool(allnative),'native_renderer_executed':False,'physical_FWHM_m':2*W*math.sqrt(1-2**(-1/3)),'hero_pixels_FWHM':2*W*math.sqrt(1-2**(-1/3))/PIX,'native_pixels_FWHM':2*W*math.sqrt(1-2**(-1/3))/.001016,'masks_SHA256':{k:ASH(v) for k,v in masks.items()},'final_art_adoption':'HOLD: independent visual review and actual native renderer not executed; no whole-object claim'}

def render(C,A,B,front,F,neg,pos):
 sc,cam,mat,lo,out=scene_setup();REPORT['actual_renderer_projection']=projection(sc,cam);REPORT['gates']['actual_projection']=True
 ob={};normals={}
 for name,p in (('A',A),('B',B)):
  ob[name],normals[name]=setup_mesh(sc,name,p,F,len(front),mat)
 REPORT['mesh_render_SHA256']={k:{'coords':ASH(p),'faces':ASH(F),'normals':ASH(normals[k])} for k,p in (('A',A),('B',B))};REPORT['gates']['actual_Blender_geometry_readback']=True;save()
 # fixed scene except chosen visible mesh and one sun's opposing direction.
 raws={};pngs={};natives={}
 for sign,sg in (('plus',1),('minus',-1)):
  elev=math.radians(40);lo.rotation_euler=(-Vector((0,sg*math.cos(elev),math.sin(elev)))).to_track_quat('-Z','Y').to_euler()
  for name in ('A','B'):
   need(time.monotonic()-START<120,'time cap before render');key=(name,sign);label=f'{name}-{sign}'
   for k,o in ob.items():o.hide_render=(k!=name)
   path=ROOT/(label+'.png');exr=ROOT/(label+'-linear-0001.exr');need(not path.exists() and not exr.exists(),'no render retry')
   out.file_slots[0].path=label+'-linear-';sc.render.filepath=str(path);t=time.monotonic();bpy.context.view_layer.update();bpy.ops.render.render(write_still=True)
   need(path.is_file() and exr.is_file(),'actual PNG and EXR')
   arr=readimg(exr,N,N);need(np.isfinite(arr).all() and np.min(arr[...,3])>.99,'opaque finite linear render')
   raw=pngraw(path);need(raw.shape==(N,N,4) and np.min(raw[...,3])==255,'native actual hero PNG shape')
   proxy=average16(arr);pp=ROOT/(label+'-native-mean-proxy.png');display(proxy,sc,pp);npr=pngraw(pp);need(npr.shape==(20,20,4) and np.min(npr[...,3])==255,'native proxy PNG shape')
   raws[key]=arr;pngs[key]=raw;natives[key]=npr
   REPORT['renders'].append({'label':label,'png_sha256':FSH(path),'linear_exr_sha256':FSH(exr),'linear_float_sha256':ASH(arr),'native_proxy_png_sha256':FSH(pp),'native_proxy_linear_sha256':ASH(proxy),'seconds':time.monotonic()-t,'sun_matrix':[list(row) for row in lo.matrix_world],'camera_matrix':[list(row) for row in cam.matrix_world]});save()
 need(len(REPORT['renders'])==4,'four renders only');REPORT['gates']['four_renders_only']=True
 REPORT['visual_numeric']=eval_images(C,front,neg,pos,normals,raws,pngs,natives);save()

try:
 REPORT['synthetic']=synthetic(); REPORT['gates']['synthetic_all_pass']=True
 # Verify native digital readback in both derived constant image sizes independently.
 for f in ('synthetic-constant320.png','synthetic-constant20.png'):
  p=ROOT/f;a=pngraw(p);b=readimg(p,a.shape[1],a.shape[0],True);need(np.max(np.abs(a.astype(float)/255-b))<=1/255+1e-7,'raw PNG independent constant display readback')
 (ROOT/'synthetic-evidence.json').write_text(json.dumps(REPORT['synthetic'],indent=2,allow_nan=False));REPORT['synthetic_evidence_sha256']=FSH(ROOT/'synthetic-evidence.json');save()
 C,A,B,front,F,neg,pos=actual();render(C,A,B,front,F,neg,pos)
 need(FSH(BEST)==BEST_SHA and FSH(OLD)==OLD_SHA and FSH(SOURCE)==SRC_SHA,'old assets unchanged')
 REPORT['technical_all_pass']=all(REPORT['gates'].values());REPORT['render_time_cap_pass']=time.monotonic()-START<120;need(REPORT['render_time_cap_pass'],'120s cap');save()
except Exception as e:
 REPORT['fatal']=repr(e);REPORT['technical_all_pass']=False;save();raise
