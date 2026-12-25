"""Read-only PNG comparator: only wall-clock Date/tIME excluded."""
import struct,zlib
def chunks(raw):
 assert raw[:8]==b'\x89PNG\r\n\x1a\n';i=8;out=[]
 while i<len(raw):
  n=struct.unpack_from('>I',raw,i)[0];t=raw[i+4:i+8];v=raw[i+8:i+8+n];crc=struct.unpack_from('>I',raw,i+8+n)[0];assert zlib.crc32(t+v)==crc;i+=12+n;out.append((t,v))
 assert i==len(raw) and out[-1][0]==b'IEND';return out
def timestamp(t,v):return t==b'tIME' or (t==b'tEXt' and v.startswith(b'Date\x00'))
def equal(a,b):
 x=chunks(a);y=chunks(b);return [(t,v) for t,v in x if not timestamp(t,v)]==[(t,v) for t,v in y if not timestamp(t,v)] and [v for t,v in x if t==b'IDAT']==[v for t,v in y if t==b'IDAT']
def assemble(c):
 return b'\x89PNG\r\n\x1a\n'+b''.join(struct.pack('>I',len(v))+t+v+struct.pack('>I',zlib.crc32(t+v)) for t,v in c)
def units(raw):
 c=chunks(raw);a=[(t,v.replace(b'2026',b'2027',1) if timestamp(t,v) else v) for t,v in c];assert assemble(a)!=raw and equal(raw,assemble(a))
 x=list(c);i=next(i for i,(t,v) in enumerate(x) if t==b'IDAT');t,v=x[i];x[i]=(t,bytes([v[0]^1])+v[1:]);assert not equal(raw,assemble(x));x=list(c);i=next(i for i,(t,v) in enumerate(x) if t==b'tEXt' and v.startswith(b'Camera\x00'));t,v=x[i];x[i]=(t,v+b'x');assert not equal(raw,assemble(x));return {'wallclock_only_pass':True,'IDAT_negative_rejected':True,'non_time_metadata_negative_rejected':True}
