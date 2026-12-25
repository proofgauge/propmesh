"""Fixed read-only BNR1 image/projected directional proxy (not a unique Cycles AOV)."""
from common import *
from PIL import Image
from scipy.ndimage import gaussian_filter,label,distance_transform_edt,map_coordinates
import io,time,sys,importlib.util
source_lock();lock=locks();r=json.loads((OUT/'render-evidence.json').read_text())
require_keys(r,('inputs','source_sha','bounds_frozen_from_base','ortho_scale','renders','all_pass','wall_s','after_locks','loop_source_sha'))
assert r['all_pass'] and r['inputs']==lock==r['after_locks'] and len(r['renders'])==4 and set(r['loop_source_sha'])=={'1','-1'}
for e in r['renders']:assert FILE(OUT/e['file'])==e['sha']
assert r['source_sha']==FILE(OUT/'render.py')
G=glb()
def load_cache(sign):
 path=OUT/f'loop-source-{sign:+d}.npz';assert FILE(path)==r['loop_source_sha'][str(sign)]
 d=np.load(path,allow_pickle=False);D={k:d[k] for k in d.files};rows=[x for x in r['renders'] if x['sign']==sign];assert len(rows)==2
 for e in rows:
  require_keys(e,SCHEMAS['render_row']);assert {k:SHA(v.tobytes()) for k,v in D.items()}==e['geometry_and_graph']['geometry_array_sha'] and e['cache_before']['all_pass'] and e['cache_after']['all_pass'] and e['scene_after_equal']
 L=D['L'].reshape(-1,3);P=D['P'];N=D['N'].reshape(-1,3,3);T=D['T'].reshape(-1,3,3);W=D['W'].reshape(-1,3);UV=D['UV'].reshape(-1,3,2).astype(float);UV[:,:,1]=1-UV[:,:,1]
 return L,P,N,T,W,UV
rgb=np.asarray(Image.open(io.BytesIO(G['imgs']['procedural_clay_normal_ours'])).convert('RGB')).astype(float)/255*2-1
camera=json.loads(CAMERA.read_text());om=json.loads((OLD/'contour-metrics.json').read_text());Yw=np.array([.2126,.7152,.0722])
assert FILE(TIME_HELPER)==TIME_HELPER_SHA;sp=importlib.util.spec_from_file_location('png_time_gate',TIME_HELPER);pm=importlib.util.module_from_spec(sp);sp.loader.exec_module(pm)
def rgba(p):return np.asarray(Image.open(p).convert('RGBA'))
def luma(a):return a[:,:,:3].astype(float)@Yw/255
def largest(a,t):
 x=a.astype(np.int16);lab,_=label((x[:,:,0]-x[:,:,2]>t)&(x[:,:,0]-x[:,:,1]>t*.5));c=np.bincount(lab.ravel());c[0]=0;assert c.max()>0
 return lab==np.argmax(c)
def contour(a,t):
 m=largest(a,t);y,x=np.where(m);H=y.max()-y.min()+1;W=x.max()-x.min()+1
 def row(q):
  v=np.where(m[round(y.max()-q*(H-1))])[0];assert len(v)
  return (v[-1]-v[0]+1)/W
 return W/H,[row(q) for q in (.05,.10,.20)]
def raster(P,L,cam,n=320):
 M=np.asarray(cam['view_matrix']);v=P.astype(float)@M[:3,:3].T+M[:3,3];xy=np.c_[n/2+v[:,0]*n/cam['ortho_scale'],n/2-v[:,1]*n/cam['ortho_scale']]
 z=np.full((n,n),-np.inf);face=np.full((n,n),-1,int);weights=np.zeros((n,n,3))
 Q=xy[L];low=np.maximum(np.ceil(Q.min(1)-.5).astype(int),0);high=np.minimum(np.floor(Q.max(1)-.5).astype(int),n-1)
 for i in np.where(np.all(low<=high,axis=1))[0]:
  q=Q[i];a=q[1]-q[0];b=q[2]-q[0];det=a[0]*b[1]-a[1]*b[0]
  if abs(det)<1e-14:continue
  x0,y0=low[i];x1,y1=high[i];x,y=np.meshgrid(np.arange(x0,x1+1)+.5,np.arange(y0,y1+1)+.5);dx=x-q[0,0];dy=y-q[0,1]
  u=(dx*b[1]-dy*b[0])/det;w=(a[0]*dy-a[1]*dx)/det;bary=np.stack((1-u-w,u,w),axis=-1);dep=bary@v[L[i],2]
  sl=(slice(y0,y1+1),slice(x0,x1+1));use=(bary.min(axis=2)>=-1e-10)&(dep>z[sl])
  z[sl][use]=dep[use];face[sl][use]=i;weights[sl][use]=bary[use]
 return face,weights
def center(mask,frac):
 y,x=np.where(mask);y0,y1=y.min(),y.max();m=np.zeros_like(mask);q=(y1-np.arange(mask.shape[0]))/(y1-y0)
 for j in range(y0,y1+1):
  xx=np.where(mask[j])[0]
  if len(xx):
   cen=(xx[0]+xx[-1])*.5;hw=(xx[-1]-xx[0]+1)*frac*.5;m[j]=mask[j]&(abs(np.arange(mask.shape[1])-cen)<=hw)
 return m,q
def local(z):return gaussian_filter(z,.5)-gaussian_filter(z,4)
def extend(a,mask):
 # Exact nearest visible object value only for undefined projected samples outside geometry; no image synthesis/output.
 ids=distance_transform_edt(~mask,return_distances=False,return_indices=True);return a[tuple(ids)]
def corr(a,b):
 assert len(a)>0 and np.std(a)>0 and np.std(b)>0
 return float(np.corrcoef(a,b)[0,1])
def sign_agree(a,b,top=.3):
 # Fixed highest 30% by absolute predicted signal, stable index ties. No selected actual values.
 k=max(1,int(np.ceil(len(a)*top)));order=np.argsort(-abs(a),kind='stable')[:k];return float(np.mean(np.sign(a[order])==np.sign(b[order])))
def level_map(level):
 x=rgb
 for _ in range(level):x=x.reshape(x.shape[0]//2,2,x.shape[1]//2,2,3).mean((1,3))
 return x
def sample(x,uv):
 h,w=x.shape[:2];u=uv[:,0]*w-.5;v=uv[:,1]*h-.5
 z=np.stack([map_coordinates(x[:,:,i],[v,u],order=1,mode='grid-wrap',prefilter=False) for i in range(3)],axis=1)
 return normalize(z)
def lighting(P,n,key,fill):
 f=np.zeros(len(P))
 for l in (key,fill):
  p=np.array(l['matrix'])[:3,3]-P;dist=np.linalg.norm(p,axis=1)
  f+=l['energy']*np.maximum(np.einsum('ij,ij->i',n,p/dist[:,None]),0)/dist**2
 return f
def proxy(A,B,sign,scene):
 f,w=raster(P,L,camera['cameras'][str(sign)]);mask=f>=0;ix=f[mask];v=w[mask]
 pos=np.einsum('ij,ijk->ik',v,P[L[ix]]);n=normalize(np.einsum('ij,ijk->ik',v,N[ix]));t=normalize(np.einsum('ij,ijk->ik',v,T[ix]));t=normalize(t-n*np.sum(t*n,axis=1,keepdims=True));sg=np.sign(np.einsum('ij,ij->i',v,W[ix]));assert np.all(abs(sg)==1)
 b=normalize(np.cross(n,t))*sg[:,None];uv=np.einsum('ij,ijk->ik',v,UV[ix])
 key,fill=[scene['lights'][k] for k in ('Key','Fill')];base=lighting(pos,n,key,fill)
 yA,yB=luma(A),luma(B);act=local((yB-yA)/np.maximum(gaussian_filter(yA,8),1e-8))
 cm,q=center(mask,.6);use=cm&(q[:,None]>=.22)&(q[:,None]<=.78)&(distance_transform_edt(mask)>12)
 assert use.sum()>100
 def field(x):
  a=np.zeros(mask.shape);a[mask]=x;return extend(a,mask)
 result={}
 for level in (0,1,2):
  nn=sample(level_map(level),uv);na=normalize(nn[:,0,None]*t+nn[:,1,None]*b+nn[:,2,None]*n);nb=normalize(nn[:,0,None]*t-nn[:,1,None]*b+nn[:,2,None]*n)
  a=lighting(pos,na,key,fill);bb=lighting(pos,nb,key,fill);positive=a[a>0];assert len(positive);scale=float(np.median(positive))
  delta=local(field((bb-a)/scale));u=use&(abs(delta)>1e-12)
  va,vb=delta[u],act[u];p=corr(va,vb);sa=sign_agree(va,vb)
  result[str(level)]={'r':p,'top30_sign':sa,'pixels':int(u.sum()),'delta_RMS_proxy':float(np.sqrt(np.mean(va*va))),'delta_RMS_actual':float(np.sqrt(np.mean(vb*vb))),'pred_positive_fraction':float(np.mean(va>0)),'actual_positive_fraction':float(np.mean(vb>0)),'old_direct_increment_corr_old_beauty':corr(local(field((a-base)/scale))[u],local(np.log(np.maximum(yA,1e-5)))[u]),'fixed_direct_increment_corr_new_beauty':corr(local(field((bb-base)/scale))[u],local(np.log(np.maximum(yB,1e-5)))[u]),'gate':p>=.20 and sa>=.60}
 return result,mask
def scaled_stats(a):
 m=largest(a,30);yy,xx=np.where(m);crop=a[yy.min():yy.max()+1,xx.min():xx.max()+1,:3];hh,ww=crop.shape[:2];nw=round(ww*230/hh)
 I=np.asarray(Image.fromarray(crop,'RGB').resize((nw,230),Image.Resampling.LANCZOS));m=largest(I,30);cm,q=center(m,.6);use=cm&(q[:,None]>=.22)&(q[:,None]<=.78)&(distance_transform_edt(m)>12)
 z=np.log(np.maximum(I.astype(float)@Yw/255,1e-5));z=extend(z,m);z=z-gaussian_filter(z,12)
 filt=[gaussian_filter(z,k) for k in (.5,1,2,4,8,16)];v=filt[0]-filt[3];g=v[use];rms=lambda aa:float(np.sqrt(np.mean(aa**2)))
 bands=[rms((a-b)[use]) for a,b in zip(filt[:-1],filt[1:])]
 tails={}
 for sg in (-1,1):
  l,_=label(use&(sg*v>.035));c=np.bincount(l.ravel());c=c[1:];c=c[c>=3]
  tails[str(sg)]=dict(density_per1k=float(len(c)*1000/use.sum()),median_area=float(np.median(c)) if len(c) else None,count=len(c))
 tiles=[]
 for y in range(0,230-23,24):
  for x in range(0,nw-23,24):
   U=use[y:y+24,x:x+24]
   if U.mean()>=.9:tiles.append(rms(v[y:y+24,x:x+24][U]))
 return dict(height_px=230,width_px=nw,pixels=int(use.sum()),local_RMS=rms(g),bands=bands,tail_percentiles=np.percentile(g,[1,5,50,95,99]).tolist(),components=tails,tile_count=len(tiles),tile_Q90_Q10=float(np.percentile(tiles,90)/np.percentile(tiles,10)) if len(tiles)>1 else None)
allcase=[];Aerr=[];Berr=[];R={}
for sign in (1,-1):
 L,P,N,T,W,UV=load_cache(sign)
 s=f'{sign:+d}';A=rgba(OUT/f'A-{s}.png');B=rgba(OUT/f'B-{s}.png');old=rgba(BEST/f'shoulder-{s}.png');assert np.array_equal(A,old)
 same,actual_time,old_time=pm.exact((OUT/f'A-{s}.png').read_bytes(),(BEST/f'shoulder-{s}.png').read_bytes());entry=next(e for e in r['renders'] if e['sign']==sign and e['variant']=='A')
 assert same and entry['baseline_non_time_IDAT_exact'] and entry['baseline_timing_values']=={'actual':actual_time,'old':old_time,'helper_sha':TIME_HELPER_SHA}
 for k,t in enumerate((24,30,36)):
  a,aw=contour(A,t);b,bw=contour(B,t);rg=[]
  refs=[om[name][k] for name in ('reference1','reference2')];aspect=all(abs(b-x['W/H'])<=abs(a-x['W/H']) for x in refs)
  for i,q in enumerate(('0.05','0.1','0.2')):
   for ref in refs:
    v=ref['width_by_H'][q];er0=abs(aw[i]-v);er1=abs(bw[i]-v);ax=abs(om['axial-'+s][k]['width_by_H'][q]-v);rg.append(er1<ax);Aerr.append(er0);Berr.append(er1)
  allcase.append(dict(sign=sign,threshold=t,A_aspect=a,B_aspect=b,aspect_nonregression=aspect,lower_closer=sum(rg),all_lower_closer=all(rg)))
 scene=next(e['scene'] for e in r['renders'] if e['sign']==sign and e['variant']=='A');pr,mask=proxy(A,B,sign,scene);cm,q=center(mask,.4);yA,yB=luma(A),luma(B);broad={}
 for lo,hi in ((.12,.24),(.30,.42),(.48,.60),(.70,.80)):
  use=cm&(q[:,None]>=lo)&(q[:,None]<hi);a=float(np.median(yA[use]));b=float(np.median(yB[use]));broad[f'{lo}-{hi}']={'A':a,'B':b,'abs':abs(a-b),'gate':abs(a-b)<=1/255}
 sa,sb=scaled_stats(A),scaled_stats(B);ratio=sb['local_RMS']/sa['local_RMS'];bands=np.array(sb['bands'])/sa['bands'];guard=.95<=ratio<=1.25 and bool(np.all((bands[3:]>=.85)&(bands[3:]<=1.15)))
 R[s]={'control_decoded_exact':True,'proxy_levels':pr,'broad':broad,'stats_A':sa,'stats_B':sb,'local_ratio':ratio,'bands_ratio':bands.tolist(),'local_gate':guard,'rgb_diff_RMS':float(np.sqrt(np.mean(((B[:,:,:3].astype(float)-A[:,:,:3])/255)**2))),'source_visible_pixels':int(mask.sum())}
gates={'shape_raster':bool(np.mean(Berr)<=np.mean(Aerr) and all(x['aspect_nonregression'] and x['all_lower_closer'] for x in allcase)),'directional_level1':all(v['proxy_levels']['1']['gate'] for v in R.values()),'broad':all(z['gate'] for v in R.values() for z in v['broad'].values()),'local':all(v['local_gate'] for v in R.values()),'source_exact':locks()==lock}
rep=dict(views=R,raster_cases=allcase,lower_mean_A_B=[float(np.mean(Aerr)),float(np.mean(Berr))],gates=gates,all_numeric=all(gates.values()),art='HOLD pending independent full native actual image review; no GLB export or 640')
require_keys(rep,SCHEMAS['evaluation']);[require_keys(v,SCHEMAS['view']) for v in R.values()];put('evaluation.json',rep);print(json.dumps(rep,indent=2,allow_nan=False),flush=True)
