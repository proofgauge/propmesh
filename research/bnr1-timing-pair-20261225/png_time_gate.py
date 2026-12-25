"""Strict BNR1 fixed PNG equality, explicit measured time values only."""
from datetime import datetime
from decimal import Decimal
import io,struct,zlib,re
import numpy as np
from PIL import Image
SIG=b'\x89PNG\r\n\x1a\n'
DURATION=(b'RenderTime',b'cycles.ViewLayer.total_time',b'cycles.ViewLayer.render_time',b'cycles.ViewLayer.synchronization_time')
TEXT_TIME=(b'Date',)+DURATION
DRE=re.compile(rb'[0-9]{2}:[0-5][0-9]\.[0-9]{2}\Z');DATE=re.compile(rb'[0-9]{4}/[0-9]{2}/[0-9]{2} [0-9]{2}:[0-9]{2}:[0-9]{2}\Z')
def chunks(raw):
 assert len(raw)<=2000000 and raw[:8]==SIG
 i=8;out=[]
 while i<len(raw):
  assert i+12<=len(raw) and len(out)<1024
  n=struct.unpack_from('>I',raw,i)[0];t=raw[i+4:i+8];assert re.fullmatch(rb'[A-Za-z]{4}',t) and i+12+n<=len(raw)
  v=raw[i+8:i+8+n];assert zlib.crc32(t+v)==struct.unpack_from('>I',raw,i+8+n)[0];out.append((t,v));i+=12+n
  if t==b'IEND':assert n==0 and i==len(raw);break
 assert i==len(raw) and out[0][0]==b'IHDR' and out[-1][0]==b'IEND' and len(out[0][1])==13
 assert struct.unpack_from('>II',out[0][1])==(320,320) and len([1 for t,v in out if t==b'IHDR'])==1 and any(t==b'IDAT' for t,v in out)
 return out
def assemble(c):return SIG+b''.join(struct.pack('>I',len(v))+t+v+struct.pack('>I',zlib.crc32(t+v)) for t,v in c)
def time_id(t,v):
 if t==b'tIME':return b'tIME'
 if t==b'tEXt':
  key,sep,val=v.partition(b'\x00');assert sep and 1<=len(key)<=79 and b'\x00' not in val
  if key in TEXT_TIME:return key
 return None
def parse_time(k,v):
 if k==b'tIME':
  assert len(v)==7
  y,mo,d,h,m,s=struct.unpack('>H5B',v);datetime(y,mo,d,h,m,s)
  return tuple((y,mo,d,h,m,s))
 val=v.split(b'\x00',1)[1]
 if k==b'Date':
  assert DATE.fullmatch(val);datetime.strptime(val.decode('ascii'),'%Y/%m/%d %H:%M:%S')
  return val.decode('ascii')
 assert k in DURATION and DRE.fullmatch(val)
 mm,sec=val.decode('ascii').split(':');num=Decimal(mm)*60+Decimal(sec);assert Decimal(0)<=num<=Decimal('120.00')
 return num
def validate(c):
 out={}
 for t,v in c:
  k=time_id(t,v)
  if k is not None:
   assert k not in out;out[k]=parse_time(k,v)
 assert set(TEXT_TIME)<=set(out) and set(out)<=set(TEXT_TIME)|{b'tIME'}
 rt,tot,render,sync=[out[k] for k in DURATION]
 assert min(rt,tot,render)>0 and sync>=0 and abs(tot-render-sync)<=Decimal('.03') and abs(rt-tot)<=Decimal('.03')
 return out
def exact(a,b):
 try:
  ca,cb=chunks(a),chunks(b);ta,tb=validate(ca),validate(cb);assert len(ca)==len(cb)
  for (kt,kv),(lt,lv) in zip(ca,cb):
   assert kt==lt
   x,y=time_id(kt,kv),time_id(lt,lv)
   assert x==y
   if x is None:assert kv==lv
  assert [v for t,v in ca if t==b'IDAT']==[v for t,v in cb if t==b'IDAT']
  with Image.open(io.BytesIO(a)) as im:aa=np.asarray(im.convert('RGBA'))
  with Image.open(io.BytesIO(b)) as im:bb=np.asarray(im.convert('RGBA'))
  assert aa.shape==bb.shape==(320,320,4) and np.array_equal(aa,bb)
  return True,{k.decode('ascii'):str(v) for k,v in ta.items()},{k.decode('ascii'):str(v) for k,v in tb.items()}
 except (AssertionError,ValueError,UnicodeError,KeyError,struct.error,OSError,OverflowError):
  return False,{},{}
