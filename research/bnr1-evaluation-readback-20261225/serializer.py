"""Strict JSON transport only: no changes to numeric evaluation or thresholds."""
from pathlib import Path
import hashlib,json,math
import numpy as np
NEW=Path(__file__).resolve().parent
OLD=NEW.parent/'propmesh-blender-normal-adapter-timing-pair-private-20261225'
SHA=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
LOCKS={
'PLAN.md':'46e5d68273316bb6be509cd2531f58b3037843e5db682102caf632b9794a7883',
'SOURCE_SHA256.txt':'312de736f4ae166e472fc9944e6ba5784f27817560188ec8693391f9522da0f5',
'evaluate.py':'8a7c2c09c46501034faf0836d43b811c4458b0f5422f9cc29a7580e097d9171f',
'evaluation.log':'f76af3e37d6e496bc71f217b026839c0983a72cc1157d2f3dde22360e5c00730',
'actual.log':'92ad5707a8a70946b28aa708e27c5b625afb1d4101a015b8d501ba01e977ac0e',
'READBACK.md':'347b59cf02b97c158657ba39d93a1d55769bfc65b941985d90102094f1f891fe',
'render-evidence.json':'33dff75ca791a91034c86eab7a382cebf744c29d343a41abada4b100957fd266',
'A-+1.png':'f8265543095c8e9e52d6df92ccda22aef6451bc78bccb1df225a4569d4cfb919',
'B-+1.png':'24e3dcaab8e2d1c8737e0f31142232708e6a1a9eb26f58bc7f9704ab6c3fe67c',
'A--1.png':'504ff992daa9ec2a8571a3dc9e8de1ef9fe487e5707c9e6a4f0e72f2bb775d2e',
'B--1.png':'2d41e7e98052f5514afe5cc34e0ef0c2ca150d07f0741421924d119d515b4bef',
'loop-source-+1.npz':'d96076a5ea0a5ac631003674b67aaa18965b50d6194640def689f52c9231b821',
'loop-source--1.npz':'5cb7a718e2a6270bacfee6a5b9f5cf622a6fb13bae2a062df5531e21ac72bfd6',
'stored-aov-readback.json':'ccae0e6422eb441b4b754f86064cdbee26378f1e8bf0da6f81807acdabe17b26',
'camera-preflight.json':'70eb6bbb777f132d383e1b5eb804e3d19ea94e0a61c8cfa0b286e1fce6a80a55'}
def lock():
 assert all(SHA(OLD/f)==v for f,v in LOCKS.items())
 for line in (NEW/'SOURCE_SHA256.txt').read_text().splitlines():
  h,f=line.split();assert SHA(NEW/f)==h
 assert SHA(OLD.parent/'propmesh-shoulder-private-20261225/shoulder.glb')=='1ce63031ec96d459b773bd6fb6964687f61707536069a204ca0fb2f3a3eb32ed'
def convert(x):
 if isinstance(x,(np.bool_,np.integer,np.floating)):return convert(x.item())
 if type(x) is bool or type(x) is int or type(x) is str or x is None:return x
 if type(x) is float:
  assert math.isfinite(x);return x
 if type(x) is dict:
  assert all(type(k) is str for k in x);return {k:convert(v) for k,v in x.items()}
 if type(x) is list or type(x) is tuple:return [convert(v) for v in x]
 raise TypeError(type(x))
def same_schema(a,b):
 assert set(a)==set(b)
def preflight():
 lock();v={'test':(np.int64(3),np.float32(.125),np.bool_(False),None,'x')};expected={'test':[3,.125,False,None,'x']}
 assert convert(v)==expected and type(convert(v)['test'][0]) is int and type(convert(v)['test'][1]) is float and type(convert(v)['test'][2]) is bool
 assert json.loads(json.dumps(convert(v),allow_nan=False))==expected
 checks={'finite_scalar_tuple_exact':True}
 for k,x in [('nan',np.float64('nan')),('inf',np.float32('inf')),('negative_inf',float('-inf')),('complex',np.complex64(1j)),('array',np.array([1])),('nonstring_key',{1:1}),('set',{1,2})]:
  try:convert(x)
  except (AssertionError,TypeError):checks[k+'_rejected']=True
  else:raise AssertionError(k+' accepted')
 for k,x in [('missing',{}),('extra',{'test':1,'extra':1})]:
  try:same_schema(x,expected)
  except AssertionError:checks[k+'_schema_rejected']=True
  else:raise AssertionError(k+' accepted')
 return checks
def write(path,obj):
 assert not path.exists();norm=convert(obj);data=json.dumps(norm,indent=2,allow_nan=False)
 path.write_text(data);assert json.loads(path.read_text())==norm;return SHA(path)
def report(rep,Aerr,Berr):
 lock();checks=preflight();assert len(Aerr)==len(Berr)==36
 raw=dict(schema_checks=checks,immutable_inputs=LOCKS,raw_numeric=rep,all_36_contour_errors_A=Aerr,all_36_contour_errors_B=Berr,original_evaluator_failure_retained=True,render_count=0)
 raw_sha=write(NEW/'raw-per-gate.json',raw)
 summary=dict(raw_sha256=raw_sha,gates=rep['gates'],all_numeric=rep['all_numeric'],lower_mean_A_B=rep['lower_mean_A_B'],views=rep['views'],art='HOLD: no meaningful native320 bilateral visual gain; no 640 or production adoption',original_evaluator_failure_retained=True,render_count=0)
 lock();result_sha=write(NEW/'summary.json',summary);print('raw',raw_sha,'summary',result_sha,flush=True);print(json.dumps(convert(summary),indent=2,allow_nan=False))
