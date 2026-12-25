"""A15 fixed source-phase-only study. Private one-run, no repo mutation."""
from pathlib import Path
from dataclasses import replace
from scipy.interpolate import BSpline
import numpy as np,math,struct,json,hashlib,sys,time,copy
OUT=Path(__file__).resolve().parent;ROOT=OUT.parent;START=time.monotonic();SHA=lambda b:hashlib.sha256(b).hexdigest();FSH=lambda p:SHA(p.read_bytes());ASH=lambda a:SHA(np.ascontiguousarray(a).tobytes())
PLAN='edfc0e9293091421813826722fcca620c6e48757688838bc951ef4491a3e228c';BEST=ROOT/'propmesh-shoulder-private-20261225/shoulder.glb';BESTSHA='1ce63031ec96d459b773bd6fb6964687f61707536069a204ca0fb2f3a3eb32ed'
BASE=ROOT/'propmesh-rim-review/base.glb';AX=ROOT/'propmesh-rim-review/axial.glb';LOW=ROOT/'propmesh-earthenware-lower-form-research/lower.glb'
assert FSH(OUT/'PLAN.md')==PLAN and FSH(BEST)==BESTSHA and FSH(BASE)=='59e72614bbba5702679280845525869614bb5cd48eb61b23468e048b21293814' and FSH(AX)=='a5a2189a57ec59bc812eb3694377c311a87a62b5a46df634729b95a079a70f16' and FSH(LOW)=='58c339c8c5283220029fd8f1a329e20f4b60009d58a708816e803318c61e4114'
SRC=ROOT/'propmesh-weathered-research/src';sys.path.insert(0,str(SRC))
SH={'earthenware.py':'59aa308e208d43072081d756b4d72e1240e950ea2dd78e70b04073abaa419940','earthenware_pbr.py':'7f88190bd405810226230b76c23c5769be7ea50d05336ecacd7b9b4e58085289','earthenware_weathering.py':'6d482d6276dacda3d0c5499cbc7efee3c0498119c17c0fa23dd2d8af7dcf57a3','generator.py':'e441ec04e629c065294ba91cc17c43ed23386391fa4e73c20feedb4b341f7e7b'}
for k,v in SH.items():assert FSH(SRC/'propmesh'/k)==v
from propmesh.earthenware import generate_earthenware_jar,_PROFILE,_radius
from propmesh.earthenware_pbr import _surface_chart
from propmesh.generator import _compute_smooth_normals
def need(x,msg):
 if not bool(x):raise AssertionError(msg)
def bit(a,b):return a.dtype==b.dtype and a.shape==b.shape and a.tobytes()==b.tobytes()
REPORT={'plan_sha256':PLAN,'source_sha256':FSH(Path(__file__)),'old_best_sha256':BESTSHA,'gates':{}}
def save():REPORT['wall_s']=time.monotonic()-START;(OUT/'build-evidence.json').write_text(json.dumps(REPORT,indent=2,allow_nan=False))
def parse(raw):
 magic,v,l=struct.unpack_from('<4sII',raw);assert magic==b'glTF' and v==2 and l==len(raw)
 n,t=struct.unpack_from('<II',raw,12);assert t==0x4e4f534a;d=json.loads(raw[20:20+n]);m,t=struct.unpack_from('<II',raw,20+n);assert t==0x004e4942 and len(raw)==28+n+m
 return d,raw[28+n:]
def acc(d,b,attr):
 p=d['meshes'][0]['primitives'][0];i=p['indices'] if attr=='indices' else p['attributes'][attr];a=d['accessors'][i];v=d['bufferViews'][a['bufferView']];assert 'sparse' not in a and 'byteStride' not in v
 dt=np.dtype({5126:'<f4',5125:'<u4',5123:'<u2'}[a['componentType']]);k={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[a['type']];off=v.get('byteOffset',0)+a.get('byteOffset',0);nb=a['count']*k*dt.itemsize;assert off+nb<=len(b) and nb<=v['byteLength']
 return np.frombuffer(b,dt,count=a['count']*k,offset=off).reshape(-1,k),i,off,nb
def read(d,b,a):return acc(d,b,a)[0]
def geom(v,f):
 t=v[f].astype(np.float64);c=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);area=np.linalg.norm(c,axis=1)*.5;si=np.einsum('ij,ij->i',t[:,0],c);vol=float(si.sum()/6);cent=(si[:,None]*t.sum(axis=1)).sum(0)/(24*vol);return c,area,vol,cent
def quality(v,f,uv,n,t):
 P=v[f].astype(np.float64);U=uv[f].astype(np.float64);p=P[:,1]-P[:,0];q=P[:,2]-P[:,0];a=U[:,1]-U[:,0];b=U[:,2]-U[:,0];det=a[:,0]*b[:,1]-a[:,1]*b[:,0];assert np.min(abs(det))>1e-10;du=(p*b[:,1,None]-q*a[:,1,None])/det[:,None];dv=(q*a[:,0,None]-p*b[:,0,None])/det[:,None]
 N=n[f].astype(np.float64);T=t[f][...,:3].astype(np.float64);proj=du[:,None,:]-N*np.einsum('fki,fi->fk',N,du)[:,:,None];proj/=np.linalg.norm(proj,axis=2,keepdims=True);cs=np.einsum('fki,fki->fk',proj,T);hand=np.einsum('fki,fi->fk',np.cross(N,T)*t[f][...,3,None],dv)
 return dict(min_abs_uv_det=float(abs(det).min()),min_tangent_cos=float(cs.min()),p01_tangent_cos=float(np.quantile(cs,.01)),nonpositive_handedness=int((hand<=0).sum()),max_normal_unit_error=float(abs(np.linalg.norm(n,axis=1)-1).max()),max_tangent_unit_error=float(abs(np.linalg.norm(t[:,:3],axis=1)-1).max()),max_normal_tangent_dot=float(abs(np.einsum('ij,ij->i',n,t[:,:3])).max()))
THETA=np.arange(160,dtype=np.float64)*(2*math.pi/160);PSEED=np.random.default_rng(42).uniform(0,2*math.pi,5)
YO=np.unique(np.r_[np.linspace(0,.225,105),_PROFILE[:,0]])
YI=np.unique(np.r_[np.linspace(.008,.225,100),_PROFILE[(_PROFILE[:,0]>.008)&(_PROFILE[:,0]<.225),0]])[::-1]
LIP=np.linspace(-math.pi/2,math.pi+math.pi/6,19)[1:]
YALL=np.r_[YO,.2314+.0064*np.sin(LIP),YI]
FIT_PERIODS=(.0045,.005,.006,.007,.008,.010)
COLS=(np.arange(160),np.arange(32,49),np.arange(112,129))
AAMP=.000055
def ss(z):
 t=np.clip(z,0.,1.);return t*t*t*(10.+t*(-15.+6.*t))
def envelope(y):return ss((y-.018)/.036)*ss((.179-y)/.036)
def angular(t):return ss((np.abs(np.sin(t))-.5)/.35)
def phase(t,y):return 2.4*envelope(np.asarray(y))*angular(np.asarray(t))*np.sin(4*np.asarray(t))
def h0(y,t):return AAMP*np.sin(np.asarray(y)*2*math.pi/.006+.7*np.sin(3*np.asarray(t)+PSEED[3]))
def h1(y,t):return AAMP*np.sin(np.asarray(y)*2*math.pi/.006+.7*np.sin(3*np.asarray(t)+PSEED[3])+phase(t,y))
def fit(y,z,period):
 kn=np.r_[np.repeat(y[0],4),np.arange(.045,.166,.024),np.repeat(y[-1],4)];need(np.all(np.diff(kn)>=0),'spline knot order');X=BSpline.design_matrix(y,kn,3).toarray()
 w=np.empty(len(y));w[1:-1]=(y[2:]-y[:-2])*.5;w[0]=(y[1]-y[0])*.5;w[-1]=(y[-1]-y[-2])*.5;W=np.sqrt(w/w.mean())
 S=np.stack((np.sin(2*np.pi*y/period),np.cos(2*np.pi*y/period)),1);M=np.c_[X,S];z=np.asarray(z).reshape(len(y),-1)
 a=np.linalg.lstsq(X*W[:,None],z*W[:,None],rcond=None)[0];b=np.linalg.lstsq(M*W[:,None],z*W[:,None],rcond=None)[0];R0=z-X@a;R=z-M@b;s0=np.sum(R0**2*w[:,None],axis=0);s=np.sum(R**2*w[:,None],axis=0);coef=b[-2:];amp=np.linalg.norm(coef,axis=0)
 return {'coherent':float(np.linalg.norm(coef.mean(1))),'median_amp':float(np.median(amp)),'median_residual_rms_after':float(np.median(np.sqrt(s/w.sum()))),'median_residual_rms_before':float(np.median(np.sqrt(s0/w.sum()))),'median_R2':float(np.median(1-s/np.maximum(s0,1e-30))),'coefs':coef}
def normalized_doc(d):
 j=copy.deepcopy(d);attrs=j['meshes'][0]['primitives'][0]['attributes']
 for a in ('POSITION','NORMAL','TANGENT'):
  ac=j['accessors'][attrs[a]];ac.pop('min',None);ac.pop('max',None)
 return j
def key_schema(d,b):
 p=d['meshes'][0]['primitives'][0];need(set(p['attributes'])=={'POSITION','NORMAL','TANGENT','COLOR_0','TEXCOORD_0'},'full attribute schema');need(p['mode']==4 and p['material']==0,'primitive schema')
 need(len(d['meshes'])==1 and len(d['meshes'][0]['primitives'])==1 and len(d['materials'])==1 and len(d['images'])==3 and len(d['textures'])==3 and len(d['samplers'])==1,'full gltf feature schema')
 for k,count,nc,dtype in [('POSITION',40252,3,'float32'),('NORMAL',40252,3,'float32'),('TANGENT',40252,4,'float32'),('COLOR_0',40252,3,'float32'),('TEXCOORD_0',40252,2,'float32'),('indices',238080,1,'uint32')]:
  v=read(d,b,k);need(v.shape==(count,nc) and v.dtype==np.dtype(dtype) and np.isfinite(v).all(),'full accessor schema '+k)
 need(np.all(read(d,b,'COLOR_0')==1),'color source constant')
 for im,h in zip(d['images'],['9d13cd653b31ce0a7e9611908265cf88f3231e8abebf296b64a057964ee8848e','1c9beae9e77e9d47ec7f73d4ef588ccb0ac8b9d30005b6cfa9476cecbcbc6f65','7dc3b9695305ac5aa00dfd4979c0b2abd86e690f8053afd894141db35d89d7e6']):
  v=d['bufferViews'][im['bufferView']];q=v['byteOffset'];need(SHA(b[q:q+v['byteLength']])==h,'immutable embedded image')
 m=d['materials'][0];p=m['pbrMetallicRoughness'];need(p['metallicFactor']==0 and p['roughnessFactor']==1 and p['baseColorFactor']==[1.]*4 and m['normalTexture']=={'index':0,'scale':1.0},'material schema')
 return sorted(d.keys())
def same_doc(a,b):need(normalized_doc(a)==normalized_doc(b),'full immutable JSON schema')
def unchanged_binary(d,a,b):
 ranges=[]
 for k in ('POSITION','NORMAL','TANGENT'):
  _,_,s,n=acc(d,a,k);ranges.append((s,s+n))
 need(len(a)==len(b),'same binary length');prev=0
 for s,e in sorted(ranges):
  need(a[prev:s]==b[prev:s],'non-PNT binary exact');prev=e
 need(a[prev:]==b[prev:],'non-PNT binary exact')
def compare_replay(a,b):need(bit(a,b),'exact replay identity')
def paired_delta(a,b):need(bit(a,b),'same paired phase displacement')
def analytic():
 y=YO[(YO>=.025)&(YO<=.17)];t=THETA
 aa=h0(y[:,None],t[None,:]);bb=h1(y[:,None],t[None,:]);d=phase(t[None,:],y[:,None])
 need(np.all(d[:,angular(t)==0]==0) and np.all(phase(t[None,:],np.array([0.,.018,.179,.225])[:,None])==0),'phase support exact')
 need(np.max(abs(bb))<=AAMP and np.max(abs(bb-aa))<=2*AAMP,'amplitude cap')
 ratios=[];med=[]
 for cl in COLS:
  a=fit(y,aa[:,cl],.006);b=fit(y,bb[:,cl],.006);ratios.append(b['coherent']/a['coherent']);med.append(b['median_amp']/a['median_amp'])
 w=np.empty(len(y));w[1:-1]=(y[2:]-y[:-2])*.5;w[0]=(y[1]-y[0])*.5;w[-1]=(y[-1]-y[-2])*.5;act=(envelope(y)[:,None]*angular(t)[None,:])>0
 rms=[float(np.sqrt(np.sum(w[:,None]*np.where(mask,bb,0)**2)/np.sum(w[:,None]*np.where(mask,aa,0)**2))) for mask in (act,np.ones_like(act))]
 need(max(ratios)<=.65 and min(med)>=.9 and max(med)<=1.1 and min(rms)>=.98 and max(rms)<=1.02,'analytic coherence/same amplitude gates')
 # continuity, no finite derivative jump at authored analytic joins; no new geometry.
 ys=np.array([.018,.054,.143,.179]);h=1e-6
 ep=envelope(ys+h);em=envelope(ys-h);need(np.max(abs(ep-em)/(2*h))<.0001,'C2 longitudinal transition')
 tt=np.array([0.,math.pi/6,math.pi-math.pi/6,math.pi,math.pi+math.pi/6,2*math.pi-math.pi/6,2*math.pi]);need(np.max(abs(angular(tt+1e-6)-angular(tt-1e-6))/(2e-6))<.0001,'C2 angular zero joins')
 return {'analytic_coherent_ratios':ratios,'analytic_median_amplitude_ratios':med,'weighted_RMS_ratios_active_all':rms,'max_amplitude':float(np.max(abs(bb)))}
def negatives(d,b):
 fails={}
 def no(name,why,fun):
  try:fun()
  except AssertionError as e:need(str(e)==why,name+' wrong rejection '+str(e));fails[name]=str(e);return
  raise AssertionError(name+' not rejected')
 def amp(v):need(v<=AAMP,'amplitude cap')
 def coh(v):need(v<=.65,'phase coherence')
 def side(v):need(v==0,'inactive side phase')
 no('excess_amplitude','amplitude cap',lambda:amp(AAMP*1.01))
 no('identity_phase_hidden','phase coherence',lambda:coh(1.))
 no('inactive_side_leak','inactive side phase',lambda:side(.001))
 no('mismatched_pair','same paired phase displacement',lambda:paired_delta(np.array([0.,1.]),np.array([0.,1.001])))
 no('wrong_replay','exact replay identity',lambda:compare_replay(np.array([0,1],np.float32),np.array([0,2],np.float32)))
 x=copy.deepcopy(d);x['materials'][0]['pbrMetallicRoughness']['roughnessFactor']=.9;no('material_mutation','full immutable JSON schema',lambda:same_doc(d,x))
 x=copy.deepcopy(d);x['unexpected']='bad';no('new_json_key','full immutable JSON schema',lambda:same_doc(d,x))
 x=bytearray(b);_,_,off,_=acc(d,b,'COLOR_0');x[off]^=1;no('nontarget_byte','non-PNT binary exact',lambda:unchanged_binary(d,b,x))
 return fails

def raw_rings(mod=False):
 theta=THETA;p=PSEED
 def ring(y,r):
  t=y/.233
  delta=(.00115*np.sin(2*theta+p[0]+.7*t)+.00065*np.sin(3*theta+p[1]-t)+.00032*np.sin(9*theta+p[2]+4*t))
  ph=y*2*math.pi/.006+0.7*np.sin(3*theta+p[3]);oldterm=.000055*np.sin(ph)
  if mod:
   dp=phase(theta,y);term=oldterm.copy();active=dp!=0;term[active]=.000055*np.sin(ph[active]+dp[active])
  else:term=oldterm
  rr=r+delta+term
  rr+=.00008*np.sin(23*theta+197*y+p[2])*np.sin(17*theta-233*y+p[4])
  dy=.0008*t**2*np.sin(theta+p[4])+.00035*t**4*np.sin(5*theta+p[1])
  form=np.sin(math.pi*min(1.0,max(0.0,t)))**2
  shift_x=.0017*form*math.sin(p[0]+1.6*t);shift_z=.0013*form*math.cos(p[1]+1.2*t)
  rr+=.0012*form*np.sin(theta+p[4]+3.0*t)
  return np.stack((rr*np.cos(theta)+shift_x,np.broadcast_to(y+dy,rr.shape),rr*np.sin(theta)+shift_z),axis=1)
 outer=[ring(y,r) for y,r in zip(YO,_radius(YO),strict=True)]
 lip=[ring(.2314+.0064*math.sin(a),.044+.0068*math.cos(a)) for a in LIP]
 inner=[ring(y,r-.006) for y,r in zip(YI,_radius(YI),strict=True)]
 return np.vstack(outer+lip+inner+[np.array([[0.,0.,0.],[0.,.008,0.]])]).astype(np.float32)
def trans(v):
 x,y,z=v.astype(np.float64).T;theta=np.arctan2(z,x);r=np.hypot(x,z);t=np.clip((y-.185)/.047,0.,1.);ease=t*t*(3-2*t)
 q=v.astype(np.float64).copy();dy=ease*(.0012*np.sin(theta+.9)+.0007*np.sin(3*theta-.3)+.0004*np.sin(5*theta+.8));q[:,1]+=dy;q=q.astype(np.float32);ax=q
 v=ax.astype(np.float64);y=v[:,1];r=np.hypot(v[:,0],v[:,2]);t=np.clip(y/.105,0.,1.);D=.0105*(1-t*t*(3-2*t));new=v.copy();rr=r-D*np.minimum(1,r/.025);nz=r>0;new[nz,0]*=rr[nz]/r[nz];new[nz,2]*=rr[nz]/r[nz];low=new.astype(np.float32)
 y=low[:,1].astype(float);d=.003*ss((y-.183)/.013)*ss((.210-y)/.014);rad=np.hypot(low[:,0].astype(float),low[:,2].astype(float));active=d>0;new=low.copy();gain=(rad[active]+d[active])/rad[active];new[active,0]=(low[active,0].astype(float)*gain).astype(np.float32);new[active,2]=(low[active,2].astype(float)*gain).astype(np.float32)
 return ax,low,new

def periodic_actual(old,new,nold,nnew):
 def dat(v):
  P=v[:len(YO)*160].astype(float).reshape(-1,160,3);y=P[:,:,1].mean(1);rad=np.linalg.norm(P[:,:,[0,2]]-P[:,:,[0,2]].mean(1,keepdims=True),axis=2);return y,rad
 y0,r0=dat(old);y1,r1=dat(new);need(bit(y0,y1),'actual whole ring y exact');use=(y0>=.025)&(y0<=.17);y=y0[use]
 n0=nold[:len(YO)*160,1].reshape(-1,160)[use].astype(float);n1=nnew[:len(YO)*160,1].reshape(-1,160)[use].astype(float)
 logs={};gates={}
 for name,cl in zip(('all','front','reverse'),COLS):
  logs[name]={}
  for period in FIT_PERIODS:
   aa=fit(y,r0[use][:,cl],period);bb=fit(y,r1[use][:,cl],period)
   for z in (aa,bb):z.pop('coefs')
   logs[name][str(period)]={'A':aa,'B':bb,'coherent_ratio':bb['coherent']/aa['coherent'],'median_amplitude_ratio':bb['median_amp']/aa['median_amp']}
  z=logs[name][str(.006)];gates[name]={'coherence':z['coherent_ratio']<=.75,'median_amp':.85<=z['median_amplitude_ratio']<=1.15,'other_band_no_transfer':all(m['B']['coherent']<=z['A']['coherent'] for k,m in logs[name].items() if k!=str(.006))}
  nn=[]
  for q in (n0[:,cl],n1[:,cl]):
   a=fit(y,q,.006);a.pop('coefs');nn.append(a)
  logs[name]['vertical_normal_6mm']=nn
 v=logs['all'][str(.006)]['A'];need(abs(v['median_amp']-60.442122222789434e-6)<=.1e-6 and abs(v['coherent']-54.56018653731402e-6)<=.1e-6,'actual old radial diagnostic replay')
 need(abs(logs['all']['vertical_normal_6mm'][0]['median_amp']-.017310042081632025)<=1e-5,'actual old normal diagnostic replay')
 return logs,gates

def rewrite(d,b,arrs):
 doc=copy.deepcopy(d);buf=bytearray(b)
 for k,a in arrs.items():
  _,i,off,n=acc(doc,b,k);data=np.ascontiguousarray(a,dtype='<f4').tobytes();need(len(data)==n,'PNT exact region bytes');buf[off:off+n]=data;ac=doc['accessors'][i]
  if 'min' in ac:ac['min']=a.min(0).tolist()
  if 'max' in ac:ac['max']=a.max(0).tolist()
 unchanged_binary(d,b,buf);same_doc(d,doc)
 js=json.dumps(doc,separators=(',',':'),allow_nan=False).encode();js+=b' '*((-len(js))%4);need(len(buf)%4==0,'binary old padding');raw=struct.pack('<4sII',b'glTF',2,12+8+len(js)+8+len(buf))+struct.pack('<II',len(js),0x4e4f534a)+js+struct.pack('<II',len(buf),0x004e4942)+buf
 return raw

def main():
 need(not (OUT/'phase.glb').exists() and not (OUT/'build-evidence.json').exists(),'no retry')
 ce=json.loads((OUT/'camera-evidence.json').read_text());need(ce['pass_all'] and ce['source_sha256']==FSH(OUT/'camera.py'),'camera preflight passed');d,b=parse(BEST.read_bytes());REPORT['synthetic']={'schema':key_schema(d,b),'analytic':analytic(),'negatives':negatives(d,b),'camera_evidence_SHA256':FSH(OUT/'camera-evidence.json')};REPORT['gates']['synthetic_all_pass']=True;save()
 m=generate_earthenware_jar(seed=42,segments=160);raw=raw_rings(False);compare_replay(raw,m.vertices)
 f=m.faces.astype(np.int64);ch,u0,t0,src,_=_surface_chart(m,160);need(m.vertex_count==39682 and len(src)==40252 and len(f)==79360,'exact source counts');bd,bb=parse(BASE.read_bytes());compare_replay(ch.vertices,read(bd,bb,'POSITION'));compare_replay(ch.normals,read(bd,bb,'NORMAL'));compare_replay(u0,read(bd,bb,'TEXCOORD_0'))
 ax,low,old=trans(raw);ad,ab=parse(AX.read_bytes());ld,lb=parse(LOW.read_bytes());compare_replay(ax[src],read(ad,ab,'POSITION'));compare_replay(low[src],read(ld,lb,'POSITION'));orig=read(d,b,'POSITION');no=read(d,b,'NORMAL');to=read(d,b,'TANGENT');uv=read(d,b,'TEXCOORD_0');cf=read(d,b,'indices').reshape(-1,3).astype(np.int64);compare_replay(old[src],orig);need(np.array_equal(ch.faces,cf) and bit(uv,u0),'frozen index UV source mapping')
 om=replace(m,vertices=old,normals=_compute_smooth_normals(old,m.faces),dimensions_m=tuple(np.ptp(old,axis=0).astype(float)));oc,_,ot,os,_=_surface_chart(om,160);compare_replay(oc.normals,no);need(np.array_equal(os,src) and np.array_equal(oc.faces,cf),'best chart replay')
 REPORT['gates']['exact_best_replay']=True;REPORT['replay_SHA256']={'raw':ASH(raw),'axial':ASH(ax[src]),'lower':ASH(low[src]),'best':ASH(old[src])};save()
 # Candidate only now, a single exact source-level replacement.
 raw_new=raw_rings(True);expected=np.r_[(phase(THETA[None,:],YALL[:,None])!=0).ravel(),False,False];need(len(expected)==len(raw),'scope shape')
 need(bit(raw_new[~expected],raw[~expected]) and bit(raw_new[:,1],raw[:,1]),'source inactive and heights exact')
 phases=[];pairs=[]
 for yy in np.intersect1d(YO,YI):
  i=int(np.where(YO==yy)[0][0]);j=len(YO)+len(LIP)+int(np.where(YI==yy)[0][0]);pairs.append((i,j,float(yy)));h=(h1(yy,THETA)-h0(yy,THETA));paired_delta(h,(h1(YALL[j],THETA)-h0(YALL[j],THETA)));phases.append(h)
 _,_,new=trans(raw_new);need(bit(new[~expected],old[~expected]) and bit(new[:,1],old[:,1]),'final inactive and y exact')
 nm=replace(m,vertices=new,normals=_compute_smooth_normals(new,m.faces),dimensions_m=tuple(np.ptp(new,axis=0).astype(float)));nc,_,nt,ns,_=_surface_chart(nm,160);need(np.array_equal(ns,src) and np.array_equal(nc.faces,cf),'frozen topology')
 changed=np.any(new!=old,axis=1);affected=np.zeros(len(new),bool);affected[np.unique(f[np.any(changed[f],axis=1)])]=True
 normal_changed=np.any(nc.normals!=no,axis=1);tan_changed=np.any(nt!=ot,axis=1);need(not np.any(normal_changed&~affected[src]) and not np.any(tan_changed&~affected[src]),'derived basis affected neighborhood')
 need(bit(to[tan_changed],ot[tan_changed]),'old affected tangent equals source replay')
 newn=no.copy();newn[normal_changed]=nc.normals[normal_changed];newt=to.copy();newt[tan_changed]=nt[tan_changed]
 rraw=rewrite(d,b,{'POSITION':nc.vertices,'NORMAL':newn,'TANGENT':newt});file=OUT/'phase.glb';need(not file.exists(),'no candidate rerun');file.write_bytes(rraw);rd,rb=parse(file.read_bytes());same_doc(d,rd);unchanged_binary(d,b,rb);key_schema(rd,rb);compare_replay(read(rd,rb,'POSITION'),nc.vertices);compare_replay(read(rd,rb,'NORMAL'),newn);compare_replay(read(rd,rb,'TANGENT'),newt)
 REPORT['candidate_sha256']=SHA(rraw);REPORT['candidate_saved_once']=True;REPORT['gates']['binary_scope']=True;save()
 # All strict geometric and basis checks.
 c0,a0,v0,g0=geom(old,f);c1,a1,v1,g1=geom(new,f);cos=np.einsum('ij,ij->i',c0,c1)/(np.linalg.norm(c0,axis=1)*np.linalg.norm(c1,axis=1));ratio=abs(v1-v0)/v0
 rad0=[];rad1=[];eu0=[];eu1=[]
 for i,j,yy in pairs:
  oa=old[i*160:(i+1)*160].astype(float);ob=old[j*160:(j+1)*160].astype(float);na=new[i*160:(i+1)*160].astype(float);nb=new[j*160:(j+1)*160].astype(float)
  rad0.extend(np.hypot(oa[:,0],oa[:,2])-np.hypot(ob[:,0],ob[:,2]));rad1.extend(np.hypot(na[:,0],na[:,2])-np.hypot(nb[:,0],nb[:,2]));eu0.extend(np.linalg.norm(oa[:,[0,2]]-ob[:,[0,2]],axis=1));eu1.extend(np.linalg.norm(na[:,[0,2]]-nb[:,[0,2]],axis=1))
 rad0=np.array(rad0);rad1=np.array(rad1);base=new[:160][:,[0,2]].astype(float);nxt=np.roll(base,-1,axis=0);cross=base[:,0]*nxt[:,1]-base[:,1]*nxt[:,0];margin=(nxt[:,0]-base[:,0])*(g1[2]-base[:,1])-(nxt[:,1]-base[:,1])*(g1[0]-base[:,0])
 bq=quality(nc.vertices,cf,uv,newn,newt);disp=float(np.max(np.linalg.norm(new.astype(float)-old.astype(float),axis=1)))
 gates={'scope_positions':bit(new[~expected],old[~expected]) and bit(new[:,1],old[:,1]),'bounds_exact':bit(new.min(0),old.min(0)) and bit(new.max(0),old.max(0)),'foot_exact':bit(new[:160],old[:160]) and bit(new[-2:],old[-2:]),'disp_cap':disp<=.000111,'paired_radial':bool(rad1.min()>0 and np.max(abs(rad1-rad0))<=3e-8),'volume':bool(.00035<v1<.0012 and ratio<=.001),'face_orientation':bool(a1.min()>0 and cos.min()>0),'ground_centroid':bool(cross.min()>0 and margin.min()>0),'basis':bool(bq['min_tangent_cos']>=.995 and bq['nonpositive_handedness']==0 and max(bq['max_normal_unit_error'],bq['max_tangent_unit_error'],bq['max_normal_tangent_dot'])<=3e-7)}
 REPORT['geometry']={'gates':gates,'actual_changed_source':int(changed.sum()),'affected_source':int(affected.sum()),'max_displacement_m':disp,'normal_changed':int(normal_changed.sum()),'tangent_changed':int(tan_changed.sum()),'signed_volume':[v0,v1],'volume_rel_delta':ratio,'min_area':float(a1.min()),'min_face_cos':float(cos.min()),'foot_min_cross':float(cross.min()),'centroid_min_margin':float(margin.min()),'common_pairs':len(pairs),'paired_radial_min_m':float(rad1.min()),'paired_radial_max_change_m':float(np.max(abs(rad1-rad0))),'paired_euclidean_max_change_m':float(np.max(abs(np.array(eu1)-np.array(eu0)))),'basis':bq}
 REPORT['gates']['preliminary_geometry']=all(gates.values());save()
 logs,pg=periodic_actual(old,new,no,newn);REPORT['periodicity']={'logs':logs,'gates':pg};REPORT['gates']['actual_source_phase']=all(all(v.values()) for v in pg.values());save()
 need(REPORT['gates']['preliminary_geometry'],'strict geometric gate');need(REPORT['gates']['actual_source_phase'],'actual geometric phase gate')
 need(FSH(BEST)==BESTSHA,'old best unchanged');print('BUILD_PRELIM_PASS',REPORT['candidate_sha256'],flush=True)
try:main()
except Exception as e:
 REPORT['fatal']=repr(e);save();raise
