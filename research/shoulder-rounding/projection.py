"""Exact dyadic camera axes / rational projected triangle intervals; fixed photo measurement, no asset copying."""
from pathlib import Path
from fractions import Fraction
import struct,json,hashlib,sys,time
import numpy as np
from PIL import Image
from scipy.ndimage import label
p=Path(__file__).resolve().parent;root=p.parent;src=root/'propmesh-earthenware-lower-form-research/lower.glb';old=root/'propmesh-lower-compare-private-20261225';refs=root/'propmesh-earthenware-combined-research/local-review';SHA=lambda q:hashlib.sha256(q.read_bytes()).hexdigest()
assert SHA(src)=='58c339c8c5283220029fd8f1a329e20f4b60009d58a708816e803318c61e4114';assert SHA(refs/'met-reference-1.jpg')=='aa94c6298b14b15eb6c905bd8105ad2c03c89a55d4dc786bcf6c6be343873c97' and SHA(refs/'met-reference-2.jpg')=='498199db52faf48eb26574c5e85d91c23906246764a344fcb38d212e451b699f'
Q=['.05','.10','.20','.30','.40','.50','.60','.70','.74','.76','.78','.80','.82','.85','.90','.94','.95','.96','.97'];low=['.05','.10','.20','.30','.40','.50','.60','.70'];upper=['.90','.94','.95','.96','.97'];target=['.74','.76','.78','.80','.82','.85'];strict=['.80','.82']
def load(q):
 b=q.read_bytes();n,k=struct.unpack_from('<II',b,12);assert k==0x4e4f534a;d=json.loads(b[20:20+n]);b=b[28+n:];m=d['meshes'][0]['primitives'][0];v=[]
 for i,K,dt in [(m['attributes']['POSITION'],3,'<f4'),(m['indices'],1,'<u4')]:
  a=d['accessors'][i];w=d['bufferViews'][a['bufferView']];v.append(np.frombuffer(b,dt,offset=w.get('byteOffset',0)+a.get('byteOffset',0),count=a['count']*K).reshape(-1,K))
 P=v[0][:,[0,2,1]].copy();P[:,1]*=-1;return P,v[1].reshape(-1,3)
def ints(A):
 z=[[float(c).as_integer_ratio() for c in r] for r in A];scale=max(d for r in z for _,d in r);assert scale&(scale-1)==0;return [tuple(n*(scale//d) for n,d in r) for r in z],scale
def projection(P,F,cam):
 v,vs=ints(P);M,ms=ints(np.asarray(cam['view_matrix'])[:2,:3]);XY=[(sum(M[0][k]*u[k] for k in range(3)),sum(M[1][k]*u[k] for k in range(3))) for u in v];scale=vs*ms;H=max(q[1] for q in XY)-min(q[1] for q in XY);W=max(q[0] for q in XY)-min(q[0] for q in XY);Y0=min(q[1] for q in XY);tri=[tuple(XY[i] for i in t) for t in F.tolist()];bounds=[(min(a[1] for a in T),max(a[1] for a in T)) for T in tri];res={}
 for q in Q:
  f=Fraction(q);den=f.denominator;Ynum=Y0*den+H*f.numerator;intervals=[]
  for T,(lo,hi) in zip(tri,bounds):
   if lo*den>Ynum or hi*den<Ynum:continue
   points=[]
   for k,l in ((0,1),(1,2),(2,0)):
    a,b=T[k],T[l];s=a[1]*den-Ynum;t=b[1]*den-Ynum
    if s==0:points.append(Fraction(a[0]))
    if t==0:points.append(Fraction(b[0]))
    if s*t<0:points.append(Fraction(a[0]*(t-s)-(b[0]-a[0])*s,t-s))
   if points:intervals.append((min(points),max(points)))
  assert intervals;intervals.sort();un=[list(intervals[0])]
  for a,b in intervals[1:]:
   if a<=un[-1][1]:un[-1][1]=max(un[-1][1],b)
   else:un.append([a,b])
  envelope=un[-1][1]-un[0][0];width=sum(b-a for a,b in un);res[q]={'width_over_H':str(envelope/H),'width_over_W':str(envelope/W),'union_over_H':str(width/H),'envelope_m':float(envelope/scale),'widthH':float(envelope/H),'widthW':float(envelope/W),'unionH':float(width/H),'interval_count':len(un),'triangle_intervals':len(intervals)}
 return {'H_m_exact':str(Fraction(H,scale)),'W_m_exact':str(Fraction(W,scale)),'aspect_exact':str(Fraction(W,H)),'aspect':float(Fraction(W,H)),'dyadic_scale_exp':scale.bit_length()-1,'rows':res}
def photo(path):
 I=np.asarray(Image.open(path).convert('RGB')).astype(np.int16);rgb=I.astype(float)/255;lin=np.where(rgb<=.04045,rgb/12.92,((rgb+.055)/1.055)**2.4);opp=lin[:,:,0]-lin[:,:,2];bounds={q:[] for q in Q};stats={q:{'valid':0,'invalid':0,'alpha':[]} for q in Q};aspect=[]
 for t in (24,30,36):
  L,n=label((I[:,:,0]-I[:,:,2]>t)&(I[:,:,0]-I[:,:,1]>t*.5));c=np.bincount(L.ravel());c[0]=0;m=L==np.argmax(c);Y,X=np.where(m);H=Y.max()-Y.min()+1;W=X.max()-X.min()+1;aspect.extend([(W-1)/(H+1),(W+1)/(H-1)])
  for q in Q:
   y=round(Y.max()-float(q)*(H-1))
   for dt in (-1,0,1):
    xx=np.where(m[y+dt])[0];assert len(xx);a,b=int(xx[0]),int(xx[-1]);r=opp[y+dt];w=b-a+1;o0=np.median(r[a-6:a-3]);i0=np.median(r[a+3:a+6]);o1=np.median(r[b+4:b+7]);i1=np.median(r[b-5:b-2]);es=[]
    for x,o,i in ((a,o0,i0),(b,o1,i1)):
     if i-o<.02:es.append(np.nan);continue
     v=np.arange(x-4,x+5);z=(r[v]-o)/(i-o);ind=np.where((z[:-1]-.5)*(z[1:]-.5)<=0)[0]
     if len(ind)!=1 or z[ind[0]+1]==z[ind[0]]:es.append(np.nan);continue
     j=ind[0];es.append(v[j]+(.5-z[j])/(z[j+1]-z[j]))
    valid=bool(np.isfinite(es).all() and es[1]>es[0]);margin=1 if valid else 2;bounds[q].extend([(w-margin)/(H+1),(w+margin)/(H-1)]);stats[q]['valid' if valid else 'invalid']+=1
    if valid:
     sw=es[1]-es[0];bounds[q].extend([(sw-1)/(H+1),(sw+1)/(H-1)]);stats[q]['alpha'].append(float(sw/H))
 return {'aspect_interval':[min(aspect),max(aspect)],'rows':{q:{'interval':[min(bounds[q]),max(bounds[q])],'valid_alpha':stats[q]['valid'],'invalid_alpha':stats[q]['invalid'],'median_alpha':float(np.median(stats[q]['alpha'])) if stats[q]['alpha'] else None} for q in Q},'source_sha256':SHA(path)}
camera=json.loads((p/'camera.json').read_text());assert camera['source_vertex_mapping_exact'];camhash=SHA(p/'camera.json')
if sys.argv[1:] == ['baseline']:
 V,F=load(src);t=time.monotonic();doc={'camera_sha256':camhash,'source_sha256':SHA(src),'photos':{'1':photo(refs/'met-reference-1.jpg'),'-1':photo(refs/'met-reference-2.jpg')},'lower':{s:projection(V,F,camera['cameras'][s]) for s in ('1','-1')}};doc['time_s']=time.monotonic()-t;(p/'locked-baseline.json').write_text(json.dumps(doc,indent=2,allow_nan=False));print('BASELINE',SHA(p/'locked-baseline.json'),doc['time_s'],flush=True);print({s:{q:doc['photos'][s]['rows'][q]['interval'] for q in target} for s in ('1','-1')},flush=True);raise SystemExit(0)
assert len(sys.argv)==3 and sys.argv[1]=='candidate' and SHA(p/'locked-baseline.json')==sys.argv[2]
D=json.loads((p/'locked-baseline.json').read_text());assert D['camera_sha256']==camhash and D['source_sha256']==SHA(src);V,F=load(p/'shoulder.glb');P={s:projection(V,F,camera['cameras'][s]) for s in ('1','-1')};allg={};cases=[]
def dist(x,I):return max(I[0]-x,0.,x-I[1])
def worst(x,I):return max(abs(x-I[0]),abs(x-I[1]))
for s in ('1','-1'):
 a,b=D['lower'][s],P[s];r=D['photos'][s];g={'bbox_aspect_exact':all(a[k]==b[k] for k in ('H_m_exact','W_m_exact','aspect_exact')),'all_lower_rows_exact':all(all(a['rows'][q][k]==b['rows'][q][k] for k in ('width_over_H','width_over_W','union_over_H')) for q in low),'upper_rows_exact':all(all(a['rows'][q][k]==b['rows'][q][k] for k in ('width_over_H','width_over_W','union_over_H')) for q in upper)}
 for q in target:
  i=r['rows'][q]['interval'];x=a['rows'][q]['widthH'];y=b['rows'][q]['widthH'];d0,d1=dist(x,i),dist(y,i);w0,w1=worst(x,i),worst(y,i);ok=(d1<d0 and w1<w0) if q in strict else (d1<=d0 and w1<=w0);g['shoulder'+q]=bool(ok);cases.append(dict(view=s,row=q,interval=i,old=x,new=y,old_dist=d0,new_dist=d1,old_worst=w0,new_worst=w1,pass_gate=bool(ok)))
 allg[s]=g
R={'candidate_sha256':SHA(p/'shoulder.glb'),'camera_sha256':camhash,'baseline_sha256':sys.argv[2],'projection':P,'cases':cases,'gates':allg,'pass_all':all(all(x.values()) for x in allg.values())};(p/'projection-evidence.json').write_text(json.dumps(R,indent=2,allow_nan=False));print(json.dumps({'cases':cases,'gates':allg,'pass':R['pass_all']},indent=2),flush=True);raise SystemExit(0 if R['pass_all'] else 2)
