from pathlib import Path
import hashlib,json,io,struct
from PIL import Image
import numpy as np
from png_time_gate import chunks,assemble,time_id,exact,DURATION
p=Path(__file__).resolve().parent;r=p.parent;sha=lambda q:hashlib.sha256(q.read_bytes()).hexdigest()
for line in (p/'SOURCE_SHA256.txt').read_text().splitlines():
 h,part=line.split();assert sha(p/part)==h
prior=r/'propmesh-blender-normal-adapter-time-metadata-preflight-private-20261225'
assert sha(prior/'SOURCE_SHA256.txt')=='9ba8dcb6749dc73cfd944aae30677978e04523546f2ff11c5bb13f88c6401b12' and sha(prior/'preflight.log')=='2241e5d68a7954a174d7db704d7af5a4c358316371ea7eabe4d4d30590545bac' and sha(prior/'png_time_gate.py')==sha(p/'png_time_gate.py')=='0d667c4808d75431fe429b4f83824b5ff07129859aa0724d2b462393c9fc246e'
corrected=r/'propmesh-blender-normal-adapter-time-metadata-preflight-corrected-private-20261225'
assert sha(corrected/'preflight-evidence.json')=='633f1b926b6456e8ecbd81025b39b684d2a3445326f9333d11f7a4223d62a7e5' and sha(corrected/'png_time_gate.py')==sha(p/'png_time_gate.py')
orig=r/'propmesh-blender-normal-adapter-camera-continuation-private-20261225'
best=r/'propmesh-shoulder-private-20261225';cached=r/'propmesh-blender-normal-adapter-cached-pair-private-20261225'
locks={orig/'PLAN.md':'25c73922aada31d2542f759c285398e760c8166908257b21cffb1c1e67906927',orig/'SOURCE_SHA256.txt':'077ce69138117fe1462e58b58d8dfb702f8749f477c316fa256f86a5b0cf1ef3',orig/'A-+1.png':'e7014429838ec6b110245283ea949b850c0313da74edd962f8041dc0e4b71483',orig/'actual.log':'7c4e27d4a1a6b5af9833bd976616586f21306b4e3051c548d9ddc4288797ec28',orig/'render-evidence.json':'019943fddb3158cb6a2236528ce5321db5d617cea3ef1bef714e74aa83a29f27',orig/'READBACK.md':'0f5aa052658ad49be1c2de7c6c5ef4c5bfe16071fe9376615bbd597e9f9066b3',orig/'stored-aov-readback.json':'ccae0e6422eb441b4b754f86064cdbee26378f1e8bf0da6f81807acdabe17b26',orig/'camera-preflight.json':'70eb6bbb777f132d383e1b5eb804e3d19ea94e0a61c8cfa0b286e1fce6a80a55',cached/'synthetic-evidence.json':'4d1a7e3da487baa8a8708f34d1c29eef404c46635b4a0664ce2872d150471a35',cached/'synthetic-AOV-0001.exr':'ff399ad66fb63f49115f3837b167cced6326b5f23b5ae5d3c4c38538ab8dd178',best/'shoulder-+1.png':'091fad586ffc9fc226002237411d6e2ca9ca8cb99e92b53063cc9473fde20413',best/'shoulder--1.png':'db7c8a4fc77299cc7f1253973ce51250697833a96a996f648f6410a23a15cb35',best/'shoulder.glb':'1ce63031ec96d459b773bd6fb6964687f61707536069a204ca0fb2f3a3eb32ed'}
assert all(sha(f)==h for f,h in locks.items())
a=(orig/'A-+1.png').read_bytes();b=(best/'shoulder-+1.png').read_bytes();checks={};result=exact(a,b);assert result[0]
c=chunks(a)
def kv_change(k,v,seq=c):
 out=[(t,k+b'\x00'+v) if time_id(t,w)==k else (t,w) for t,w in seq]
 assert out!=seq;return out
def change_keys(vs,seq=c):
 out=list(seq)
 for k,v in vs.items():out=kv_change(k,v,out)
 return out
def accept(name,x,y=a):checks[name]=bool(exact(x,y)[0])
def reject(name,x,y=a):checks[name]=not exact(x,y)[0]
accept('retained_actual_A_vs_old_exact',b);accept('old_I_self_exact',b,b)
rev=(best/'shoulder--1.png').read_bytes();accept('old_reverse_self_exact',rev,rev)
positive=change_keys({b'Date':b'2027/01/01 01:02:03',DURATION[0]:b'00:10.00',DURATION[1]:b'00:10.00',DURATION[2]:b'00:08.25',DURATION[3]:b'00:01.75'})
accept('five_explicit_time_values_only',assemble(positive))
x=list(c);y=list(c);x.insert(-1,(b'tIME',struct.pack('>H5B',2026,12,25,18,0,0)));y.insert(-1,(b'tIME',struct.pack('>H5B',2027,1,1,1,2,3)));accept('valid_binary_time_different_values',assemble(x),assemble(y))
y[-2]=(b'tIME',struct.pack('>H5B',2027,2,30,1,2,3));reject('invalid_binary_date',assemble(x),assemble(y))
reject('binary_time_only_unmatched_insertion',assemble(x))
for name,val in [('non_ascii',b'00:02.\xff5'),('nan',b'NaN'),('inf',b'Inf'),('wrong_precision',b'00:02.555'),('negative',b'-00:02.55'),('minutes_over_cap',b'03:01.00'),('seconds_out_of_range',b'00:60.00'),('not_two_digits',b'0:02.55'),('bad_separator',b'00:02,55'),('impossible_zero',b'00:00.00'),('bad_sum',b'00:23.00')]:
 reject(name,assemble(kv_change(DURATION[1] if name=='bad_sum' else DURATION[0],val)))
reject('invalid_Date',assemble(kv_change(b'Date',b'2026/02/30 25:00:00')))
# Change key while preserving value: exact case-sensitive named fields only.
i=next(i for i,(t,v) in enumerate(c) if time_id(t,v)==DURATION[2]);e=list(c);t,v=e[i];e[i]=(t,v.replace(b'ViewLayer',b'OtherLayer'));reject('wrong_layer_key',assemble(e))
e=list(c);e[i]=(t,v.replace(b'render_time',b'Render_Time'));reject('wrong_key_case',assemble(e))
e=list(c);e.pop(i);reject('missing_time_key',assemble(e))
e=list(c);e.insert(i,e[i]);reject('duplicated_time_key',assemble(e))
e=list(c);e[i],e[i+1]=e[i+1],e[i];reject('reordered_time_metadata',assemble(e))
e=list(c);j=next(j for j,(t,v) in enumerate(c) if t==b'tEXt' and v.startswith(b'Camera\x00'));e[j]=(e[j][0],e[j][1]+b'X');reject('non_time_camera_metadata',assemble(e))
e=list(c);e.insert(i,(b'tEXt',b'cycles.ViewLayer.other_time\x0000:01.00'));reject('unknown_time_field',assemble(e))
for key in (b'Time',b'Frame',b'Scene',b'cycles.ViewLayer.samples'):
 e=list(c);j=next(j for j,(t,v) in enumerate(c) if t==b'tEXt' and v.startswith(key+b'\x00'));e[j]=(e[j][0],e[j][1]+b'X');reject('retained_'+key.decode('ascii')+'_changed',assemble(e))
for key in (b'eXIf',b'oFFs',b'pHYs'):
 e=list(c);j=next(j for j,(t,v) in enumerate(c) if t==key);t,v=e[j];e[j]=(t,bytes([v[0]^1])+v[1:]);reject('retained_'+key.decode('ascii')+'_changed',assemble(e))
crc=bytearray(a);crc[-1]^=1;reject('CRC_corruption',bytes(crc))
# Valid in-memory pixel mutation: preserve every non-IDAT chunk, IDAT from Pillow valid changed image.
im=Image.open(io.BytesIO(a));arr=np.asarray(im).copy();arr[0,0,0]^=1
tmp=io.BytesIO();Image.fromarray(arr,mode=im.mode).save(tmp,format='PNG');idat=[z for z in chunks(tmp.getvalue()) if z[0]==b'IDAT']
mut=[];done=False
for z in c:
 if z[0]==b'IDAT':
  if not done:mut.extend(idat);done=True
 else:mut.append(z)
ar=assemble(mut);base=np.asarray(Image.open(io.BytesIO(a)).convert('RGBA'));changed=np.asarray(Image.open(io.BytesIO(ar)).convert('RGBA'));assert (base!=changed).sum()==1
reject('one_valid_pixel_and_IDAT_changed',ar)
assert all(checks.values()) and all(sha(f)==h for f,h in locks.items())
record=dict(checks=checks,all_pass=True,retained_A_vs_old_comparator_only=True,old_experiment_still_overall_FAIL=True,actual_A_timing_values=result[1],old_A_timing_values=result[2],inputs={str(f.relative_to(r)):h for f,h in locks.items()},render_count=0)
(p/'preflight-evidence.json').write_text(json.dumps(record,indent=2,allow_nan=False));print(json.dumps(record,indent=2,allow_nan=False));print('evidence',sha(p/'preflight-evidence.json'))
