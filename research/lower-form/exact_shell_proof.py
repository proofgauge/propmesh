import numpy as np,struct,json,hashlib,time,itertools,math
from pathlib import Path
from collections import defaultdict,Counter
def rd(p):
 raw=Path(p).read_bytes();assert raw[:4]==b'glTF'
 n,kind=struct.unpack_from('<II',raw,12);assert kind==0x4e4f534a
 doc=json.loads(raw[20:20+n]);m,kind=struct.unpack_from('<II',raw,20+n);assert kind==0x004e4942
 b=raw[28+n:28+n+m];prim=doc['meshes'][0]['primitives'][0];assert prim['mode']==4
 def read(i,dtype,k,typ,comp):
  a=doc['accessors'][i];v=doc['bufferViews'][a['bufferView']]
  assert a['type']==typ and a['componentType']==comp and not a.get('sparse') and 'byteStride' not in v
  return np.frombuffer(b,dtype=dtype,count=a['count']*k,offset=v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,k)
 v=read(prim['attributes']['POSITION'],'<f4',3,'VEC3',5126)
 f=read(prim['indices'],'<u4',1,'SCALAR',5125).reshape(-1,3)
 assert v.ndim==2 and v.shape[1]==3 and f.ndim==2 and f.shape[1]==3 and np.isfinite(v).all() and f.max()<len(v) and np.max(np.abs(v))<4
 V,ix=np.unique(v,axis=0,return_inverse=True);F=ix[f]
 assert len(set(F.ravel()))==len(V) and np.all(np.diff(np.sort(F,axis=1),axis=1)>0)
 return V.astype(np.float64),F,hashlib.sha256(raw).hexdigest()
def Vsub(a,b):return (a[0]-b[0],a[1]-b[1],a[2]-b[2])
def dot(a,b):return a[0]*b[0]+a[1]*b[1]+a[2]*b[2]
def cross(a,b):return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def nrm(a,b,c):return cross(Vsub(b,a),Vsub(c,a))
def orient2(a,b,c):return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
def cp2(n,u): k=max(range(3),key=lambda i:abs(n[i]));ix=[i for i in range(3) if i!=k];return [tuple(p[i] for i in ix) for p in u]
def sep2(T,U):
 # exact closed convex polygon intersection; boundary touch is a hit.
 for A,B in ((T,U),(U,T)):
  for i in range(3):
   p,q,r=A[i],A[(i+1)%3],A[(i+2)%3]
   s=orient2(p,q,r);assert s!=0
   if all(s*orient2(p,q,z)<0 for z in B):return True
 return False
def withincone(a,b,c,d):
 # a origin; direction d lies in closed cone (a->b,a->c). cone angle < pi.
 s=orient2(a,b,c);assert s!=0
 return s*orient2(a,b,d)>=0 and s*orient2(a,d,c)>=0
def copvert(p,u,v,w,x,n):
 A,B,C,D,E=cp2(n,[p,u,v,w,x])
 return not (withincone(A,B,C,D) or withincone(A,B,C,E) or withincone(A,D,E,B) or withincone(A,D,E,C))
def copedge(p,q,u,v,n):
 A,B,C,D=cp2(n,[p,q,u,v]);return orient2(A,B,C)*orient2(A,B,D)<0
def intervals(T,s,k):
 # Rational coordinates along nonzero line direction. Exact comparisons; no division.
 pts=[(p[k],1) for p,d in zip(T,s) if d==0]
 for i,j in ((0,1),(1,2),(2,0)):
  if s[i]*s[j]<0:
   a,b=abs(s[i]),abs(s[j]);pts.append((b*T[i][k]+a*T[j][k],a+b))
 if not pts:return None
 lo=hi=pts[0]
 for z in pts[1:]:
  if z[0]*lo[1]<lo[0]*z[1]:lo=z
  if z[0]*hi[1]>hi[0]*z[1]:hi=z
 return lo,hi
def less(x,y):return x[0]*y[1]<y[0]*x[1]
def ray(p,u,v,s,t):
 # ray in the triangle's plane intersection with other plane through p; assumes s*t<=0 and not both zero.
 return tuple(abs(t)*(u[k]-p[k])+abs(s)*(v[k]-p[k]) for k in range(3))
def pair(T,U,nt,nu,shared):
 # return (ok, category). All exact integers. Only common vertex or common edge allowed.
 if len(shared)==2:
  p,q=shared;a=next(z for z in T if z not in shared);b=next(z for z in U if z not in shared)
  if dot(nt,Vsub(b,p))!=0:return True,'edge_nonplanar'
  return copedge(p,q,a,b,nt),'edge_coplanar'
 if len(shared)==1:
  p=shared[0];u,v=[z for z in T if z!=p];w,x=[z for z in U if z!=p]
  s=dot(nt,Vsub(w,p));t=dot(nt,Vsub(x,p))
  if s*t>0:return True,'vertex_planeside'
  if s==0 and t==0:return copvert(p,u,v,w,x,nt),'vertex_coplanar'
  a=dot(nu,Vsub(u,p));b=dot(nu,Vsub(v,p))
  if a*b>0:return True,'vertex_planeside'
  assert a!=0 or b!=0
  rr=ray(p,w,x,s,t);qq=ray(p,u,v,a,b)
  # exact collinear ray directions; opposite -> only common origin.
  assert cross(rr,qq)==(0,0,0) and dot(rr,rr)>0 and dot(qq,qq)>0
  return dot(rr,qq)<0,'vertex_opposite'
 assert len(shared)==0
 a=[dot(nt,Vsub(z,T[0])) for z in U]
 if min(a)>0 or max(a)<0:return True,'separate_planeside'
 if not any(a):
  return sep2(cp2(nt,T),cp2(nt,U)),'nonincident_coplanar'
 b=[dot(nu,Vsub(z,U[0])) for z in T]
 if min(b)>0 or max(b)<0:return True,'separate_planeside'
 lk=cross(nt,nu);assert any(lk)
 k=max(range(3),key=lambda j:abs(lk[j]))
 it=intervals(T,b,k);iu=intervals(U,a,k)
 assert it is not None and iu is not None
 return less(it[1],iu[0]) or less(iu[1],it[0]),'nonincident_line'
def intcoords(v):
 qq=[tuple(float(z).as_integer_ratio() for z in p) for p in v]
 S=max(b for p in qq for a,b in p);assert S&(S-1)==0
 return [tuple(a*(S//b) for a,b in p) for p in qq],S
def audit_broad(v,f):
 x=v[f];lo=x.min(1);hi=x.max(1);a=np.floor(lo*256).astype(int);b=np.floor(hi*256).astype(int)
 d=defaultdict(list);entry=0
 for i,(p,q) in enumerate(zip(a,b)):
  entry+=int(np.prod(q-p+1));assert entry<=3_000_000
  for xx in range(p[0],q[0]+1):
   for yy in range(p[1],q[1]+1):
    for zz in range(p[2],q[2]+1):d[xx,yy,zz].append(i)
 pairs=[];count=0;possible=sum(len(z)*(len(z)-1)//2 for z in d.values());assert possible<=20_000_000
 for z in d.values():
  i,j=np.triu_indices(len(z),1);z=np.asarray(z);i=z[i];j=z[j]
  keep=((hi[i]>=lo[j])&(hi[j]>=lo[i])).all(1)
  pairs.append(i[keep].astype(np.int64)*len(f)+j[keep]);count+=sum(keep)
 pid=np.unique(np.concatenate(pairs));aa=pid//len(f);bb=pid%len(f)
 return aa,bb,dict(buckets=len(d),entries=entry,possible=possible,aabb_pairs=len(pid),duplicate_occurrences=int(count))
def check_mesh(v,f,h=''):
 t=time.monotonic();edge=Counter();oriented=Counter()
 for a,b,c in f.tolist():
  for i,j in ((a,b),(b,c),(c,a)):
   e=(min(i,j),max(i,j));edge[e]+=1;oriented[e]+=(1 if i<j else -1)
 assert len(set(tuple(sorted(p)) for p in f.tolist()))==len(f)
 assert set(edge.values())=={2} and set(oriented.values())=={0}
 vv,S=intcoords(v);ff=f.tolist();tt=[tuple(vv[i] for i in p) for p in ff];nn=[nrm(*T) for T in tt]
 assert all(any(n) for n in nn)
 aa,bb,diag=audit_broad(v,f)
 counts=Counter();bad=[];nshared=Counter()
 for i,j in zip(aa.tolist(),bb.tolist()):
  sh=set(ff[i]).intersection(ff[j]);nshared[len(sh)]+=1
  ok,label=pair(tt[i],tt[j],nn[i],nn[j],[vv[k] for k in sh]);counts[label]+=1
  if not ok:bad.append((i,j,label,sorted(sh)))
  if time.monotonic()-t>45:raise TimeoutError('bounded proof budget')
 print(json.dumps(dict(hash=h,vertices=len(v),faces=len(f),euler=len(v)-len(edge)+len(f),exact_binary_scale_exp=S.bit_length()-1,**diag,shared=dict(nshared),classification=dict(counts),bad_count=len(bad),bad_examples=bad[:16],wall_s=time.monotonic()-t)),flush=True)
 return (not bad)
def units():
 T=((0,0,0),(4,0,0),(0,4,0))
 data=[
 ('coplanar_overlap',((1,1,0),(5,1,0),(1,5,0)),False),
 ('coplanar_disjoint',((5,0,0),(6,0,0),(5,1,0)),True),
 ('coplanar_no_common_vertex_touch',((2,0,0),(2,-2,0),(3,-2,0)),False),
 ('coplanar_edge_legal',((0,0,0),(4,0,0),(0,-4,0)),True),
 ('coplanar_edge_overlap',((0,0,0),(4,0,0),(3,2,0)),False),
 ('coplanar_vertex_legal',((0,0,0),(-4,0,0),(0,-4,0)),True),
 ('coplanar_vertex_overlap',((0,0,0),(2,2,0),(2,-2,0)),False),
 ('coplanar_vertex_ray_touch',((0,0,0),(2,0,0),(2,-2,0)),False),
 ('spatial_edge_legal',((0,0,0),(4,0,0),(2,2,4)),True),
 ('spatial_vertex_opposite',((0,0,0),(-3,1,1),(-3,-1,-1)),True),
 ('spatial_vertex_ray_overlap',((0,0,0),(3,1,1),(3,-1,-1)),False),
 ('spatial_vertex_one_side',((0,0,0),(1,1,1),(3,1,1)),True),
 ('spatial_disjoint_parallel',((0,0,1),(4,0,1),(0,4,1)),True),
 ('spatial_cross',((1,1,-2),(1,2,2),(1,3,-2)),False),
 ('spatial_line_disjoint',((5,1,-2),(5,2,2),(5,3,-2)),True),
 ('spatial_tangent_point',((1,1,0),(2,1,2),(1,2,2)),False)]
 for name,U,want in data:
  for t,u in [(T,U),(U,T)]:
   for P in itertools.permutations(t):
    for Q in itertools.permutations(u):
     got,lab=pair(P,Q,nrm(*P),nrm(*Q),list(set(P)&set(Q)))
     assert got==want,(name,P,Q,got,want,lab)
 print('units',len(data),'permutation/orientation controls',len(data)*72,flush=True)

def broad_units():
 rng=np.random.default_rng(42)
 for it in range(8):
  v=rng.integers(-16,17,(90,3)).astype(float)/4096;f=np.arange(90,dtype=np.int64).reshape(-1,3);v[0]=[0,0,0];v[1]=[1/256,0,0];v[2]=[1/256,1/256,0];v[3]=v[2];v[4]=v[2]+[1/256,0,0];v[5]=v[2]+[1/256,0,1/256]
  a,b,_=audit_broad(v,f);x=v[f];lo=x.min(1);hi=x.max(1)
  assert list(zip(a.tolist(),b.tolist()))==[(i,j) for i in range(len(f)) for j in range(i+1,len(f)) if ((hi[i]>=lo[j])&(hi[j]>=lo[i])).all()]
 print('exact closed AABB cell-boundary/brute-force random controls 8',flush=True)

def link_check(v,f):
 nbr=[{} for _ in v]
 for a,b,c in f.tolist():
  for i,j,k in ((a,b,c),(b,c,a),(c,a,b)):
   n=nbr[i];n.setdefault(j,[]).append(k);n.setdefault(k,[]).append(j)
 for i,n in enumerate(nbr):
  assert n and all(len(p)==2 and p[0]!=p[1] for p in n.values())
  s=set();q=[next(iter(n))]
  while q:
   k=q.pop()
   if k not in s:s.add(k);q.extend(n[k])
  assert len(s)==len(n)
 s=set();q=[0]
 while q:
  k=q.pop()
  if k not in s:s.add(k);q.extend(nbr[k])
 assert len(s)==len(v)
 print('all vertex links single cycle, mesh one connected component',len(v),flush=True)

def thick_broad(v,f,A,B):
 # Conservative dyadic 1/1024 m axis expansion > exact decimal 0.5 mm.
 # nextafter outward ensures exact box not accidentally reduced by binary rounding.
 lo=v[f].min(1);hi=v[f].max(1)
 l=np.nextafter(lo[A]-1/1024,-np.inf);h=np.nextafter(hi[A]+1/1024,np.inf)
 d=defaultdict(list)
 for i,p,q in zip(B,np.floor(lo[B]*256).astype(int),np.floor(hi[B]*256).astype(int)):
  for x in range(p[0],q[0]+1):
   for y in range(p[1],q[1]+1):
    for z in range(p[2],q[2]+1):d[x,y,z].append(int(i))
 pairs=[];entry=0
 for i,L,H,p,q in zip(A,l,h,np.floor(l*256).astype(int),np.floor(h*256).astype(int)):
  cand=[]
  for x in range(p[0],q[0]+1):
   for y in range(p[1],q[1]+1):
    for z in range(p[2],q[2]+1):cand.extend(d.get((x,y,z),()))
  ids=np.unique(cand).astype(int)
  if len(ids):
   keep=((hi[ids]>=L)&(H>=lo[ids])).all(1)
   pairs.extend((int(i),j) for j in ids[keep].tolist())
  entry+=len(cand);assert entry<10_000_000
 return pairs,entry
def axis_gap(T,U,n,S):
 # support-plane separation > exact decimal 0.0005m. No normalized float vectors.
 if n==(0,0,0):return False
 a=[dot(n,z) for z in T];b=[dot(n,z) for z in U]
 gap=max(min(b)-max(a),min(a)-max(b))
 return gap>0 and (gap*2000)**2>dot(n,n)*S*S
def qdist_point_seg(p,a,b,S):
 u=Vsub(p,a);v=Vsub(b,a);vv=dot(v,v);uv=dot(u,v);uu=dot(u,u)
 if uv<=0:return (uu*2000**2>S*S)
 if uv>=vv:
  d=Vsub(p,b);return dot(d,d)*2000**2>S*S
 return (uu*vv-uv*uv)*2000**2>S*S*vv
def qdist_point_tri(p,T,n,S):
 a,b,c=T;ab=Vsub(b,a);ac=Vsub(c,a);ap=Vsub(p,a)
 aa=dot(ab,ab);bb=dot(ab,ac);cc=dot(ac,ac);d=dot(ap,ab);e=dot(ap,ac);den=aa*cc-bb*bb
 u=d*cc-e*bb;v=e*aa-d*bb
 if min(u,v,den-u-v)>=0:
  return dot(ap,n)**2*2000**2>S*S*dot(n,n)
 return all(qdist_point_seg(p,T[i],T[(i+1)%3],S) for i in range(3))
def qdist_segments(a,b,c,d,S):
 u=Vsub(b,a);v=Vsub(d,c);w=Vsub(a,c)
 uu=dot(u,u);vv=dot(v,v);uv=dot(u,v);uw=dot(u,w);vw=dot(v,w);den=uu*vv-uv*uv
 # constrained distance on rectangle; if interior critical point feasible, suffices; otherwise check all boundary optima.
 s=uv*vw-vv*uw;t=uu*vw-uv*uw
 if den>0 and 0<=s<=den and 0<=t<=den:
  q=tuple(den*w[k]+s*u[k]-t*v[k] for k in range(3))
  return dot(q,q)*2000**2>S*S*den*den
 return qdist_point_seg(a,c,d,S) and qdist_point_seg(b,c,d,S) and qdist_point_seg(c,a,b,S) and qdist_point_seg(d,a,b,S)
def thick_pair(T,U,nt,nu,S):
 for n in (nt,nu):
  if axis_gap(T,U,n,S):return True,'face_axis'
 e=[Vsub(T[(i+1)%3],T[i]) for i in range(3)]
 f=[Vsub(U[(i+1)%3],U[i]) for i in range(3)]
 for a in e:
  for b in f:
   if axis_gap(T,U,cross(a,b),S):return True,'edge_axis'
 # Given nonintersection already proven, true Euclidean distance minimum at VF/EE feature,
 # including parallel/degenerated endpoint-boundary cases. A contact in interior of noncoplanar
 # triangles must have been excluded by the separate exact intersection proof.
 ok=all(qdist_point_tri(p,U,nu,S) for p in T) and all(qdist_point_tri(p,T,nt,S) for p in U)
 ok=ok and all(qdist_segments(T[i],T[(i+1)%3],U[j],U[(j+1)%3],S) for i in range(3) for j in range(3))
 return ok,'exact_features'
def thickness(v,f,h):
 t=time.monotonic()
 # Existing source/index order only (not a generic jar classifier). Source sides first,
 # 118 outer rings, 18 lip rings,112 inner rings, then 160 pairs alternating base/floor.
 assert len(f)==79360
 A=np.r_[np.arange(37440),np.arange(79040,79360,2)]
 B=np.r_[np.arange(43520,79040),np.arange(79041,79360,2)]
 assert len(A)==37600 and len(B)==35680
 assert not set(f[A].ravel())&set(f[B].ravel())
 pairs,entry=thick_broad(v,f,A,B)
 vv,S=intcoords(v);tt=[tuple(vv[i] for i in q) for q in f.tolist()];nn=[nrm(*T) for T in tt]
 count=Counter();bad=[]
 for i,j in pairs:
  ok,k=thick_pair(tt[i],tt[j],nn[i],nn[j],S);count[k]+=1
  if not ok:bad.append((i,j,k))
  if time.monotonic()-t>45:raise TimeoutError('bounded thickness proof budget')
 print(json.dumps(dict(hash=h,outer_faces=len(A),inner_faces=len(B),excluded_lip_faces=79360-len(A)-len(B),expanded_aabb_pairs=len(pairs),bucket_observations=entry,classification=dict(count),not_certified=len(bad),examples=bad[:16],strict_decimal_gap_m=0.0005,wall_s=time.monotonic()-t)),flush=True)
 return not bad
def thickness_units():
 # S=2000 exact integer unit threshold one, test decimal equality is fail.
 # parallel nonintersecting triangles with gaps .5 and 1mm, and skew edge features 
 T=((0,0,0),(4,0,0),(0,4,0));S=2000
 U1=((0,0,1),(4,0,1),(0,4,1));U2=((0,0,2),(4,0,2),(0,4,2))
 assert not thick_pair(T,U1,nrm(*T),nrm(*U1),S)[0]
 assert thick_pair(T,U2,nrm(*T),nrm(*U2),S)[0]
 assert qdist_point_seg((0,2,0),(-1,0,0),(1,0,0),S)
 assert not qdist_point_seg((0,1,0),(-1,0,0),(1,0,0),S)
 assert qdist_point_tri((1,1,2),T,nrm(*T),S)
 assert not qdist_point_tri((1,1,1),T,nrm(*T),S)
 assert qdist_segments((-2,0,0),(2,0,0),(0,-2,2),(0,2,2),S)
 assert not qdist_segments((-2,0,0),(2,0,0),(0,-2,1),(0,2,1),S)
 print('finite distance exact 8 strict/equality controls',flush=True)
