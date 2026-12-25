from pathlib import Path
from scipy.interpolate import BSpline
from scipy.ndimage import label,map_coordinates
from PIL import Image
import math,numpy as np,json,struct,hashlib,sys
p=Path(__file__).resolve().parent;root=p.parent;best=root/'propmesh-shoulder-private-20261225';old=root/'propmesh-lower-compare-private-20261225';SHA=lambda q:hashlib.sha256(q.read_bytes()).hexdigest()
assert SHA(p/'PLAN.md')=='edfc0e9293091421813826722fcca620c6e48757688838bc951ef4491a3e228c'
assert SHA(old/'contour-metrics.json')=='3b9ce664e5ebb82b04cef42f804416000999aa72291983a782b44fd5fa1d8ecc'
assert SHA(best/'camera.json')=='2f548d0a8cbbad8b9053827d894179b5433e66c589bfec7e7a287ac944bb26b8'
assert not (p/'evaluation.json').exists();r=json.loads((p/'render-evidence.json').read_text());assert len(r['renders'])==4
for e in r['renders']:assert SHA(p/e['file'])==e['sha256']
om=json.loads((old/'contour-metrics.json').read_text());camera=json.loads((best/'camera.json').read_text());Yw=np.array([.2126,.7152,.0722]);PERIODS=(.0045,.005,.006,.007,.008,.010)
def pix(q):return np.asarray(Image.open(q).convert('RGBA'))
def calc(a,t):
 x=a.astype(np.int16);L,n=label((x[:,:,0]-x[:,:,2]>t)&(x[:,:,0]-x[:,:,1]>t*.5));c=np.bincount(L.ravel());c[0]=0;m=L==np.argmax(c);Y,X=np.where(m);H=Y.max()-Y.min()+1;W=X.max()-X.min()+1
 def row(q):
  v=np.where(m[round(Y.max()-q*(H-1))])[0];return (v[-1]-v[0]+1)/W
 return W/H,[row(q) for q in (.05,.10,.20)]
def glb(path):
 b=path.read_bytes();n,k=struct.unpack_from('<II',b,12);g=json.loads(b[20:20+n]);b=b[28+n:];p=g['meshes'][0]['primitives'][0]
 def read(k,n,dtype):
  i=p['indices'] if k=='indices' else p['attributes'][k];a=g['accessors'][i];v=g['bufferViews'][a['bufferView']];return np.frombuffer(b,dtype,offset=v.get('byteOffset',0)+a.get('byteOffset',0),count=a['count']*n).reshape(-1,n).astype(float if dtype=='<f4' else int)
 def xyz(v):
  q=v[:,[0,2,1]].copy();q[:,1]*=-1;return q
 return xyz(read('POSITION',3,'<f4')),xyz(read('NORMAL',3,'<f4')),read('indices',1,'<u4').reshape(-1,3)
def fit(y,z,period):
 kn=np.r_[np.repeat(y[0],4),np.arange(.045,.166,.024),np.repeat(y[-1],4)];X=BSpline.design_matrix(y,kn,3).toarray();w=np.empty(len(y));w[1:-1]=(y[2:]-y[:-2])*.5;w[0]=(y[1]-y[0])*.5;w[-1]=(y[-1]-y[-2])*.5;W=np.sqrt(w/w.mean());S=np.stack((np.sin(2*np.pi*y/period),np.cos(2*np.pi*y/period)),1);M=np.c_[X,S];z=np.asarray(z).reshape(len(y),-1)
 a=np.linalg.lstsq(X*W[:,None],z*W[:,None],rcond=None)[0];b=np.linalg.lstsq(M*W[:,None],z*W[:,None],rcond=None)[0];R0=z-X@a;R=z-M@b;s0=np.sum(R0**2*w[:,None],axis=0);s=np.sum(R**2*w[:,None],axis=0);coef=b[-2:];amp=np.linalg.norm(coef,axis=0)
 return {'coherent':float(np.linalg.norm(coef.mean(1)))*255,'median_amp':float(np.median(amp))*255,'median_residual_rms_after':float(np.median(np.sqrt(s/w.sum())))*255,'median_residual_rms_before':float(np.median(np.sqrt(s0/w.sum())))*255,'median_R2':float(np.median(1-s/np.maximum(s0,1e-30))),'coefs':coef}
def mesh_mask(P,F,cam):
 M=np.array(cam['view_matrix']);v=P@M[:3,:3].T+M[:3,3];xy=np.c_[160+v[:,0]*320/cam['ortho_scale'],160-v[:,1]*320/cam['ortho_scale']];mask=np.zeros((320,320),bool)
 for idx in F:
  q=xy[idx];lo=np.maximum(np.ceil(q.min(0)-.5).astype(int),0);hi=np.minimum(np.floor(q.max(0)-.5).astype(int),319)
  if np.any(lo>hi):continue
  a=q[1]-q[0];b=q[2]-q[0];det=a[0]*b[1]-a[1]*b[0]
  if abs(det)<1e-14:continue
  x,y=np.meshgrid(np.arange(lo[0],hi[0]+1)+.5,np.arange(lo[1],hi[1]+1)+.5);px=x-q[0,0];py=y-q[0,1];u=(px*b[1]-py*b[0])/det;w=(a[0]*py-a[1]*px)/det
  mask[lo[1]:hi[1]+1,lo[0]:hi[0]+1]|=(u>=-1e-10)&(w>=-1e-10)&(u+w<=1+1e-10)
 return mask
def central(mask):
 yy,xx=np.where(mask);ymin,ymax=yy.min(),yy.max();m=np.zeros_like(mask)
 for y in range(ymin,ymax+1):
  x=np.where(mask[y])[0]
  if not len(x):continue
  lo,hi=x[0],x[-1];c=(lo+hi)/2;w=(hi-lo+1)*.20;m[y]=mask[y]&(np.arange(mask.shape[1])>=c-w)&(np.arange(mask.shape[1])<=c+w)
 return m,(ymax-np.arange(mask.shape[0]))/(ymax-ymin)
oldP,oldN,F=glb(best/'shoulder.glb');newP,newN,FF=glb(p/'phase.glb');assert np.array_equal(F,FF)
R=118;yo=oldP[:R*160].reshape(R,160,3)[:,:,2].mean(1);yn=newP[:R*160].reshape(R,160,3)[:,:,2].mean(1);assert np.array_equal(yo,yn)
ii=np.where((yo>=.025)&(yo<=.17))[0];y=yo[ii];controls=[];cases=[];Aerr=[];Berr=[];screen={};broad={}
for s in ('+1','-1'):
 A=pix(p/f'A-{s}.png');B=pix(p/f'B-{s}.png');oa=pix(best/f'shoulder-{s}.png');controls.append(bool(np.array_equal(A,oa)));cam=camera['cameras'][str(int(s))]
 for k,t in enumerate((24,30,36)):
  a,aw=calc(A,t);b,bw=calc(B,t);rg=[];rr=[om[name][k] for name in ('reference1','reference2')];wh=[ref['W/H'] for ref in rr];aspect=all(abs(b-x)<=abs(a-x) for x in wh)
  for i,q in enumerate(('0.05','0.1','0.2')):
   for ref in rr:
    v=ref['width_by_H'][q];er0=abs(aw[i]-v);er1=abs(bw[i]-v);ax=abs(om['axial-'+s][k]['width_by_H'][q]-v);rg.append(bool(er1<ax));Aerr.append(er0);Berr.append(er1)
  cases.append(dict(sign=s,threshold=t,old_W_H=a,new_W_H=b,aspect_nonregression=aspect,all_lower_closer=all(rg)))
 # Fixed source track IDs and independent projected positions, actual camera+normal visibility.
 cols=np.arange(32,49) if s=='+1' else np.arange(112,129);idx=(ii[:,None]*160+cols[None,:]);M=np.array(cam['view_matrix']);camera_world=np.array(cam['camera_world']);toward=camera_world[:3,2]
 def tracks(P,N):
  Z=P[idx];n=N[idx];assert np.min(n@toward)>0,'source track surface facing camera';view=Z@M[:3,:3].T+M[:3,3];xy=np.stack((160+view[:,:,0]*320/cam['ortho_scale'],160-view[:,:,1]*320/cam['ortho_scale']),axis=2);assert np.min(xy)>.5 and np.max(xy)<319.5;return xy
 xy0=tracks(oldP,oldN);xy1=tracks(newP,newN);ya=A[...,:3].astype(float)@Yw/255;yb=B[...,:3].astype(float)@Yw/255
 m0=mesh_mask(oldP,F,cam);m1=mesh_mask(newP,F,cam)
 for xy,m in ((xy0,m0),(xy1,m1)):assert np.all(m[np.floor(xy[:,:,1]).astype(int),np.floor(xy[:,:,0]).astype(int)]),'projected valid interior track'
 def im(z,xy):return map_coordinates(z,[xy[:,:,1]-.5,xy[:,:,0]-.5],order=1,mode='nearest')
 a=im(ya,xy0);bs={'B_candidate_projection':im(yb,xy1),'B_fixed_A_projection':im(yb,xy0)};base={str(pm):fit(y,a,pm) for pm in PERIODS};oldamp=base['0.006']['coherent'];assert abs(oldamp-(.6273 if s=='+1' else .6448))<.001,'baseline source track coherence replay'
 scans={}
 for k,z in bs.items():
  q={str(pm):fit(y,z,pm) for pm in PERIODS};amp=q['0.006']['coherent'];rms=q['0.006']['median_residual_rms_after']/base['0.006']['median_residual_rms_after'];ratio=amp/oldamp;alt=max(v['coherent'] for k,v in q.items() if k!='0.006');gates={'coherent_ratio':ratio<=.75,'absolute_code_drop':oldamp-amp>=.15,'no_other_period_transfer':alt<=oldamp,'remainder_RMS':.85<=rms<=1.15};phase=np.einsum('ij,ij->j',base['0.006']['coefs'],q['0.006']['coefs']);phase/=np.linalg.norm(base['0.006']['coefs'],axis=0)*np.linalg.norm(q['0.006']['coefs'],axis=0)
  for v in q.values():v.pop('coefs')
  scans[k]={'periods':q,'coherent_ratio':ratio,'absolute_code_drop':oldamp-amp,'residual_RMS_ratio':rms,'phase_cosine_median':float(np.median(phase)),'gates':gates}
 for v in base.values():v.pop('coefs')
 screen[s]={'baseline_periods':base,'candidate':scans}
 cm,q=central(m0);broad[s]={}
 for lo,hi in ((.12,.24),(.30,.42),(.48,.60),(.70,.80)):
  use=cm&(q[:,None]>=lo)&(q[:,None]<hi);assert np.all(m1[use]);x=float(np.median(ya[use]));z=float(np.median(yb[use]));broad[s][f'{lo}-{hi}']={'A':x,'B':z,'difference':abs(x-z),'pass':abs(x-z)<=1/255}
ras=all(controls) and np.mean(Berr)<=np.mean(Aerr) and all(c['aspect_nonregression'] and c['all_lower_closer'] for c in cases);sc=all(all(t['gates'].values()) for v in screen.values() for t in v['candidate'].values());br=all(t['pass'] for v in broad.values() for t in v.values())
D={'source_sha256':SHA(Path(__file__)),'control_pixels_exact':controls,'lower_error_mean':[float(np.mean(Aerr)),float(np.mean(Berr))],'raster_cases':cases,'old_shape_raster_pass':bool(ras),'screen':screen,'screen_coherent_gates_pass':bool(sc),'broad_band':broad,'broad_band_gate_pass':bool(br),'all_numeric':bool(ras and sc and br),'art':'HOLD pending independent real native320 review; no 640 or integration'}
(p/'evaluation.json').write_text(json.dumps(D,indent=2,allow_nan=False));print(json.dumps(D,indent=2),flush=True)
