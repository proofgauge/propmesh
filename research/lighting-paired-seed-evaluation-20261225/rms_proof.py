"""Binary64 RMS observation reconciliation only, exact RGBA integer evidence."""
from pathlib import Path
from decimal import Decimal, localcontext
from fractions import Fraction
import hashlib,math,json
import numpy as np
HERE=Path(__file__).resolve().parent
D=HERE.parent/'propmesh-light-rig-paired-seed-capture-time-private-20261225'
def sha(b):return hashlib.sha256(b).hexdigest()
def file_sha(p):return sha(p.read_bytes())
def local_lock():
 for line in (HERE/'SOURCE_SHA256.txt').read_text().splitlines():
  h,n=line.split(maxsplit=1);assert file_sha(HERE/n)==h,(n,'new source changed')
 for line in (HERE/'INPUT_SHA256.txt').read_text().splitlines():
  h,n=line.split(maxsplit=1);assert file_sha(D/n)==h,(n,'old captured artifact changed')
def canonical_sqrt(num,den):
 assert type(num) is int and type(den) is int and 0<=num<=den and den>0
 if num==0:return 0.
 with localcontext() as ctx:
  ctx.prec=80
  q=float((Decimal(num)/Decimal(den)).sqrt())
 assert math.isfinite(q) and q>0
 f=Fraction.from_float(q);lo=(f+Fraction.from_float(math.nextafter(q,-math.inf)))/2
 hi=(f+Fraction.from_float(math.nextafter(q,math.inf)))/2
 # Exact rational rounding verification (strict midpoints, so no unresolved ties).
 assert lo*lo < Fraction(num,den) < hi*hi
 return q
def ulp_steps(x,q):
 assert type(x) is float and math.isfinite(x) and 0<=x<=1
 if x==q:return 0
 assert q>0 and x in (math.nextafter(q,-math.inf),math.nextafter(q,math.inf))
 return 1
def exact_rgba(a,b):
 assert a.dtype==b.dtype==np.uint8 and a.shape==b.shape==(320,320,4)
 d=a.astype(np.int32)-b.astype(np.int32)
 num=int(np.sum(d*d,dtype=np.int64));n=int(d.size);den=n*255**2
 assert n==409600 and den==26634240000
 return dict(n=n,numerator=num,denominator=den,canonical=canonical_sqrt(num,den),different_components=int(np.count_nonzero(d)),sha_a=sha(a.tobytes()),sha_b=sha(b.tobytes()))
def exact_other(a,b):
 # Strict JSON types (Booleans are not integers) and key sets, not loose numeric equality.
 return json.dumps(a,sort_keys=True,separators=(',',':'),allow_nan=False)==json.dumps(b,sort_keys=True,separators=(',',':'),allow_nan=False)
def compare_reports(recomputed,stored,a,b):
 assert type(recomputed) is dict and type(stored) is dict and set(recomputed)==set(stored)
 key='rms_rgba_difference';z=exact_rgba(a,b)
 for x in (recomputed,stored):
  assert type(x['different_rgba_components']) is int and x['different_rgba_components']==z['different_components']
  assert x['decoded_rgba_sha']==z['sha_a'] and x['old_decoded_rgba_sha']==z['sha_b']
 assert exact_other({k:v for k,v in recomputed.items() if k!=key},{k:v for k,v in stored.items() if k!=key})
 q=z['canonical'];p=recomputed[key];s=stored[key]
 out=z|{'canonical_hex':q.hex(),'recomputed':p,'stored':s,'recomputed_hex':p.hex() if type(p) is float else None,'stored_hex':s.hex() if type(s) is float else None,'recomputed_ULP':ulp_steps(p,q),'stored_ULP':ulp_steps(s,q),'all_other_fields_exact':True}
 return out
def static_tests():
 a=np.zeros((320,320,4),np.uint8);b=a.copy();z=exact_rgba(a,b);assert z['numerator']==0 and z['canonical']==0.
 tests={'zero_exact':True}
 a[:]=255;z=exact_rgba(a,b);assert z['numerator']==z['denominator'] and z['canonical']==1.;tests['all_pixel_codes_max_exact']=True
 a[:]=0;a[0,0,2]=1;z=exact_rgba(a,b);assert z['numerator']==1 and z['different_components']==1 and z['canonical']==float(Fraction(1,255*640));q=z['canonical'];tests['single_code_exact']=True
 m={'rms_rgba_difference':q,'different_rgba_components':1,'decoded_rgba_sha':z['sha_a'],'old_decoded_rgba_sha':z['sha_b'],'other':{'time':32,'stage':True,'name':'Scene'}}
 for name,w in [('canonical',q),('adjacent_up',math.nextafter(q,math.inf)),('adjacent_down',math.nextafter(q,-math.inf))]:
  p=compare_reports(dict(m,rms_rgba_difference=w),m,a,b)
  assert p['recomputed_ULP']==('adjacent' in name);tests[name]=True
 def reject(name,f):
  try:f()
  except (AssertionError,ValueError,TypeError,KeyError):tests[name+'_rejected']=True
  else:raise AssertionError(name)
 for name,w in [('two_ULP_up',math.nextafter(math.nextafter(q,math.inf),math.inf)),('two_ULP_down',math.nextafter(math.nextafter(q,-math.inf),-math.inf)),('nan',math.nan),('inf',math.inf),('negative',-q),('bool',True),('int',1),('text',str(q))]:
  reject(name,lambda w=w:compare_reports(dict(m,rms_rgba_difference=w),m,a,b));reject('stored_'+name,lambda w=w:compare_reports(m,dict(m,rms_rgba_difference=w),a,b))
 for name,mut in [('wrong_count',dict(m,different_rgba_components=2)),('wrong_count_type',dict(m,different_rgba_components=True)),('wrong_decoded_hash',dict(m,decoded_rgba_sha='x')),('wrong_old_hash',dict(m,old_decoded_rgba_sha='x')),('other_value',dict(m,other={'time':32,'stage':True,'name':'Other'})),('other_type',dict(m,other={'time':32,'stage':1,'name':'Scene'})),('missing_key',{k:v for k,v in m.items() if k!='other'}),('extra_key',dict(m,unknown=1)),('wrong_finite_other',dict(m,other={'time':math.nan}))]:
  reject(name,lambda mut=mut:compare_reports(m,mut,a,b))
 changed=a.copy();changed[0,1,0]=1
 reject('changed_actual_pixel',lambda:compare_reports(m,m,changed,b));reject('wrong_shape',lambda:exact_rgba(a[:1],b[:1]));reject('wrong_dtype',lambda:exact_rgba(a.astype(float),b))
 # Existing independent canonical finite data transport is unchanged, with negatives.
 from common import transport_units
 tests.update(transport_units())
 assert all(tests.values());return tests
