from pathlib import Path
from fractions import Fraction
import struct,json,hashlib,sys,time
import numpy as np
p=Path(__file__).resolve().parent;root=p.parent;SHA=lambda q:hashlib.sha256(q.read_bytes()).hexdigest()
assert SHA(p/'PLAN.md')=='edfc0e9293091421813826722fcca620c6e48757688838bc951ef4491a3e228c'
Q=['.05','.10','.20','.30','.40','.50','.60','.70','.74','.76','.78','.80','.82','.85','.90','.94','.95','.96','.97']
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
r=root/'propmesh-shoulder-private-20261225';old=json.loads((r/'projection-evidence.json').read_text());camera=json.loads((r/'camera.json').read_text());br=json.loads((p/'build-evidence.json').read_text());assert br['gates']['preliminary_geometry'] and br['gates']['actual_source_phase'];assert SHA(p/'phase.glb')==br['candidate_sha256'] and SHA(r/'projection-evidence.json')=='270f940d046befc58a918bf159bdb89e924c5e7d49b602fd6a483d2892b27dc7' and SHA(r/'camera.json')=='2f548d0a8cbbad8b9053827d894179b5433e66c589bfec7e7a287ac944bb26b8'
V,F=load(p/'phase.glb');P={s:projection(V,F,camera['cameras'][s]) for s in ('1','-1')};cases={}
for s in ('1','-1'):
 a,b=old['projection'][s],P[s];cases[s]={'bounds_exact':all(a[k]==b[k] for k in ('H_m_exact','W_m_exact','aspect_exact')),'rows':{q:all(a['rows'][q][k]==b['rows'][q][k] for k in ('width_over_H','width_over_W','union_over_H','interval_count')) for q in Q}}
assert not (p/'projection-evidence.json').exists();ok=all(x['bounds_exact'] and all(x['rows'].values()) for x in cases.values());D={'source_sha256':SHA(Path(__file__)),'candidate_sha256':SHA(p/'phase.glb'),'previous_projection_sha256':SHA(r/'projection-evidence.json'),'projection':P,'cases':cases,'pass_all':ok};(p/'projection-evidence.json').write_text(json.dumps(D,indent=2,allow_nan=False));print('PROJECTION',ok,cases);raise SystemExit(0 if ok else 2)
