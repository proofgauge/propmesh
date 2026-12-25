"""L1-C fixed physical sweep/card/light + geometric mask. No external assets."""
from common import *
from scipy.ndimage import distance_transform_edt,gaussian_filter
H=.2390013188123703
RADIUS=1.5
SWEEP_R=.24
CARD_R=.85
CARD_X=.90
CARD_Y=-.35
CARD_W=2.
CARD_H=.90
KEY_C=np.array([-1.4,-1.8,1.75])
KEY_SIZE=2.4
KEY_POWER=135.
N_ARC=128
N_RAMP=64
BANDS=((.12,.24),(.30,.42),(.48,.60),(.70,.80))
def source_bounds():
 c=json.loads(CAMERA.read_text());mi,ma=np.array(c['base_bounds'],np.float32);t=(mi+ma)*np.float32(.5)
 assert float(np.max(ma-mi))==H
 return c,t.astype(float)
def stage(sign,t,h=H,roll=True):
 assert sign in (1,-1) and np.isfinite(t).all() and h==H
 th=np.linspace(0,np.pi/2,N_ARC+1)
 # Exact unchanged back arc and wall; one limited foreground continuous slope.
 back=np.vstack((np.stack((1+RADIUS*np.sin(th),RADIUS*(1-np.cos(th))),axis=1),[2.5,4.]))
 back[0]=[1.,0.];back[-2]=[2.5,1.5]
 nb=np.vstack((np.stack((np.zeros_like(th),-sign*np.sin(th),np.cos(th)),axis=1),[0,-sign,0]))
 nb[0]=[0,0,1];nb[-2]=[0,-sign,0]
 if roll:
  r=np.linspace(0,1,N_RAMP+1);f=r**3*(10-15*r+6*r*r);der=(.1/1.5)*30*r*r*(1-r)*(1-r)
  front=np.vstack(([-6.,-.1],np.stack((-2.5+1.5*r,-.1+.1*f),axis=1)));front[-1]=[-1.,0.]
  nf=np.vstack(([0,0,1],normalize(np.stack((np.zeros_like(r),-sign*der,np.ones_like(r)),axis=1))))
 else:
  front=np.array([[-6.,0.]])
  nf=np.array([[0.,0.,1.]])
 p=np.vstack((front,back));norm=np.vstack((nf,nb))
 v=np.empty((2*len(p),3),np.float32)
 v[:,0]=np.tile(t[0]+h*np.array([-4.,4.]),len(p));v[:,1]=np.repeat(t[1]+h*sign*p[:,0],2);v[:,2]=np.repeat(h*p[:,1],2)
 f=np.array([[2*i,2*i+1,2*i+3,2*i+2] for i in range(len(p)-1)],dtype=np.int32)
 if sign<0:f=f[:,::-1].copy()
 vn=np.repeat(norm,2,axis=0).astype(np.float32)
 # Passive one-sided card face: N = (-sign, 0, 0), true finite plane.
 cp=np.array([[CARD_X,CARD_Y-CARD_W/2,-CARD_H/2],[CARD_X,CARD_Y-CARD_W/2,CARD_H/2],[CARD_X,CARD_Y+CARD_W/2,CARD_H/2],[CARD_X,CARD_Y+CARD_W/2,-CARD_H/2]],float)
 cp[:,0:2]*=sign;card=(t[None,:]+h*cp).astype(np.float32)
 cf=np.array([[0,1,2,3]],np.int32)
 return dict(sweep_v=v,sweep_f=f,sweep_normals=vn,card_v=card,card_f=cf,key_center=(t+h*KEY_C*np.array([sign,sign,1])).astype(np.float32),key_size=h*KEY_SIZE,key_power=h*h*KEY_POWER)
def mask2d(xy,F,n):
 xy=np.asarray(xy,float);F=np.asarray(F)
 assert xy.ndim==2 and xy.shape[1]==2 and np.isfinite(xy).all() and F.ndim==2 and F.shape[1]==3 and len(F)>0 and np.issubdtype(F.dtype,np.integer) and F.min()>=0 and F.max()<len(xy) and type(n) is int and n>0
 m=np.zeros((n,n),bool);Q=xy[F];lo=np.maximum(np.ceil(Q.min(1)-.5).astype(int),0);hi=np.minimum(np.floor(Q.max(1)-.5).astype(int),n-1)
 for i in np.where(np.all(lo<=hi,axis=1))[0]:
  q=Q[i];a=q[1]-q[0];b=q[2]-q[0];det=a[0]*b[1]-a[1]*b[0]
  if abs(det)<1e-14:continue
  x0,y0=lo[i];x1,y1=hi[i];x,y=np.meshgrid(np.arange(x0,x1+1)+.5,np.arange(y0,y1+1)+.5);dx=x-q[0,0];dy=y-q[0,1];u=(dx*b[1]-dy*b[0])/det;w=(a[0]*dy-a[1]*dx)/det
  m[y0:y1+1,x0:x1+1]|=(u>=-1e-10)&(w>=-1e-10)&(u+w<=1+1e-10)
 return m
def projection_xys(P,cam,n=320):
 M=np.asarray(cam['view_matrix'],float);p=np.asarray(P,float);vv=p@M[:3,:3].T+M[:3,3]
 return np.c_[n/2+vv[:,0]*n/cam['ortho_scale'],n/2-vv[:,1]*n/cam['ortho_scale']]
def mesh_mask(P,F,cam,n=320):return mask2d(projection_xys(P,cam,n),F,n)
def center(m,a,b):
 assert m.ndim==2 and m.dtype==bool and m.any() and 0<=a<b<=1
 y,x=np.where(m);q=(y.max()-np.arange(m.shape[0]))/(y.max()-y.min());z=np.zeros_like(m)
 for j in range(y.min(),y.max()+1):
  xx=np.where(m[j])[0]
  if len(xx):
   # fractional row-width coordinates, pixel centers relative outermost pixel cell edges.
   f=(np.arange(m.shape[1])-xx[0]+.5)/(xx[-1]-xx[0]+1);z[j]=m[j]&(f>=a)&(f<=b)
 return z,q
def roi(m,a,b,qlo,qhi,edge=0):
 c,q=center(m,a,b);use=c&(q[:,None]>=qlo)&(q[:,None]<qhi)
 if edge:use&=distance_transform_edt(m)>edge
 assert use.sum()>0
 return use
def ratio(a,b):
 a,b=float(a),float(b);assert np.isfinite(a) and np.isfinite(b) and b>0
 return a/b
def geom_report(sign,t,G,cam,S):
 v,f,n=S['sweep_v'],S['sweep_f'],S['sweep_normals'];p=G['P'].astype(float);d=sign*(v[::2,1].astype(float)-t[1]);z=v[::2,2].astype(float)
 assert len(v)==2*(N_ARC+N_RAMP+4) and len(f)==N_ARC+N_RAMP+3 and np.unique(v,axis=0).shape==v.shape and np.isfinite(v).all()
 assert np.all(np.diff(d)>=0) and np.all(np.diff(z)>=0) and np.all(np.hypot(np.diff(d),np.diff(z))>0)
 # Face triangle orientation, shared finite strip edges.
 T=v[f[:,:3]].astype(float);u=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]);areas=np.linalg.norm(u,axis=1);assert areas.min()>0
 unit=u/areas[:,None];ndot=np.einsum('ij,ij->i',unit,normalize(n[f].mean(1)));assert ndot.min()>.999
 edges={}
 for x in f:
  for a,b in zip(x,np.roll(x,-1)):
   k=tuple(sorted((int(a),int(b))));edges.setdefault(k,[]).append((int(a),int(b)))
 assert all(len(x)==1 or (len(x)==2 and x[0]==x[1][::-1]) for x in edges.values())
 assert np.min(p[:,2])==0 and np.max(sign*(p[:,1]-t[1]))<H
 assert np.max(sign*(p[:,1]-t[1]))<H and np.min(sign*(p[:,1]-t[1]))>-6*H and np.max(abs(p[:,0]-t[0]))<4*H
 card=S['card_v'].astype(float);assert np.min(card[:,2])>0 and np.max(sign*(card[:,1]-t[1]))<H and np.min(sign*(card[:,0]-t[0]))>np.max(sign*(p[:,0]-t[0]))
 cface=card[S['card_f'][0]];cn=normalize(np.cross(cface[1]-cface[0],cface[2]-cface[0]));assert np.array_equal(cn,np.array([-sign,0.,0.]))
 cardxy=projection_xys(card,cam);assert cardxy[:,0].min()>320
 # Exact original floor support plateau covers all source body projections.
 assert np.min(sign*(p[:,1]-t[1]))>-H and np.max(sign*(p[:,1]-t[1]))<H
 rays=ray_report(sign,t,cam,v)
 assert rays['stage_rays_all_hit'] and rays['stage_camera_rays']==102400
 return dict(sweep_vertices=len(v),sweep_faces=len(f),min_face_area_m2=float(areas.min()),face_normal_min_dot=float(ndot.min()),edge_incidence_valid=True,nonoverlap_by_monotone_profile=True,body_floor_min_z=float(p[:,2].min()),body_entire_on_z0_plateau=True,card_min_z=float(card[:,2].min()),card_min_screen_x=float(cardxy[:,0].min()),**rays,shape_sha={k:SHA(x.tobytes()) for k,x in S.items() if isinstance(x,np.ndarray)})
def ray_report(sign,t,cam,v):
 d=sign*(v[::2,1].astype(float)-t[1]);z=v[::2,2].astype(float)
 cw=np.asarray(cam['camera_world'],float);axes=normalize(cw[:3,:3].T).T;rr=axes[:,0];up=axes[:,1];direction=-axes[:,2];N=320;x,y=np.meshgrid(np.arange(N)+.5,np.arange(N)+.5)
 O=cw[:3,3]+((x.ravel()-N/2)*cam['ortho_scale']/N)[:,None]*rr+((N/2-y.ravel())*cam['ortho_scale']/N)[:,None]*up
 od=sign*(O[:,1]-t[1]);oz=O[:,2];vd=sign*direction[1];vz=direction[2];best=np.full(len(O),np.inf)
 for i in range(len(d)-1):
  sd=d[i+1]-d[i];sz=z[i+1]-z[i];det=vd*sz-vz*sd
  if abs(det)<1e-15:continue
  ex=d[i]-od;ey=z[i]-oz;tt=(ex*sz-ey*sd)/det;uu=(ex*vz-ey*vd)/det;xx=O[:,0]+tt*direction[0];ok=(tt>.001)&(uu>=-1e-10)&(uu<=1+1e-10)&(xx>=v[:,0].min()-1e-9)&(xx<=v[:,0].max()+1e-9);best[ok]=np.minimum(best[ok],tt[ok])
 hit=np.isfinite(best);assert hit.any();miss=(~hit).reshape(320,320)
 return dict(stage_camera_rays=int(len(best)),stage_hit_count=int(hit.sum()),stage_miss_count=int((~hit).sum()),stage_miss_rows=np.where(np.any(miss,axis=1))[0].tolist(),stage_rays_all_hit=bool(hit.all() and best[hit].max()<100),stage_ray_t_range=[float(best[hit].min()),float(best[hit].max())])
def illumination(sign):
 assert sign in (1,-1);mirror=np.array([sign,sign,1.])
 # Analytic finite-area illumination proxy only; common 1/pi omitted.
 def unit(x):return normalize(x)
 u=(np.arange(64)+.5)/64;U,V=np.meshgrid(u,u)
 def emit(c,P,s,disk):
  c=np.array(c,float);n=unit(-c);a=unit(np.cross(n,[0,0,1.]));b=unit(np.cross(a,n))
  if disk:r=s*.5*np.sqrt(U);x=r*np.cos(2*np.pi*V);y=r*np.sin(2*np.pi*V)
  else:x=(U-.5)*s;y=(V-.5)*s
  return (c+x[:,:,None]*a+y[:,:,None]*b).reshape(-1,3),n,P
 def E(e,p,n):
  q,m,P=e;v=q-np.asarray(p);d=np.linalg.norm(v,axis=1);L=v/d[:,None];return P*np.mean(np.maximum(L@(-m),0)*np.maximum(L@n,0)/d**2)
 A=[emit(np.array([-1.2,-1.6,2.1])*mirror,105,.95,True),emit(np.array([1.45,-.5,1.1])*mirror,30,1.2,True)];B=emit(KEY_C*mirror,KEY_POWER,KEY_SIZE,False)
 c=np.array([CARD_X,CARD_Y,0.])*mirror;card_normal=np.array([-1.,0,0])*mirror;aa=np.array([0,1.,0])*mirror;bb=np.array([0,0,1.]);u=(np.arange(32)+.5)/32;U2,V2=np.meshgrid(u,u);q=(c+(U2-.5)[:,:,None]*CARD_W*aa+(V2-.5)[:,:,None]*CARD_H*bb).reshape(-1,3);e=np.array([E(B,p,card_normal) for p in q])
 def bounce(p,N):
  v=q-p;d=np.linalg.norm(v,axis=1);L=v/d[:,None];return CARD_R/np.pi*CARD_W*CARD_H*np.mean(e*np.maximum(L@(-card_normal),0)*np.maximum(L@N,0)/d**2)
 result={}
 for lab,p,n in [('front_center',[0,0,0],[0,-1,0]),('up_center',[0,0,0],[0,0,1]),('lower_front',[0,-.3,-.25],normalize([0,-1,-.45])),('opposite_side',[0,0,0],[1,0,0])]:
  p=np.array(p,float)*mirror;n=np.array(n,float)*mirror;a=float(sum(E(x,p,n) for x in A));b=float(E(B,p,n));c=float(bounce(p,n));result[lab]={'A':a,'B_key':b,'B_card':c,'ratio':ratio(b+c,a)}
 assert .85<=result['front_center']['ratio']<=1.15 and KEY_POWER==105+30
 assert abs(result['front_center']['A']-8.738)<.01 and abs(result['front_center']['B_key']-8.317)<.01 and abs(result['front_center']['B_card']-.679)<.01 and abs(result['front_center']['ratio']-1.030)<.002
 assert abs(result['lower_front']['B_card']-.386)<.01 and abs(result['opposite_side']['B_card']-2.043)<.01
 # Old invalid receiver-normal-as-card-normal formula annihilates every bounce term.
 p=np.zeros(3);N=np.array([0,-sign,0.]);v=q-p;dist=np.linalg.norm(v,axis=1);L=v/dist[:,None]
 old=float(CARD_R/np.pi*CARD_W*CARD_H*np.mean(e*np.maximum(L@(-N),0)*np.maximum(L@N,0)/dist**2))
 assert old==0 and result['front_center']['B_card']>0
 result['old_shadowed_card_fixture']={'old_zero':old,'correct_nonzero':result['front_center']['B_card'],'rejected':True}
 return result
def synthetic_units():
 t=np.array([[1.,1.],[5.,1.],[1.,5.]]);f=np.array([[0,1,2]],int);m=mask2d(t,f,8);xx,yy=np.meshgrid(np.arange(8)+.5,np.arange(8)+.5);expected=(xx>=1)&(yy>=1)&(xx+yy<=6);assert np.array_equal(m,expected) and np.array_equal(m,mask2d(t,f[:,::-1],8))
 out={'known_triangle_raster_exact':True,'reverse_winding_coverage_exact':True}
 for k,fn in [('null_xy',lambda:mask2d(None,f,8)),('invalid_index',lambda:mask2d(t,np.array([[0,1,4]]),8)),('empty_ROI',lambda:roi(np.zeros((8,8),bool),.2,.8,.22,.78)),('zero_denominator',lambda:ratio(1,0)),('nonfinite_ratio',lambda:ratio(np.nan,1))]:
  try:fn()
  except (AssertionError,TypeError,ValueError):out[k+'_rejected']=True
  else:raise AssertionError(k)
 return out
