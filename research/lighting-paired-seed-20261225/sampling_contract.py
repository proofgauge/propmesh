"""S32×2 sampling-only provenance, EXR format and strict PNG comparison."""
from common import *
import io,struct
from PIL import Image
from png_time_gate import chunks,assemble,time_id,validate,exact,parse_time,TEXT_TIME,DURATION
from decimal import Decimal
import math
SEEDS=(17,20261225)
CAP=32
SETTINGS={'use_adaptive_sampling':True,'adaptive_threshold':.009999999776482582,'adaptive_min_samples':0,'sampling_pattern':'AUTOMATIC','use_animated_seed':False,'sample_offset':0,'time_limit':0.,'use_light_tree':True}
def image_rgba(raw):
 with Image.open(io.BytesIO(raw)) as im:
  a=np.asarray(im.convert('RGBA'));assert a.shape==(320,320,4);return a
def validate_capture_times(c,wall):
 assert type(wall) in (int,float) and math.isfinite(wall) and 0<wall<=120
 wall_d=Decimal(str(wall));out={}
 for t,v in c:
  k=time_id(t,v)
  if k is not None:
   assert k not in out;out[k]=parse_time(k,v)
 assert set(TEXT_TIME)<=set(out) and set(out)<=set(TEXT_TIME)|{b'tIME'}
 rt,tot,render,sync=[out[k] for k in DURATION]
 assert min(rt,tot,render)>0 and sync>=0 and abs(tot-render-sync)<=Decimal('.03')
 # Explicit measured observation overhead only. Internal Cycles timing stays strict.
 assert tot<=rt<=wall_d+Decimal('.03')
 return out
def parse_sampling_png(raw,cap,capture_wall=None):
 c=chunks(raw)
 if capture_wall is None:
  assert cap==16;times=validate(c) # exact old non-compositor control
 else:
  assert cap==CAP;times=validate_capture_times(c,capture_wall)
 # IDAT byte streams may legitimately vary under sample count but remain contiguous and same chunk position.
 ii=[i for i,x in enumerate(c) if x[0]==b'IDAT'];assert ii==list(range(ii[0],ii[-1]+1))
 out=[];seen=0
 for i,(t,v) in enumerate(c):
  if t==b'IDAT':
   if i==ii[0]:out.append((t,b'<stream>'))
   continue
  k=time_id(t,v)
  if k is not None:out.append((t,k+b'\x00<valid-telemetry>'));continue
  if t==b'tEXt':
   key,_,val=v.partition(b'\x00')
   if key==b'cycles.ViewLayer.samples':
    assert val==str(cap).encode('ascii');seen+=1;out.append((t,key+b'\x00<required-sample-cap>'));continue
  out.append((t,v))
 assert seen==1
 a=image_rgba(raw)
 return out,{k.decode():str(v) for k,v in times.items()},a
def comparison(new,old,cap=CAP,capture_wall=None):
 assert capture_wall is not None; a,ta,ia=parse_sampling_png(new,cap,capture_wall);b,tb,ib=parse_sampling_png(old,16);assert a==b
 d=(ia.astype(float)-ib.astype(float))/255
 return {'all_structural_non_time_non_sample_fields_exact':True,'old_sample_cap':16,'new_sample_cap':cap,'capture_wall_s':float(capture_wall),'capture_overhead_s':float(Decimal(ta['RenderTime'])-Decimal(ta['cycles.ViewLayer.total_time'])),'old_times':tb,'new_times':ta,'decoded_rgba_sha':SHA(ia.tobytes()),'old_decoded_rgba_sha':SHA(ib.tobytes()),'different_rgba_components':int(np.count_nonzero(d)),'rms_rgba_difference':float(np.sqrt(np.mean(d*d)))}
def exr_header(raw):
 assert len(raw)>=12 and struct.unpack_from('<I',raw)[0]==20000630
 version=struct.unpack_from('<I',raw,4)[0]
 # This verified writer uses single-part scanline, no deep/tile/multipart flags.
 assert version&255==2 and version&0x1800==0
 pos=8;out={}
 def cstr(pos):
  end=raw.index(0,pos);assert end-pos<128
  return raw[pos:end].decode('ascii'),end+1
 while True:
  name,pos=cstr(pos)
  if not name:break
  typ,pos=cstr(pos);n=struct.unpack_from('<I',raw,pos)[0];pos+=4;assert 0<=n<=1000000 and pos+n<=len(raw) and name not in out
  out[name]=(typ,raw[pos:pos+n]);pos+=n
 assert out['channels'][0]=='chlist' and out['dataWindow'][0]=='box2i' and out['displayWindow'][0]=='box2i'
 dat=struct.unpack('<4i',out['dataWindow'][1]);display=struct.unpack('<4i',out['displayWindow'][1]);assert dat==display==(0,0,319,319)
 compression=out['compression'][1];assert compression==b'\x03' # 32f ZIP scanline.
 q=out['channels'][1];i=0;channels={}
 while i<len(q) and q[i]!=0:
  j=q.index(0,i);name=q[i:j].decode('ascii');i=j+1;typ,linear,sx,sy=struct.unpack_from('<iB3xii',q,i);i+=16
  assert name not in channels and typ==2 and sx==sy==1;channels[name]=[typ,linear,sx,sy]
 assert i==len(q)-1 and set(channels)=={'R','G','B','A'}
 return {'channels':channels,'data_window':list(dat),'display_window':list(display),'compression':'ZIP','pixel_type':'FLOAT32','source_sha256':SHA(raw)}
def read_linear_raw(a,mask):
 assert isinstance(a,np.ndarray) and a.dtype==np.float32 and a.shape==(320,320,4) and np.isfinite(a).all()
 assert a[:,:,:3].min()>=0 and a[:,:,3].min()>=0 and a[:,:,3].max()<=1.000001 and a[mask,3].min()>=.999
 return {'shape':list(a.shape),'dtype':str(a.dtype),'sha':SHA(a.tobytes()),'rgb_range':[float(a[:,:,:3].min()),float(a[:,:,:3].max())],'alpha_range':[float(a[:,:,3].min()),float(a[:,:,3].max())]}
def static_tests():
 old=(L1_FINAL/'A-+1.png').read_bytes();c=chunks(old)
 def adjust(seq,old_key,new_value):
  z=[]
  for t,v in seq:
   if t==b'tEXt' and v.startswith(old_key+b'\x00'):v=old_key+b'\x00'+new_value
   z.append((t,v))
  assert z!=seq;return z
 good=adjust(c,b'cycles.ViewLayer.samples',b'32');p=assemble(good);assert comparison(p,old,CAP,10.)['new_sample_cap']==32
 checks={'expected_sample_metadata_positive':True}
 bads={'wrong_cap':assemble(adjust(c,b'cycles.ViewLayer.samples',b'31')),'wrong_frame':assemble(adjust(good,b'Frame',b'002')),'wrong_seed_telemetry':assemble(list(good[:-1])+[(b'tEXt',b'FakeSeed\x0017'),good[-1]])}
 idx=next(i for i,(t,v) in enumerate(good) if t==b'tEXt' and v.startswith(b'cycles.ViewLayer.samples\x00'));x=list(good);x.insert(idx,x[idx]);bads['duplicate_samples']=assemble(x);x=list(good);x.pop(idx);bads['missing_samples']=assemble(x)
 for k,b in bads.items():
  try:comparison(b,old,CAP,10.)
  except (AssertionError,ValueError,TypeError,IndexError):checks[k+'_rejected']=True
  else:raise AssertionError(k)
 h=exr_header((EXR_REF/'angular-combined-0001.exr').read_bytes());assert h['pixel_type']=='FLOAT32'
 a=np.zeros((320,320,4),np.float32);a[0,0,:3]=[.125,.25,.5];a[-1,-1,:3]=[.375,.5,.625];a[:,:,3]=1;mm=np.ones((320,320),bool);z=read_linear_raw(a,mm);assert z['rgb_range']==[0,.625]
 # Positive known bottom-up→upper orientation fixture, and scene-linear luminance without display transform.
 bottom=a[::-1].copy();assert np.array_equal(bottom[::-1],a) and np.allclose(a[0,0,:3]@np.array([.2126,.7152,.0722]),.241475)
 checks.update(EXR_existing_header=True,raw_float_bottom_up_exact=True,linear_known_luma_exact=True)
 for k,x in [('wrong_shape',a[:16]),('wrong_dtype',a.astype(float)),('nan',a.copy()),('negative',a.copy()),('alpha',a.copy())]:
  if k=='nan':x[0,0,0]=np.nan
  if k=='negative':x[0,0,0]=-.1
  if k=='alpha':x[0,0,3]=0
  try:read_linear_raw(x,mm)
  except (AssertionError,ValueError,TypeError,IndexError):checks[k+'_raw_rejected']=True
  else:raise AssertionError(k)
 # Actual first stopped capture: compare old16 metadata and explicit operator wall from immutable log.
 cap=(S32_ORIG/'A-+1-s17.png').read_bytes();log=(S32_ORIG/'actual.log').read_text()
 assert 'Time: 00:07.94 (Saving: 00:00.45)' in log
 w=7.94;result=comparison(cap,old,CAP,w);assert result['capture_overhead_s']==.06 and result['new_times']['RenderTime']=='7.49'
 try:validate(chunks(cap))
 except AssertionError:checks['same_capture_rejected_by_original_no_compositor']=True
 else:raise AssertionError('old comparator was loosened')
 checks['actual_capture_time_and_metadata_exact']=True
 cc=chunks(cap)
 def change(key,val):
  o=[(t,key+b'\x00'+val) if t==b'tEXt' and v.startswith(key+b'\x00') else (t,v) for t,v in cc];assert o!=cc;return assemble(o)
 for name,key,val in [('bad_internal_sum',DURATION[2],b'00:07.00'),('outer_before_inner',DURATION[0],b'00:07.40'),('outer_after_wall',DURATION[0],b'00:08.10'),('bad_format',DURATION[0],b'00:07.490'),('bad_range',DURATION[0],b'02:01.00'),('nonfinite_text',DURATION[0],b'NaN'),('wrong_scene',b'Scene',b'Other'),('wrong_timecode',b'Time',b'00:00:00:02'),('wrong_camera',b'Camera',b'Other'),('wrong_samples',b'cycles.ViewLayer.samples',b'16')]:
  try:comparison(change(key,val),old,CAP,w)
  except (AssertionError,TypeError,ValueError):checks[name+'_rejected']=True
  else:raise AssertionError(name)
 for name,x in [('zero_wall',0.),('too_big_wall',121.),('nan_wall',float('nan')),('too_short_wall',7.30)]:
  try:comparison(cap,old,CAP,x)
  except (AssertionError,ValueError):checks[name+'_rejected']=True
  else:raise AssertionError(name)
 bad=bytearray(cap);bad[-1]^=1
 try:comparison(bytes(bad),old,CAP,w)
 except AssertionError:checks['crc_corrupt_capture_rejected']=True
 else:raise AssertionError('crc')
 # Existing exact old16 helper still rejects a valid one-pixel change (not a sampling comparison).
 im=Image.open(io.BytesIO(old));arr=np.asarray(im).copy();arr[0,0,0]^=1;buf=io.BytesIO();Image.fromarray(arr,mode=im.mode).save(buf,format='PNG');changed=[x for x in chunks(buf.getvalue()) if x[0]==b'IDAT']
 z=[];done=False
 for x in chunks(old):
  if x[0]==b'IDAT':
   if not done:z.extend(changed);done=True
  else:z.append(x)
 altered=assemble(z);assert np.count_nonzero(image_rgba(altered)!=image_rgba(old))==1 and not exact(altered,old)[0];checks['old_exact_pixel_negative_still_rejected']=True
 # Existing actual EXR and raw readback verified with immutable hashes and valid opaque body.
 raw=(S32_ORIG/'linear-A-+1-s17-0001.exr').read_bytes();hdr=exr_header(raw);assert hdr['source_sha256']==PRIOR[S32_ORIG/'linear-A-+1-s17-0001.exr']
 arr=np.load(S32_ORIG/'linear-A-+1-s17.npy',allow_pickle=False);mm=np.load(S32_ORIG/'mask-preflight.npz',allow_pickle=False)['positive'];ar=read_linear_raw(arr,mm);assert ar['sha']=='9bd4063085f8e67c7c745e2cb24d8d0d1215aa1b02efab680c8afc1ff5a96127'
 checks['actual_EXR_and_raw_verified']=True
 assert all(checks.values());return checks
