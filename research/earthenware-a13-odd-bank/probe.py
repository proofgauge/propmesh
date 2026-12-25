from pathlib import Path
import math,time,hashlib,json,resource
import numpy as np
import bpy
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
ROOT=Path(__file__).resolve().parent;START=time.monotonic();CPU=time.process_time()
SHA=lambda b:hashlib.sha256(b).hexdigest();FSH=lambda p:SHA(p.read_bytes());ASH=lambda a:SHA(np.ascontiguousarray(a).tobytes())
PLAN_SHA='2e30ace2d63fd74a23e41596b59480f6518785fdd1530570a0894d5456572f35';assert FSH(ROOT/'PLAN.md')==PLAN_SHA
# Immutable failed A12 provenance; never import/run its code.
old=ROOT.parent/'propmesh-tool-sweep-private-20261225';assert FSH(old/'actual-evidence.json')=='541d593c0cebd239705b06ec4b889f77a16e7d64588680a3e30d2bd8f7ca56a3' and FSH(old/'probe2.py')=='14e4b994080d97fc1bd85c702bf7d9e41b7c6293d623e269f25bd2cfe68f4ee8'
assert not any((ROOT/k).exists() for k in ('actual-evidence.json','fields.npz','A-48.png','B-48.png','A-384.png','B-384.png'))
SOURCE=ROOT.parent/'propmesh-metric-coupon-private-20261225/A7/fields.npz';SRC_SHA='931406d554f5568b563f34ac5f8adf4b89b6fd55dd071a62dc47639718ebc5a8';MATRIX_SHA='02d2b37390138708f0b336eacd1949b8452b58e351892dd5331b0f9d16e7a498'
BEST=ROOT.parent/'propmesh-shoulder-private-20261225/shoulder.glb';BEST_SHA='1ce63031ec96d459b773bd6fb6964687f61707536069a204ca0fb2f3a3eb32ed'
assert FSH(SOURCE)==SRC_SHA and FSH(BEST)==BEST_SHA and bpy.app.version==(4,3,2)
REPORT={'plan_sha256':PLAN_SHA,'source_sha256':FSH(Path(__file__)),'source_A7_sha256':SRC_SHA,'best_shoulder_sha256':BEST_SHA,'A12_unmodified_failed_source_sha256':FSH(old/'probe2.py'),'Blender':bpy.app.version_string,'renders':[],'gates':{}}
def save():
 REPORT['wall_s']=time.monotonic()-START;REPORT['cpu_s']=time.process_time()-CPU;REPORT['rss_KiB']=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss;(ROOT/'actual-evidence.json').write_text(json.dumps(REPORT,indent=2,allow_nan=False))
def need(v,name):
 if not bool(v):raise AssertionError(name)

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

def material_pair(P0,A,B,F,front,bd,shape,peak=None,gap_threshold=0,actual_report=False,mirror=None):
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
 gs=[graph(p,F,front,bd,shape,gap_threshold,mirror=mirror) for p in (A,B)]
 return stats,errs,gs,ss[0]

def smooth(a):return a*a*(3.-2.*a)
def cross(t,a):
 return smooth(np.where(t<=a,(t+1)/(a+1),(1-t)/(1-a)))

QY=2.**-27;QZ=2.**-27;QX=2.**-40

def ticks(vals,q,name):
 vals=np.asarray(vals,dtype=np.float64);z=np.rint(vals/q).astype(np.int64);need(np.array_equal(z.astype(float)*q,vals),name);return z

def integerproof(P0,A,B,front,shape,mirror):
 nr,nc=shape;off=nr*nc;lo,mid,hi=mirror
 a=P0[:off,2].astype(float)-A[:off,2].astype(float);b=P0[:off,2].astype(float)-B[:off,2].astype(float)
 need(np.min(a)>=0 and np.min(b)>=0,'integer negative-only')
 need(np.array_equal(a>0,b>0),'integer same support vertices')
 need(float(a.max())==float(b.max()) and np.array_equal(np.flatnonzero(a==a.max()),np.flatnonzero(b==b.max())),'integer exact peak')
 need(np.array_equal(P0[:off,:2],A[:off,:2]) and np.array_equal(P0[:off,:2],B[:off,:2]),'integer sameXY')
 support=np.any(a[front]>0,axis=1);Fs=front[support];need(len(Fs)>0,'integer support empty')
 ii=np.unique(Fs);xx=ticks(P0[ii,0],QX,'actual x dyadic');yy=ticks(P0[ii,1],QY,'actual y dyadic')
 ix=np.zeros(off,dtype=np.int64);iy=np.zeros_like(ix);ix[ii]=xx;iy[ii]=yy
 X=ix[Fs];Y=iy[Fs];det=(X[:,1]-X[:,0])*(Y[:,2]-Y[:,0])-(Y[:,1]-Y[:,0])*(X[:,2]-X[:,0]);need(np.all(det>0),'integer projected orientation')
 # Integer area weights include all actual support triangles; pending delta exists only on interior support.
 w=np.zeros(off,np.int64);np.add.at(w,Fs.ravel(),np.repeat(det,3));wg=w.reshape(shape)
 need(np.array_equal(wg[lo+1:mid,:],wg[hi-1:mid:-1,:]),'integer paired PL weights')
 za=A[:off,2].astype(float);zb=B[:off,2].astype(float);active=a>0;_za=ticks(za[active],QZ,'A active z tick');_zb=ticks(zb[active],QZ,'B active z tick')
 delta=ticks(zb-za,QZ,'actual delta tick');dg=delta.reshape(shape)
 need(np.array_equal(dg[lo+1:mid,:],-dg[hi-1:mid:-1,:]),'integer antisymmetric delta ticks')
 need(np.count_nonzero(dg[:lo+1])==0 and np.count_nonzero(dg[mid])==0 and np.count_nonzero(dg[hi:])==0,'zero boundary center delta')
 need(np.count_nonzero(delta[~active])==0,'zero nonsupport delta')
 total=sum(int(i)*int(j) for i,j in zip(w,delta) if j!=0);need(total==0,'integer exact volume numerator')
 return {'support_face_ids_sha256':ASH(np.flatnonzero(support)),'support_faces':int(support.sum()),'weight_sha256':ASH(w),'weight_pair_max_error':0,'actual_delta_sha256':ASH(delta),'delta_nonzero_vertices':int(np.count_nonzero(delta)),'max_absolute_delta_ticks':int(np.max(np.abs(delta))),'max_absolute_delta_m':float(np.max(np.abs(delta))*QZ),'signed_volume_numerator_exact':str(total),'area_unit_QX_QY':QX*QY*.5,'volume_unit_QX_QY_QZ':QX*QY*QZ/6,'exact_projected_area_integer':str(sum(int(x) for x in det)), 'max_peak_m':float(a.max()),'peak_idx':np.flatnonzero(a==a.max()).tolist()}

def synthetic():
 shape=(3,3);v=np.arange(-1,2,dtype=float)*.001;X,Y=np.meshgrid(v,v);z=np.zeros_like(X);d=z.copy();d[1,1]=.00018
 front,bd,F=topology(*shape);P0=shell(X,Y,z,z-.006);P=shell(X,Y,z-d,z-.006)
 st,er,gs,_=material_pair(P0,P,P,F,front,bd,shape,.00018);need(st[0]['support_triangles']==6 and abs(st[0]['projected_support_area']-3e-6)<1e-15,'known analytic support');need(abs(st[0]['removed_PL_volume']-.18e-9)<1e-18 and abs(st[0]['closed_shell_difference']-.18e-9)<1e-18,'known analytic volume')
 # Cast of this analytic fixture is separately checked; no historical depth interpretation.
 st32,er32,g32,_=material_pair(P0.astype('f4'),P.astype('f4'),P.astype('f4'),F,front,bd,shape,.00018)
 shape=(5,5);mirror=(0,2,4);x=np.array([-3000000000,-1600000000,0,1300000000,3200000000],dtype=np.int64);cent=np.array([-5120,10240,-15360,20480,30720],dtype=np.int64);half=np.array([131072,196608,262144,327680,393216],dtype=np.int64)
 X=np.broadcast_to(x[None,:]*QX,shape);Y=(cent[None,:]+np.arange(-2,3)[:,None]*half[None,:]//2)*QY;Z=np.zeros(shape);back=Z-.006
 # All x values after casting must be exact at QX; area coordinates from f32, not nominal ints.
 P0=shell(X,Y,Z,back).astype('f4');DA=Z.copy();DA[1,2]=8192*QZ;DA[2,2]=16384*QZ;DA[3,2]=8192*QZ;DB=DA.copy();DB[1,2]-=1024*QZ;DB[3,2]+=1024*QZ
 A=shell(X,Y,Z-DA,back).astype('f4');B=shell(X,Y,Z-DB,back).astype('f4');front,bd,F=topology(*shape,mirror)
 proof=integerproof(P0,A,B,front,shape,mirror);stp,errp,gp,_=material_pair(P0,A,B,F,front,bd,shape,mirror=mirror)
 failures={}
 def neg(name,reason,func):
  try:func()
  except AssertionError as e:need(str(e)==reason,f'{name} wrong failure {str(e)}');failures[name]=str(e);return
  raise AssertionError(f'{name} unexpectedly succeeded')
 f=front.copy();nr,nc=shape;r=0;c=1;i=2*(r*(nc-1)+c);a=r*nc+c;b=a+1;cc=a+nc;d=cc+1;f[i:i+2]=[[a,b,cc],[b,d,cc]]
 neg('wrong_diagonal','integer paired PL weights',lambda:integerproof(P0,A,B,f,shape,mirror))
 M=B.copy();M[3*5+2,2]-=QZ;neg('one_quantum_unpaired','integer antisymmetric delta ticks',lambda:integerproof(P0,A,M,front,shape,mirror))
 M=B.copy();M[2*5+2,2]-=QZ;neg('peak_changed','integer exact peak',lambda:integerproof(P0,A,M,front,shape,mirror))
 M=B.copy();M[2*5+1,2]-=QZ;neg('support_added','integer same support vertices',lambda:integerproof(P0,A,M,front,shape,mirror))
 M=B.copy();M[bd[0],2]-=QZ;neg('boundary_moved','boundary/back unchanged',lambda:material_pair(P0,A,M,F,front,bd,shape,mirror=mirror))
 M=B.copy();M[2*5+2,2]=QZ;neg('height_addition','integer negative-only',lambda:integerproof(P0,A,M,front,shape,mirror))
 f=front.copy();f[0]=f[0,::-1];ff=F.copy();ff[0]=ff[0,::-1];neg('face_reversed','front projected orientation',lambda:graph(A,ff,f,bd,shape,0,mirror=mirror))
 M=A.copy();M[2*5+2,1]=M[1*5+2,1];M[25+2*5+2,1]=M[25+1*5+2,1];neg('row_duplicate','row/column injectivity',lambda:graph(M,F,front,bd,shape,0,mirror=mirror))
 M=A.copy();M[2*5+2,2]=M[25+2*5+2,2]-.0001;neg('negative_gap','local gap',lambda:graph(M,F,front,bd,shape,0,mirror=mirror))
 M=A.copy();M[2*5+2,2]=M[25+2*5+2,2]+.005;neg('positive_but_thin_gap','local gap',lambda:graph(M,F,front,bd,shape,0,mirror=mirror))
 M=A.copy();M[2*5+2,2]=np.nan;neg('nonfinite','finite',lambda:graph(M,F,front,bd,shape,0,mirror=mirror))
 return {'analytic_f64':st,'analytic_f32':st32,'mirror_integer_proof':proof,'mirror_physical':stp,'mirror_relative_errors':errp,'mirror_graph':gp,'negative_rejections':failures}

R=.09708874322619415;W=.040;TH=.006;PEAK=.00018;KAPPA=.75;NR=185;NC=321;BEGIN=128;END=192;STRIP=slice(80,105);MIRROR=(80,92,104)

def actual():
 matrix=np.load(SOURCE)['matrix'];need(matrix.shape==(321,321) and ASH(matrix)==MATRIX_SHA,'matrix identity')
 u=np.linspace(-W/2,W/2,NC);s=np.linspace(0,1,END-BEGIN+1);j=np.arange(-12,13,dtype=np.int64);t=j/12.;S,T=np.meshgrid(s,t,indexing='ij')
 vc=np.zeros(NC);width=np.full(NC,.00015);vc[BEGIN:END+1]=.00030*np.sin(2*math.pi*s);vc[[BEGIN,END]]=0;width[BEGIN:END+1]=.00015+.00125*np.sin(math.pi*s)**2;width[[BEGIN,END]]=.00015
 C=np.rint(vc/QY).astype(np.int64);WW=np.rint(width/QY).astype(np.int64);jj=np.abs(j);K=(WW[:,None]*jj[None,:]+6)//12*np.sign(j)[None,:];YY=(C[:,None]+K)*QY
 V=np.stack([np.r_[np.linspace(-W/2,z[0],81),z[1:],np.linspace(z[-1],W/2,81)[1:]] for z in YY],axis=1);need(V.shape==(NR,NC),'grid shape')
 U=np.broadcast_to(u[None,:],V.shape);X=R*np.sin(U/R);z_curve=R*np.cos(U/R)-R
 # Interpolate only own source microheight in exact new material coordinates.
 vf=np.clip((V+W/2)/(W/(NC-1)),0,NC-1);ii=np.clip(np.floor(vf).astype(int),0,NC-2);alpha=vf-ii;bb=np.arange(NC)[None,:];carrier=matrix[ii,bb]*(1-alpha)+matrix[ii+1,bb]*alpha
 need(np.max(np.abs(carrier))<=np.max(np.abs(matrix))+1e-15,'carrier interpolation bounds')
 z0=(z_curve+carrier).astype('f4');back=(z_curve-TH).astype('f4');P0=shell(X,V,z0,back).astype('f4');front,bd,F=topology(NR,NC,MIRROR)
 need(np.array_equal(ticks(P0[:NR*NC,0],QX,'X lattice').reshape(NR,NC),np.repeat(ticks(P0[:NC,0],QX,'X lattice')[None,:],NR,axis=0)),'X aligned')
 Yread=P0[:NR*NC,1].reshape(NR,NC)[STRIP,:].T;need(np.array_equal(ticks(Yread,QY,'Y strip lattice'),C[:,None]+K),'exact Y strip ticks')
 pressure=np.sin(math.pi*S)**2*(.8+.2*np.cos(4*math.pi*S));sym=(1-T*T)**2;odd=T*sym*(1-sym);h=PEAK*pressure*sym;d=PEAK*pressure*KAPPA*odd;h[0,:]=h[-1,:]=0.;h[:,0]=h[:,-1]=0;d[0,:]=d[-1,:]=0.;d[:,0]=d[:,-1]=0;d[:,12]=0
 center=(32,12);m=np.ones_like(h,bool);m[center]=False;gapA=PEAK-float(h[m].max());gapB=PEAK-float((h+d)[m].max());need(np.isclose(h[center],PEAK,rtol=0,atol=1e-18) and d[center]==0 and min(gapA,gapB)>2*QZ,'nominal peak separation')
 need(np.all(h+d>=0) and np.max(h+d)<=PEAK*(1+1e-12),'nominal negative-only/peak')
 active=h>0;za=z0.copy();region=za[STRIP,BEGIN:END+1].T.copy();need(region.shape==h.shape,'region shape')
 ztick=np.floor((region[active].astype(float)-h[active])/QZ).astype(np.int64);need(np.max(np.abs(ztick))<2**24,'active Z integer exact f32')
 ar=region.copy();ar[active]=(ztick*QZ).astype('f4');za[STRIP,BEGIN:END+1]=ar.T
 # Compute positive bank once and mirror exact integer difference, no independent rounding.
 dt=np.zeros(h.shape,np.int64);kp=np.floor(np.abs(d[:,13:])/QZ).astype(np.int64);dt[:,13:]=-kp;dt[:,:12]=kp[:,::-1];dt[0,:]=dt[-1,:]=0;dt[:,0]=dt[:,-1]=0;dt[:,12]=0
 br=ar.copy();br[active]=((ticks(ar[active],QZ,'active A Z exact')+dt[active])*QZ).astype('f4');zb=za.copy();zb[STRIP,BEGIN:END+1]=br.T
 A=shell(X,V,za,back).astype('f4');B=shell(X,V,zb,back).astype('f4')
 actual_lossA=z0.astype(float)-za.astype(float);actual_lossB=z0.astype(float)-zb.astype(float)
 targetmask=np.zeros_like(V,bool);targetmask[STRIP,BEGIN:END+1]=active.T;need(np.array_equal(actual_lossA>0,targetmask) and np.array_equal(actual_lossB>0,targetmask),'strict interior exact support')
 need(np.array_equal(A[B.shape[0]//2:],B[B.shape[0]//2:]),'back exact')
 REPORT['actual_spec']={'seed_provenance_no_random_draw':20261225,'max_width_nominal_m':float(2*width.max()),'peak_m_ours':PEAK,'kappa':KAPPA,'gap_to_peak_nominal_A':gapA,'gap_to_peak_nominal_B':gapB,'qY_qZ':QY,'qX':QX,'base_microheight_range_m':[float(matrix.min()),float(matrix.max())],'source_matrix_sha256':ASH(matrix),'base_sha256':ASH(P0),'A_sha256':ASH(A),'B_sha256':ASH(B),'carrier_grid':[NR,NC],'original_A12_executed_again':False,'global_gap_expected_analytic_m':.003947303196741138}
 np.savez_compressed(ROOT/'fields.npz',u=U,v=V,base=P0,A=A,B=B,front_faces=front,faces=F,boundary=bd,depth_A=actual_lossA,depth_B=actual_lossB,base_height=carrier,odd_delta_ticks=dt);REPORT['fields_sha256']=FSH(ROOT/'fields.npz');save()
 integer=integerproof(P0,A,B,front,(NR,NC),MIRROR);REPORT['actual_integer_proof']=integer;REPORT['gates']['exact_PL_pair_balance']=True;save()
 st,err,geom,support=material_pair(P0,A,B,F,front,bd,(NR,NC),PEAK,0,actual_report=True,mirror=MIRROR)
 REPORT['actual_stats']=st;REPORT['actual_errors']=err;REPORT['actual_geometry']=geom;REPORT['gates']['actual_geometry']=True;save()
 return A,B,F,front,support,vc,width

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

