from pathlib import Path
import json,hashlib,math
import numpy as np
from PIL import Image
from scipy.ndimage import binary_dilation,binary_erosion,label
ROOT=Path(__file__).resolve().parent;D=json.loads((ROOT/'continuation-evidence.json').read_text());assert D['technical_all_pass'] and len(D['renders'])==4
SHA=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();assert SHA(ROOT/'fields.npz')==D['preserved_fields_sha256'];assert all(SHA(ROOT/r['file'])==r['sha256'] for r in D['renders'])
f=np.load(ROOT/'fields.npz');P0=f['base'];A=f['A'];B=f['B'];F=f['front_faces'];rows,cols=185,321;off=rows*cols;W=.097536;H=.048768
support=np.any((P0[:off,2].astype(float)-B[:off,2].astype(float))[F]>0,axis=1);assert np.array_equal(support,np.any((P0[:off,2].astype(float)-A[:off,2].astype(float))[F]>0,axis=1))
def project(p,side,n):
 spec=D['projection_by_size'][str(n)];offset=(-.024384,.024384)[side];v=np.array(p,dtype=np.float64,copy=True);v[...,0]+=offset;hom=np.concatenate((v,np.ones((*v.shape[:-1],1))),axis=-1);local=hom@np.asarray(spec['inverse_world']).T;lo,hi,bot,top=spec['frame_bounds'];return np.stack(((local[...,0]-lo)/(hi-lo)*(2*n),(1-(local[...,1]-bot)/(top-bot))*n),axis=-1)
def raster(tris,n):
 m=np.zeros((n,2*n),bool)
 for q in tris:
  x0=max(0,math.ceil(q[:,0].min()-.5));x1=min(2*n-1,math.floor(q[:,0].max()-.5));y0=max(0,math.ceil(q[:,1].min()-.5));y1=min(n-1,math.floor(q[:,1].max()-.5))
  if x0>x1 or y0>y1:continue
  yy,xx=np.mgrid[y0:y1+1,x0:x1+1];p=np.stack((xx+.5,yy+.5),axis=-1)
  e=np.roll(q,-1,axis=0)-q;v=p[...,None,:]-q;z=e[:,0]*v[...,1]-e[:,1]*v[...,0]
  m[y0:y1+1,x0:x1+1]|=np.all(z>=-1e-8,axis=-1)|np.all(z<=1e-8,axis=-1)
 return m

def image(name,n):
 a=np.asarray(Image.open(ROOT/f'{name}-{n}.png').convert('RGBA'));assert a.shape==(n,2*n,4);return a

def lu(a):
 b=a[...,:3]/255.;b=np.where(b<=.04045,b/12.92,((b+.055)/1.055)**2.4);return b@np.array([.2126,.7152,.0722])

def norm(P,idx):
 tri=P[F[np.any(F==idx,axis=1)]].astype(float);v=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]).sum(axis=0);return v/np.linalg.norm(v)
E={'source_evidence_sha256':SHA(ROOT/'continuation-evidence.json'),'render_sha256':{r['file']:r['sha256'] for r in D['renders']},'visual_samples':{},'banks':{}}
for n in (48,384):
 aa=image('A',n);bb=image('B',n);delta=np.abs(aa[...,:3].astype('i2')-bb[...,:3].astype('i2')).max(axis=2)
 for side in (0,1):
  xy=project(P0[:off].astype(float),side,n);mask=raster(xy[F[support]],n)
  opaque=(aa[...,3]==255)&(bb[...,3]==255);tile=np.zeros_like(mask);screen_index=D['projection_by_size'][str(n)]['screen_tile_index_for_world_left_right'][side];tile[:,screen_index*n:(screen_index+1)*n]=True
  clean=binary_erosion(opaque&tile,iterations=2)&~binary_dilation(mask,iterations=2)
  assert clean.any() and mask.any();p99=float(np.quantile(delta[clean],.99));T=max(3.,p99);vis=mask&opaque&(delta>T)
  labs,nc=label(vis);cnt=np.bincount(labs.ravel());cnt[0]=0;largest=int(cnt.max());E['visual_samples'][f'{n}/{side}']={'world_side':side,'screen_tile_index':screen_index,'support_pixels':int(mask.sum()),'clean_pixels':int(clean.sum()),'clean_p99_max_delta':p99,'fixed_T':T,'over_T':int(vis.sum()),'largest_4connected':largest,'visibility_gate':largest>=2,'support_MAE_rgb8':float(np.abs(aa[mask,:3].astype('i2')-bb[mask,:3].astype('i2')).mean())}
  if n==384:
   lum=lu(bb)
   for s,col in ((.375,152),(.625,168)):
    values=[];inds=[]
    for row in (86,98):
     idx=row*cols+col;inds.append(idx);q=xy[idx];ix,iy=np.floor(q).astype(int);rs=np.s_[iy-1:iy+2,ix-1:ix+2];assert np.all(mask[rs]&opaque[rs]);values.append(float(lum[rs].mean()))
    N=[norm(B,i) for i in inds];sign=1 if side==0 else -1;L=np.array([0,sign*math.cos(math.radians(40)),math.sin(math.radians(40))]);diff=values[1]-values[0];pred=float(np.dot(N[1]-N[0],L));E['banks'][f'{s}/{side}']={'display_linear_luma_minus_plus':values,'actual_bank_delta':diff,'geometry_normal_light_prediction_delta':pred,'sign_agrees':bool(diff*pred>0)}
for s in (.375,.625):
 k=E['banks'];a=k[f'{s}/0'];b=k[f'{s}/1'];E[f'bank_flip_{s}']=bool(a['actual_bank_delta']*b['actual_bank_delta']<0 and a['geometry_normal_light_prediction_delta']*b['geometry_normal_light_prediction_delta']<0 and a['sign_agrees'] and b['sign_agrees'])
E['macro_geometry_light_visual_gate']=all(E[f'bank_flip_{s}'] for s in (.375,.625));E['native_visibility_gate']=all(E['visual_samples'][f'48/{side}']['visibility_gate'] for side in (0,1))
(ROOT/'readback-evaluation.json').write_text(json.dumps(E,indent=2,allow_nan=False));print(json.dumps(E,indent=2))
