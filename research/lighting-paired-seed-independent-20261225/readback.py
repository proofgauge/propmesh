"""Independent actual S32 paired-seed saved-only PNG + EXR + body ROI readback. No renderer, original evaluator or producer."""
from pathlib import Path
from decimal import Decimal,localcontext
from datetime import datetime
import hashlib,json,time,math,re,zlib,struct,io
import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt,gaussian_filter
t0=time.monotonic();p=Path("propmesh-light-rig-paired-seed-capture-time-private-20261225");old=Path("propmesh-evaluation-light-rig-card-proxy-private-20261225");best=Path("propmesh-shoulder-private-20261225")
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
dig=lambda a:hashlib.sha256(a.tobytes()).hexdigest()
assert sha(p/'render-evidence.json')=='4274b8e2c07e38980af4279171310072b45f82dc4c880f8d3961699a9ea30610'
assert sha(p/'PLAN.md')=='4d2805f9f8795dca00e8ae4930598bd6cbba949cba0734b71ab58ec411288cb5'
assert 'assert meta==e' in (p/'evaluation.log').read_text() and not (p/'raw-per-gate.json').exists()
for l in (p/'SOURCE_SHA256.txt').read_text().splitlines():
 h,n=l.split();assert sha(p/n)==h
r=json.loads((p/'render-evidence.json').read_text());st=json.loads((p/'stage-preflight.json').read_text());prev=json.loads((old/'render-evidence.json').read_text());oldraw=json.loads((old/'raw-per-gate.json').read_text())
assert r['all_pass'] and len(r['renders'])==8 and r['wall_s']<=120 and not oldraw['all_numeric']
for n,k in [('render.py','source_sha'),('physical-preflight.json','preflight_sha'),('stage-preflight.json','stage_preflight_sha'),('sampling-preflight.json','sampling_preflight_sha'),('mask-preflight.npz','mask_sha')]:assert sha(p/n)==r[k]
assert sha(best/'camera.json')==r['camera_sha'] and sha(best/'shoulder.glb')==r['asset_sha']
for n,h in r['after_locks'].items():assert sha(Path(n))==h
# Strict fixed PNG parser with independent telemetry normalization.
times={b'Date',b'RenderTime',b'cycles.ViewLayer.total_time',b'cycles.ViewLayer.render_time',b'cycles.ViewLayer.synchronization_time'}
def png(path,samples,wall=None):
 data=path.read_bytes();assert data[:8]==b'\x89PNG\r\n\x1a\n';pos=8;seq=[];keyseen=set();tele={};idats=[];idat_idx=[];cnt=0
 while pos<len(data):
  n,k=struct.unpack_from('>I4s',data,pos);a=data[pos+8:pos+8+n];assert pos+n+12<=len(data) and zlib.crc32(k+a)==struct.unpack_from('>I',data,pos+8+n)[0];pos+=n+12
  if k==b'IDAT':
   idat_idx.append(cnt);idats.append(a)
   if len(idats)==1:seq.append((k,b'IDAT'))
  elif k==b'tEXt':
   assert a.count(b'\0')==1;key,v=a.split(b'\0');assert key not in keyseen;keyseen.add(key)
   if key in times:
    if key==b'Date':datetime.strptime(v.decode(),'%Y/%m/%d %H:%M:%S');tele[key]=v.decode()
    else:
     assert re.fullmatch(rb'\d{2}:[0-5]\d\.\d{2}',v);mm,ss=v.decode().split(':');vv=60*Decimal(mm)+Decimal(ss);assert 0<=vv<=120;tele[key]=vv
    seq.append((k,key))
   elif key==b'cycles.ViewLayer.samples':assert int(v)==samples;seq.append((k,key))
   else:seq.append((k,a))
  else:
   assert k!=b'tIME';seq.append((k,a))
  cnt+=1
  if k==b'IEND':assert pos==len(data)
 assert idat_idx==list(range(idat_idx[0],idat_idx[-1]+1)) and set(tele)==times and b'cycles.ViewLayer.samples' in keyseen
 assert seq[0][0]==b'IHDR' and seq[-1][0]==b'IEND' and struct.unpack('>IIBBBBB',seq[0][1])==(320,320,8,6,0,0,0)
 rt,tot,rend,sync=[tele[k] for k in (b'RenderTime',b'cycles.ViewLayer.total_time',b'cycles.ViewLayer.render_time',b'cycles.ViewLayer.synchronization_time')]
 assert min(rt,tot,rend)>0 and sync>=0 and abs(tot-rend-sync)<=Decimal('.03')
 if wall is None:assert abs(rt-tot)<=Decimal('.03')
 else:assert 0<wall<=120 and tot<=rt<=Decimal(str(wall))+Decimal('.03')
 with Image.open(io.BytesIO(data)) as im:assert im.mode=='RGBA';arr=np.array(im)
 return seq,{k.decode():str(v) for k,v in tele.items()},arr
# Independent EXR whole-file ZIP scanline decoding; no bpy or cv2.
def exr(path):
 b=path.read_bytes();assert struct.unpack_from('<II',b,0)==(20000630,2)
 pos=8;attrs={}
 def cstr(p):
  j=b.index(0,p);return b[p:j].decode('ascii'),j+1
 while b[pos]:
  key,pos=cstr(pos);typ,pos=cstr(pos);n=struct.unpack_from('<I',b,pos)[0];pos+=4;assert key not in attrs and pos+n<=len(b);attrs[key]=(typ,b[pos:pos+n]);pos+=n
 pos+=1
 assert attrs['compression'][1]==b'\x03' and attrs['lineOrder'][1]==b'\0' and struct.unpack('<4i',attrs['dataWindow'][1])==(0,0,319,319) and struct.unpack('<4i',attrs['displayWindow'][1])==(0,0,319,319)
 chan=attrs['channels'][1];names=[];j=0;hinfo={}
 while chan[j]:
  k=chan.index(0,j);name=chan[j:k].decode();j=k+1;pt,pl,xs,ys=struct.unpack_from('<iB3xii',chan,j);j+=16;assert pt==2 and xs==ys==1;names.append(name);hinfo[name]=[pt,pl,xs,ys]
 assert names==['A','B','G','R'] and j==len(chan)-1
 out=np.empty((320,320,4),dtype='<f4');yrs=[];spans=[]
 for j in range(20):
  off=struct.unpack_from('<Q',b,pos+8*j)[0];y,n=struct.unpack_from('<ii',b,off);assert y%16==0 and 0<=y<=304 and off>=pos+160 and off+8+n<=len(b)
  payload=b[off+8:off+8+n];expected=16*320*4*4
  if n==expected:unpacked=payload
  else:
   a=zlib.decompress(payload);assert len(a)==expected
   pred=np.frombuffer(a,np.uint8).astype(np.int64);pred[1:]-=128;dec=np.cumsum(pred).astype(np.uint8)
   byte=np.empty_like(dec);byte[::2]=dec[:len(dec)//2];byte[1::2]=dec[len(dec)//2:];unpacked=byte
  out[y:y+16]=np.frombuffer(unpacked,dtype='<f4').reshape(16,4,320).transpose(0,2,1);yrs.append(y);spans.append((off,off+8+n))
 assert sorted(yrs)==list(range(0,320,16))
 spans.sort();assert spans[0][0]==pos+160 and spans[-1][1]==len(b) and all(x[1]==y[0] for x,y in zip(spans[:-1],spans[1:]))
 assert np.isfinite(out).all()
 return out[:,:,[3,2,1,0]].copy(order='C'),hinfo
raw=(best/"shoulder.glb").read_bytes();assert sha(best/"shoulder.glb")=="1ce63031ec96d459b773bd6fb6964687f61707536069a204ca0fb2f3a3eb32ed"
n,tag=struct.unpack_from("<I4s",raw,12);assert tag==b"JSON";doc=json.loads(raw[20:20+n]);nb,tag=struct.unpack_from("<I4s",raw,20+n);assert tag==b"BIN\0" and 28+n+nb==len(raw)
blob=memoryview(raw)[28+n:];prim=doc["meshes"][0]["primitives"][0];a=prim["attributes"]
def ac(ix,size,dt):
 d=doc["accessors"][ix];v=doc["bufferViews"][d["bufferView"]];return np.frombuffer(blob,dtype=dt,offset=v.get("byteOffset",0)+d.get("byteOffset",0),count=d["count"]*size).reshape(-1,size)
P0=ac(a["POSITION"],3,"<f4")[:,[0,2,1]].copy();P0[:,1]*=-1
uv0=ac(a["TEXCOORD_0"],2,"<f4");T0=ac(a["TANGENT"],4,"<f4");ix=ac(prim["indices"],1,"<u4").ravel()
def raster(P,L,cam):
 W=np.array(cam["view_matrix"]);v=P.astype(float)@W[:3,:3].T+W[:3,3]
 xy=np.column_stack([160+v[:,0]*320/cam["ortho_scale"],160-v[:,1]*320/cam["ortho_scale"]]);q=xy[L]
 lo=np.maximum(np.ceil(q.min(axis=1)-.5).astype(int),0);hi=np.minimum(np.floor(q.max(axis=1)-.5).astype(int),319)
 sz=np.maximum(hi-lo+1,0);count=sz[:,0]*sz[:,1];fi=np.repeat(np.arange(len(L)),count)
 idx=np.arange(len(fi))-np.repeat(np.cumsum(count)-count,count)
 px=lo[fi,0]+idx%sz[fi,0];py=lo[fi,1]+idx//sz[fi,0]
 d1=q[fi,1]-q[fi,0];d2=q[fi,2]-q[fi,0];r=np.column_stack([px+.5,py+.5])-q[fi,0]
 det=d1[:,0]*d2[:,1]-d1[:,1]*d2[:,0];ok=abs(det)>=1e-14
 fi,px,py,det,d1,d2,r=[z[ok] for z in (fi,px,py,det,d1,d2,r)]
 u=(r[:,0]*d2[:,1]-r[:,1]*d2[:,0])/det;t=(d1[:,0]*r[:,1]-d1[:,1]*r[:,0])/det;b=np.stack([1-u-t,u,t],axis=1)
 ok=b.min(axis=1)>=-1e-10;fi,px,py,b=[z[ok] for z in (fi,px,py,b)]
 dep=np.einsum("ij,ij->i",b,v[L[fi],2]);pi=py*320+px
 order=np.lexsort((fi,-dep,pi));ii=order[np.r_[True,np.diff(pi[order])!=0]]
 faces=np.full(320*320,-1,int);weights=np.zeros((320*320,3));faces[pi[ii]]=fi[ii];weights[pi[ii]]=b[ii]
 return faces.reshape(320,320),weights.reshape(320,320,3)


camera=json.loads((best/'camera.json').read_text());Y=np.array([.2126,.7152,.0722]);masks=np.load(p/'mask-preflight.npz',allow_pickle=False)
def roi(m,lo,hi,qlo,qhi,e=0):
 xx=np.arange(m.shape[1])[None,:];yy=np.arange(m.shape[0]);rows=np.where(m.any(axis=1))[0]
 left=np.argmax(m,axis=1);right=m.shape[1]-np.argmax(m[:,::-1],axis=1)-1
 q=(rows[-1]-yy)/(rows[-1]-rows[0]);f=(xx-left[:,None]+.5)/(right-left+1)[:,None]
 x=m&(f>=lo)&(f<=hi)&(q[:,None]>=qlo)&(q[:,None]<qhi)
 if e:x&=distance_transform_edt(m)>e
 return x
def lum(A):return A[:,:,:3].astype(float)@Y/255
def localstats(I,m):
 rows,cols=np.where(m);im=I[rows.min():rows.max()+1,cols.min():cols.max()+1,:3];mask0=m[rows.min():rows.max()+1,cols.min():cols.max()+1]
 nw=round(230*im.shape[1]/im.shape[0]);I2=np.asarray(Image.fromarray(im).resize((nw,230),Image.Resampling.LANCZOS));m2=np.asarray(Image.fromarray(mask0).resize((nw,230),Image.Resampling.NEAREST),bool)
 z=np.log(np.maximum(I2.astype(float)@Y/255,1e-5));idx=distance_transform_edt(~m2,return_distances=False,return_indices=True);z=z[tuple(idx)]
 z=z-gaussian_filter(z,12);a=[gaussian_filter(z,k) for k in [.5,1,2,4,8,16]]
 U=roi(m2,.2,.8,.22,.78,12);rr=lambda x:float(np.sqrt(np.mean(x[U]**2)))
 return np.array([rr(a[0]-a[3])]+[rr(a[j]-a[j+1]) for j in range(5)]),int(U.sum()),[230,nw]
def bandstat(A,m):
 z=lum(A); return [float(np.median(z[roi(m,.3,.7,l,u)])) for l,u in [(.12,.24),(.3,.42),(.48,.6),(.7,.8)]]
def broad_other(A,m,c):
 z=lum(A);U=roi(m,.2,.8,.22,.78,12);far=roi(m,.55,.8,.22,.78,12)
 return np.percentile(z[far],10)/c,(np.percentile(z[U],90)-np.percentile(z[U],10))/np.median(z[U])

def body_metric(A,B,m):
 medA,medB=bandstat(A,m),bandstat(B,m);aa,bb=medA[2],medB[2]
 rrA=medA[0]/aa;rrB=medB[0]/bb;upper=medB[-1]/bb;farA,spreadA=broad_other(A,m,aa);farB,spreadB=broad_other(B,m,bb)
 sa,na,shA=localstats(A,m);sb,nb,shB=localstats(B,m);ratio=sb/sa
 gate=dict(lower=rrB-rrA>=.04,notflat=rrB<=.88,mid=.85<=bb/aa<=1.15,upper=1<=upper<=1.35,far=farB>=.8*farA,spread=spreadB>=.65*spreadA,local=.90<=ratio[0]<=1.25,bands=bool(np.all((ratio[-2:]>=.85)&(ratio[-2:]<=1.25))))
 return dict(lower_A=rrA,lower_B=rrB,mid=bb/aa,upper=upper,far=farB/farA,spread=spreadB/spreadA,local=ratio[0],band=ratio[1:].tolist(),gates=gate)
def linear_stats(z,m):
 yy,xx=np.where(m);z0=z[yy.min():yy.max()+1,xx.min():xx.max()+1];mm=m[yy.min():yy.max()+1,xx.min():xx.max()+1];new=round(230*z0.shape[1]/z0.shape[0])
 z1=np.array(Image.fromarray(z0.astype(np.float32),mode='F').resize((new,230),Image.Resampling.BILINEAR),float);m1=np.array(Image.fromarray(mm).resize((new,230),Image.Resampling.NEAREST),bool)
 ix0=distance_transform_edt(~m1,return_indices=True,return_distances=False);z1=z1[tuple(ix0)];z1-=gaussian_filter(z1,12)
 gs=[gaussian_filter(z1,k) for k in [.5,1,2,4,8,16]]
 u=roi(m1,.2,.8,.22,.78,12);return [gs[j]-gs[j+1] for j in range(5)]+[gs[0]-gs[3]],u
def RMS(x):return float(np.sqrt(np.mean(x*x)))
def two(a,b,U):
 a=a[U];b=b[U];m=(a+b)/2;d=a-b;return dict(mean_signal=RMS(m),seed_delta_RMS=RMS(d),seed_RMS=[RMS(a),RMS(b)],mean_noise_RMS=RMS(d)/2,noise_mean_to_signal=RMS(d)/2/RMS(m),corr=float(np.corrcoef(a,b)[0,1]))
def bg(z,m):
 q=np.zeros_like(m);q[20:45,20:65]=True;q&=distance_transform_edt(~m)>12;f=z-gaussian_filter(z,.7);return RMS(f[q]),f[q]
results={};checks={}
for sign in (1,-1):
 sig=f'{sign:+d}';cam=camera['cameras'][str(sign)];fa,_=raster(P0,ix.reshape(-1,3),cam);m=fa>=0;assert np.array_equal(m,masks['positive' if sign==1 else 'negative'])
 wr={(z['variant'],z['seed']):z for z in r['renders'] if z['sign']==sign};op={z['variant']:z for z in prev['renders'] if z['sign']==sign};base=wr['A',17];display={};linear={}
 for (var,seed),e in wr.items():
  ctrl=op[var]
  assert e['baseline_old_physical_match'] and e['scene_after_equal'] and e['stage_after_equal'] and e['stage']==ctrl['stage']==wr[var,17]['stage']
  assert e['geometry_and_graph']==base['geometry_and_graph'] and e['cache_before']==e['cache_after']==base['cache_before']
  assert e['sampling']['seed']==seed and e['sampling']['max_samples']==32 and e['sampling']['settings']==base['sampling']['settings']
  assert e['capture']==base['capture'] and e['capture']['same_render_combined_to_native_and_EXR'] and e['capture']['format']['linear']=='Linear Rec.709'
  scene=e['invariant_scene'];bscene=base['invariant_scene'];assert all(scene[k]==bscene[k] for k in scene if k!='render')
  assert all(scene['render'][k]==bscene['render'][k] for k in scene['render'] if k!='seed')
  assert scene['render']['seed']==seed and scene['render']['samples']==32 and scene['render']['compositor'] and not scene['render']['denoise'] and scene['render']['device']=='CPU'
  assert scene['camera']==ctrl['invariant_scene']['camera'] and scene['world_nodes']==ctrl['invariant_scene']['world_nodes'] and scene['world_edges']==ctrl['invariant_scene']['world_edges']
  for wh in ('before','after'):
   rc=e["cache_"+wh];assert rc==json.loads((p/f'cache-{var}-{sig}-s{seed}-{wh}.json').read_text());assert rc['all_pass'] and all(rc['array_equal'].values()) and rc['world_exact'] and rc['images_exact'] and rc['graph_exact']
  fn=p/e['file'];assert sha(fn)==e['sha']
  a,ta,U=png(fn,32,e['seconds']);bb,tb,V=png(old/ctrl['file'],16);assert a==bb
  meta=e['metadata_control'];assert ta==meta['new_times'] and tb==meta['old_times'] and dig(U)==meta['decoded_rgba_sha'] and dig(V)==meta['old_decoded_rgba_sha']
  diff=U.astype(np.int32)-V.astype(np.int32)
  count=int(np.count_nonzero(diff));ss=int(np.sum(diff.astype(np.int64)**2,dtype=np.int64))
  assert count==meta['different_rgba_components']
  with localcontext() as ctx:
   ctx.prec=65;exact=(Decimal(ss)/Decimal(diff.size*255**2)).sqrt();correct=float(exact)
  naive=RMS(diff.astype(float)/255)
  ulp=(naive-meta['rms_rgba_difference'])/math.ulp(meta['rms_rgba_difference'])
  correct_ulp=(correct-meta['rms_rgba_difference'])/math.ulp(meta['rms_rgba_difference'])
  assert abs(ulp)<=1 and abs(correct_ulp)<=1
  ex=e['linear'];xp=p/ex['file'];np0=p/ex['array_file'];assert sha(xp)==ex['sha'] and sha(np0)==ex['array_file_sha']
  C0,ch=exr(xp);N0=np.load(np0,allow_pickle=False);assert N0.shape==(320,320,4) and N0.dtype=='float32' and ex['header']['channels']==ch
  # EXR scanline y increases from top for this writer; verify actual raw array.
  assert np.array_equal(C0,N0) and dig(C0)==ex['readback']['sha'] and np.all(C0[:,:,3]==1) and np.min(C0[:,:,:3])>=0
  checks[e['file']]=dict(integer_RGBA_square_sum=ss,diff_count=count,RMS_exact_decimal=str(exact),float_correctly_rounded=correct,numpy_recomputed=naive,stored=meta['rms_rgba_difference'],numpy_minus_stored_ulps=ulp,exact_round_minus_stored_ulps=correct_ulp,EXR_and_npy_all_409600_f32_bits_exact=bool(np.array_equal(C0.view(np.uint32),N0.view(np.uint32))),append_capture_time_overhead=meta['capture_overhead_s'],raw_sha=ex['sha'],png_sha=e['sha'])
  display[var,seed]=U;linear[var,seed]=C0[:,:,:3].astype(float)@Y
 metrics={str(seed):body_metric(display['A',seed],display['B',seed],m) for seed in (17,20261225)}
 fl={};mask0=None
 for key,z in linear.items():
  F,U=linear_stats(z,m);fl[key]=F
  if mask0 is None:mask0=U
  else:assert np.array_equal(mask0,U)
 bands={}
 mids={v:float(np.median((linear[v,17]+linear[v,20261225])[roi(m,.3,.7,.48,.60)]/2)) for v in ('A','B')}
 for j,k in enumerate(('0.5-1','1-2','2-4','4-8','8-16','0.5-4')):
  aa,ab=fl['A',17][j],fl['A',20261225][j];ba,bb=fl['B',17][j],fl['B',20261225][j]
  row=dict(A=two(aa,ab,mask0),B=two(ba,bb,mask0),paired=two(ba-aa,bb-ab,mask0))
  row['mid_normalized_signal_ratio']=row['B']['mean_signal']/mids['B']/(row['A']['mean_signal']/mids['A']);bands[k]=row
 blank={}
 for v in ('A','B'):
  _,aa=bg(linear[v,17],m);_,bb=bg(linear[v,20261225],m)
  blank[v]=dict(seed_hp_RMS=[RMS(aa),RMS(bb)],noise32=RMS(aa-bb)/np.sqrt(2),noise_mean=RMS(aa-bb)/2)
 bg_B=np.mean([bg(lum(display['B',seed]),m)[0] for seed in (17,20261225)])
 results[sig]=dict(per_seed=metrics,linear_pair_bands=bands,linear_mid=mids,blank_linear=blank,display_B_bg_32mean16ratio=bg_B/oldraw['views'][sig]['background_proxy_B'],mask_count=int(m.sum()),local_count=int(mask0.sum()))
print(json.dumps(dict(files=checks,views=results,wall_s=time.monotonic()-t0,actual_render_s=r['wall_s'],historical_evaluator_HOLD=True,scope='Independent saved-only numerical evaluation; original exact metadata comparator remains failed; finite paired noise diagnostics not multiple trial confidence or true MC signal'),indent=2,sort_keys=True,allow_nan=False,default=lambda x:x.item() if isinstance(x,np.generic) else (_ for _ in ()).throw(TypeError(type(x).__name__))))
