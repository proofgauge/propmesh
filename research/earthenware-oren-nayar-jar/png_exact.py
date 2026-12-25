"""Strict original pixels/chunk payload comparison, excluding known volatile timing values only."""
from pathlib import Path
import struct,zlib,hashlib,json
SIG=b'\x89PNG\r\n\x1a\n'
VOLATILE={b'Date',b'RenderTime',b'cycles.ViewLayer.total_time',b'cycles.ViewLayer.render_time',b'cycles.ViewLayer.synchronization_time'}
def chunks(raw):
 assert raw.startswith(SIG);i=8;out=[]
 while i<len(raw):
  assert i+12<=len(raw)
  n=struct.unpack_from('>I',raw,i)[0];t=raw[i+4:i+8];assert i+12+n<=len(raw)
  p=raw[i+8:i+8+n];crc=struct.unpack_from('>I',raw,i+8+n)[0];assert crc==zlib.crc32(t+p)
  out.append((t,p));i+=12+n
  if t==b'IEND':assert n==0 and i==len(raw);break
 assert i==len(raw) and out[0][0]==b'IHDR' and out[-1][0]==b'IEND' and any(t==b'IDAT' for t,p in out)
 return out
def normal(c):
 t,p=c
 if t==b'tEXt':
  key,sep,val=p.partition(b'\x00');assert sep
  if key in VOLATILE:return (t,key+sep+b'<volatile timestamp/timing>')
 return c
def exact(a,b):
 aa=chunks(a);bb=chunks(b)
 return len(aa)==len(bb) and all(normal(x)==normal(y) for x,y in zip(aa,bb))
def make_chunk(t,p):return struct.pack('>I',len(p))+t+p+struct.pack('>I',zlib.crc32(t+p))
def synth(pixel,date,timing,name=b'same'):
 c=[(b'IHDR',struct.pack('>IIBBBBB',1,1,8,6,0,0,0)),(b'tEXt',b'Date\0'+date),(b'tEXt',b'RenderTime\0'+timing),(b'tEXt',b'Camera\0'+name),(b'IDAT',zlib.compress(b'\0'+pixel)),(b'IEND',b'')]
 return SIG+b''.join(make_chunk(*x) for x in c)
def preflight(out):
 z=out.parent/'propmesh-shoulder-private-20261225';a=synth(b'\x01\x02\x03\xff',b'timeA',b'01');b=synth(b'\x01\x02\x03\xff',b'timeB',b'02');c=synth(b'\x02\x02\x03\xff',b'timeB',b'02');d=synth(b'\x01\x02\x03\xff',b'timeB',b'02',b'different')
 checks={'time_only_positive':exact(a,b),'one_pixel_negative':not exact(a,c),'non_time_metadata_negative':not exact(a,d),'actual_original_A_plus':exact((out/'A-+1.png').read_bytes(),(z/'shoulder-+1.png').read_bytes())}
 assert all(checks.values()),checks
 return checks
if __name__=='__main__':print(json.dumps(preflight(Path(__file__).resolve().parent),indent=2))
