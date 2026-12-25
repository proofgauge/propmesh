"""Independent small CPU photo consistency experiment, NOT a finished mesh.

No external model, relief, texture or surface copied. Poses are provided
from the explicit input scene; pose provenance must be reported separately.
"""
import argparse,json,time
from pathlib import Path
import numpy as np
from scipy.ndimage import map_coordinates, uniform_filter
from PIL import Image
W,H=480,270
N=88
PATCH=7
MAX_COST=.27             # ZNCC >= .73 in two independent source views
MIN_MARGIN=.025          # best cost vs alternative >2 plane indices away
MIN_STD=.018             # avoid textureless patches
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('scene',type=Path,help='camera/point JSON exported from local reconstruction')
parser.add_argument('photos',type=Path,help='local input image directory')
parser.add_argument('output',type=Path,help='new output directory')
args=parser.parse_args()
if args.output.exists(): parser.error('output directory already exists')
SCENE=json.loads(args.scene.read_text())
if not 3<=len(SCENE['cameras'])<=64: parser.error('expected 3–64 local views')
xyz=np.array(SCENE['xyz'],dtype=np.float64)
if xyz.ndim!=2 or xyz.shape[1]!=3 or not 3<=len(xyz)<=500000 or not np.isfinite(xyz).all(): raise ValueError('invalid sparse points')
cams={}
for name,c in SCENE['cameras'].items():
 rel=Path(name);root=args.photos.resolve()
 candidate=(root/rel)
 if rel.is_absolute() or '..' in rel.parts or candidate.is_symlink() or not candidate.is_file() or not candidate.resolve().is_relative_to(root):
  raise ValueError('invalid local photo path')
 if candidate.stat().st_size>25_000_000 or candidate.suffix.lower() not in ('.png','.jpg','.jpeg'):
  raise ValueError('invalid photo type/size')
 r=np.asarray(c['rotation']); t=np.asarray(c['translation'])
 f,cx,cy,k=c['params'];sx=W/c['width'];sy=H/c['height']
 im=np.asarray(Image.open(candidate).convert('RGB').resize((W,H),Image.Resampling.LANCZOS))
 gray=np.dot(im.astype(np.float32)/255,np.array([.2126,.7152,.0722],np.float32))
 cams[name]=(r,t,f*sx,f*sy,cx*sx-.5,cy*sy-.5,k,im,gray)
v,u=np.mgrid[:H,:W].astype(np.float32)
def project(c,p):
 r,t,fx,fy,cx,cy,k,_,_=c
 cam=p@r.T+t
 z=cam[...,2]
 q=cam[...,:2]/np.maximum(z[...,None],1e-9)
 q*=1+k*np.sum(q*q,axis=-1,keepdims=True)
 return q[...,0]*fx+cx,q[...,1]*fy+cy,z
def rays(c):
 r,t,fx,fy,cx,cy,k,_,_=c
 xd=(u-cx)/fx; yd=(v-cy)/fy
 x=xd.copy(); y=yd.copy()
 for _ in range(5):
  m=1+k*(x*x+y*y);x=xd/m;y=yd/m
 return np.stack([x,y,np.ones_like(x)],axis=-1)
def backproject(c,ray,depth):
 return (ray*depth[...,None]-c[1])@c[0]
def mean(a):
 return uniform_filter(a,size=PATCH,mode='nearest')
def patch_cost(ref,rm,rv,src,c,world):
 su,sv,sz=project(c,world)
 valid=(sz>0)&(su>=1)&(sv>=1)&(su<W-2)&(sv<H-2)
 warped=map_coordinates(src,[sv,su],order=1,mode='constant',cval=0,prefilter=False).astype(np.float32)
 wm=mean(warped);wv=np.maximum(mean(warped*warped)-wm*wm,0)
 cov=mean(ref*warped)-rm*wm
 corr=cov/np.sqrt(np.maximum(rv*wv,1e-10))
 good=(mean(valid.astype(np.float32))>.99999)&(rv>MIN_STD**2)&(wv>MIN_STD**2)
 return np.where(good,1-np.clip(corr,-1,1),3).astype(np.float32)
def save_ply(path,points,colors):
 with open(path,'wb') as f:
  f.write(f'ply\nformat binary_little_endian 1.0\nelement vertex {len(points)}\nproperty float x\nproperty float y\nproperty float z\nproperty uchar red\nproperty uchar green\nproperty uchar blue\nend_header\n'.encode())
  a=np.empty(len(points),dtype=[('x','<f4'),('y','<f4'),('z','<f4'),('r','u1'),('g','u1'),('b','u1')])
  for i,key in enumerate('xyz'): a[key]=points[:,i]
  for i,key in enumerate('rgb'): a[key]=colors[:,i]
  f.write(a.tobytes())

t0=time.perf_counter();results={};stats={}
for name,c in sorted(cams.items()):
 r,t,_,_,_,_,_,rgb,ref=c
 pu,pv,pz=project(c,xyz)
 vis=(pz>0)&(pu>=0)&(pu<W)&(pv>=0)&(pv<H)
 znear,zfar=np.quantile(pz[vis],[.015,.985]);znear*=.97;zfar*=1.03
 depths=1/np.linspace(1/znear,1/zfar,N)
 # rank by viewing direction (not a synthetic camera pose); use nearest 3 neighbors.
 neighbors=sorted((n for n in cams if n!=name),key=lambda n: -float(r[2]@cams[n][0][2]))[:3]
 ray=rays(c);rm=mean(ref);rv=np.maximum(mean(ref*ref)-rm*rm,0)
 costs=np.empty((N,H,W),np.float32)
 for i,z in enumerate(depths):
  world=backproject(c,ray,np.full((H,W),z))
  cs=np.stack([patch_cost(ref,rm,rv,cams[n][-1],cams[n],world) for n in neighbors])
  best2=np.partition(cs,1,axis=0)[:2]
  costs[i]=best2.max(axis=0)  # each of the two comparisons must pass
 best=costs.argmin(axis=0);bestcost=costs.min(axis=0)
 alternative=np.full((H,W),3,np.float32)
 for i in range(N):
  alternative=np.minimum(alternative,np.where(np.abs(best-i)>2,costs[i],3))
 confident=(bestcost<=MAX_COST)&(alternative-bestcost>=MIN_MARGIN)&(best>0)&(best<N-1)
 depth=depths[best]
 depth[~confident]=np.nan
 results[name]={'depth':depth,'ray':ray,'depths':depths,'cost':bestcost,'neighbors':neighbors}
 stats[name]={'neighbors':neighbors,'depth_range':[float(znear),float(zfar)],'photo_consistent_pixels':int(confident.sum())}
 print(name,stats[name],flush=True)

allpoints=[];allcolors=[]
out=args.output;out.mkdir(exist_ok=False)
for name,item in sorted(results.items()):
 c=cams[name];d=item['depth'];valid=np.isfinite(d)
 world=backproject(c,item['ray'],np.nan_to_num(d,nan=1.0))
 count=np.zeros((H,W),np.int8)
 for other,b in results.items():
  if other==name:continue
  pu,pv,pz=project(cams[other],world)
  finite=(pz>0)&np.isfinite(pz)&np.isfinite(pu)&np.isfinite(pv)&(pu>=0)&(pv>=0)&(pu<W-1)&(pv<H-1)
  # Invalid or huge projected coordinates are never cast to integer; their
  # sentinel lookups cannot pass the finite mask in the later agreement test.
  xi=np.clip(np.rint(np.where(finite,pu,0.)).astype(np.int32),0,W-1)
  yi=np.clip(np.rint(np.where(finite,pv,0.)).astype(np.int32),0,H-1)
  target=b['depth'][yi,xi]
  # Relative inverse-depth agreement no more than two depth discretization steps.
  band=abs(1/b['depths'][0]-1/b['depths'][1])*2
  target_ray=b['ray'][yi,xi]
  target_world=backproject(cams[other],target_ray,np.nan_to_num(target,nan=1.0))
  ru,rv,rz=project(c,target_world)
  pixel_roundtrip=np.hypot(ru-u,rv-v)
  agree=finite&np.isfinite(target)&(np.abs(1/np.maximum(pz,1e-9)-1/target)<=band)&np.isfinite(rz)&(rz>0)&(pixel_roundtrip<=1.5)
  count+=agree
 verified=valid&(count>=2)
 pts=world[verified];cols=c[-2][verified]
 allpoints.append(pts);allcolors.append(cols)
 stats[name]['three_view_reciprocal_pixels']=int(verified.sum())
 stats[name]['depth_minmax_verified']=[float(np.min(d[verified])),float(np.max(d[verified]))] if verified.any() else []
 # Single reference-view patch only, no interpolation.
 Image.fromarray(np.where(verified[...,None],c[-2],0).astype(np.uint8)).save(out/(name.replace('/','_')+'.verified.png'))
 np.savez_compressed(out/(name.replace('/','_')+'.npz'),depth=d,verified=verified)
p=np.concatenate(allpoints);co=np.concatenate(allcolors)
save_ply(out/'dense-consistent-points.ply',p,co)
report={'device':'CPU','input':'local photographs and supplied poses; provenance documented separately','resolution':[W,H],'planes':N,'patch':PATCH,'cost_max':MAX_COST,'min_margin':MIN_MARGIN,'min_std':MIN_STD,'min_reciprocal_other_views':2,'roundtrip_max_px':1.5,'per_source_max_cost':MAX_COST,'points_with_duplicates':len(p),'views':stats,'elapsed_seconds':time.perf_counter()-t0,'complete_mesh':False,'metric_accuracy':False}
(out/'report.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
print(json.dumps(report,indent=2),flush=True)
