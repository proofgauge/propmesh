"""Fixed BNR1 own asset parser and contract; no general importer change."""
from pathlib import Path
import hashlib,struct,json
import numpy as np
OUT=Path(__file__).resolve().parent
ROOT=OUT.parent
BEST=ROOT/'propmesh-shoulder-private-20261225'
ASSET=BEST/'shoulder.glb'
BASE=ROOT/'propmesh-rim-review/base.glb'
FIELDS=ROOT/'propmesh-macro-finishing-private-20261225/fields.npz'
CAMERA=BEST/'camera.json'
ORIGINAL=ROOT/'propmesh-blender-normal-adapter-private-20261225'
CONT=ROOT/'propmesh-blender-normal-adapter-continuation-private-20261225'
CACHED=ROOT/'propmesh-blender-normal-adapter-cached-pair-private-20261225'
CAMERA_RUN=ROOT/'propmesh-blender-normal-adapter-camera-continuation-private-20261225'
TIME_PREFLIGHT=ROOT/'propmesh-blender-normal-adapter-time-metadata-preflight-corrected-private-20261225'
TIME_HELPER=OUT/'png_time_gate.py'
TIME_HELPER_SHA='0d667c4808d75431fe429b4f83824b5ff07129859aa0724d2b462393c9fc246e'
OLD=ROOT/'propmesh-lower-compare-private-20261225'
CMP=ROOT/'propmesh-ring-phase-private-20261225/pngcheck.py'
SHA=lambda a:hashlib.sha256(a).hexdigest()
FILE=lambda p:SHA(p.read_bytes())
LOCK={
 CACHED/'PLAN.md':'d6bc96cdef0db3f5411f9920a4dd87179dadbab0ade3e97f4d4f5c7ab77ba89c',
 CACHED/'DIAGNOSIS.md':'a9ab7be2df48269d0b986b81fec920412fd0b1aa9909c0230b4be58509ea62fe',
 CONT/'CONTINUATION.md':'fe1d53ba1cbb724753271191ec19f2a725efc561ccddfcc059b79b87cfb35422',
 CONT/'SOURCE_SHA256.txt':'02321349731d3de9161d08f37fd2ac10d674fd8f369ac92a5721825c3c507cab',
 CONT/'source.log':'b65192349f1f74a8a2329b5feb6b86cc0fa2e82bf68e9d948994686e8f1b8a7c',
 CONT/'source-evidence.json':'3bbd5e735b7bf491e7e3cdefa2a7ea890be8461e90b8d9c82efef4ac99c0a649',
 CONT/'synthetic.log':'301688404955bb16b754b960b4aa701f1974fedbeecb1e3e1edf1e89ff82a92c',
 ORIGINAL/'PLAN.md':'6d964f9130c3f5db862aa60ea31636793c6318fc5103945a3f02cc5f065976e3',
 ORIGINAL/'SOURCE_SHA256.txt':'8408983fb2df3a57b93eaca6e2b0d494932a1abbf47ecd964e6e187ab45eee24',
 ORIGINAL/'source.log':'69cdfbed2c6badad05b192cfad0c6f85a920556ea8cc340a94e1292565672b34',
 ASSET:'1ce63031ec96d459b773bd6fb6964687f61707536069a204ca0fb2f3a3eb32ed',
 BASE:'59e72614bbba5702679280845525869614bb5cd48eb61b23468e048b21293814',
 FIELDS:'733343119a1bceb07211cfc01bc66a041fd11ba8c7150c6eb951823c12d885dd',
 CAMERA:'2f548d0a8cbbad8b9053827d894179b5433e66c589bfec7e7a287ac944bb26b8',
 BEST/'render.py':'3305cbb46e0bdf4db554b174d35b40c9b147dd576f5fcac8932ad32d4404bfd3',
 BEST/'shoulder-+1.png':'091fad586ffc9fc226002237411d6e2ca9ca8cb99e92b53063cc9473fde20413',
 BEST/'shoulder--1.png':'db7c8a4fc77299cc7f1253973ce51250697833a96a996f648f6410a23a15cb35',
 OLD/'contour-metrics.json':'3b9ce664e5ebb82b04cef42f804416000999aa72291983a782b44fd5fa1d8ecc',
 CMP:'201a83c95c530718afc9b43082430da00a1d4611583608867c26c6479de0f148'}
IMAGES={'procedural_clay_normal_ours':'9d13cd653b31ce0a7e9611908265cf88f3231e8abebf296b64a057964ee8848e',
'procedural_clay_pigment_ours':'1c9beae9e77e9d47ec7f73d4ef588ccb0ac8b9d30005b6cfa9476cecbcbc6f65',
'procedural_clay_matte_roughness_ours':'7dc3b9695305ac5aa00dfd4979c0b2abd86e690f8053afd894141db35d89d7e6'}
def locks():
 d={str(p.relative_to(ROOT)):FILE(p) for p in LOCK}
 assert all(d[str(p.relative_to(ROOT))]==s for p,s in LOCK.items())
 return d
PRIOR={
 CAMERA_RUN/'PLAN.md':'25c73922aada31d2542f759c285398e760c8166908257b21cffb1c1e67906927',
 CAMERA_RUN/'SOURCE_SHA256.txt':'077ce69138117fe1462e58b58d8dfb702f8749f477c316fa256f86a5b0cf1ef3',
 CAMERA_RUN/'A-+1.png':'e7014429838ec6b110245283ea949b850c0313da74edd962f8041dc0e4b71483',
 CAMERA_RUN/'actual.log':'7c4e27d4a1a6b5af9833bd976616586f21306b4e3051c548d9ddc4288797ec28',
 CAMERA_RUN/'render-evidence.json':'019943fddb3158cb6a2236528ce5321db5d617cea3ef1bef714e74aa83a29f27',
 CAMERA_RUN/'READBACK.md':'0f5aa052658ad49be1c2de7c6c5ef4c5bfe16071fe9376615bbd597e9f9066b3',
 CAMERA_RUN/'stored-aov-readback.json':'ccae0e6422eb441b4b754f86064cdbee26378f1e8bf0da6f81807acdabe17b26',
 CAMERA_RUN/'camera-preflight.json':'70eb6bbb777f132d383e1b5eb804e3d19ea94e0a61c8cfa0b286e1fce6a80a55',
 TIME_PREFLIGHT/'PLAN.md':'08b13d3b6deb1efbaab6a2a4d42b789d9a7c54cd5976fb6a3cead05885e0400e',
 TIME_PREFLIGHT/'CONTINUATION.md':'c37d0e1b5f88953239947dbc9166c9a38a6369a643576c8fb891dc130bf4afe4',
 TIME_PREFLIGHT/'SOURCE_SHA256.txt':'325720e580150950552114e7b25b1bcaf0a811f3fc8609819bd8eb606d324aaa',
 TIME_PREFLIGHT/'preflight-evidence.json':'633f1b926b6456e8ecbd81025b39b684d2a3445326f9333d11f7a4223d62a7e5',
 TIME_PREFLIGHT/'png_time_gate.py':TIME_HELPER_SHA,
 TIME_HELPER:TIME_HELPER_SHA,
 CACHED/'SOURCE_SHA256.txt':'ba4c83627211e6122f2578fb7d816eba8111d7cc4557e20ebb0be9ecd6920e43',
 CACHED/'source-evidence.json':'c86fd6bfac0ee1e62981a4ef09e83e959e548272f685bf5a98c208196bb2f5fa',
 CACHED/'import-preflight.json':'2ea051f19df92b7a083969a893eb6983b2d0f67be8f27308378d3ad20f2500d9',
 CACHED/'synthetic-evidence.json':'4d1a7e3da487baa8a8708f34d1c29eef404c46635b4a0664ce2872d150471a35',
 CACHED/'synthetic-AOV-0001.exr':'ff399ad66fb63f49115f3837b167cced6326b5f23b5ae5d3c4c38538ab8dd178',
 CACHED/'synthetic.log':'41b866801bbfa566f5abc8c7f67b47913cbc8cd16f196773f7f6ca05e129c45d',
 CACHED/'actual.log':'39d132c773af1f7264f1c470b9b9c6d1aa916d9a6c0728ccec06172d91500e38',
 CACHED/'loop-source-+1.npz':'eed5051a226ebfd3f0c20bbde1c585d09ab295cd8d37b7f5ab9604af6a681476',
 BEST/'capture_camera.py':'b629a476d448d1a13ec47c965123b4c47971d7bc9d2d4e5a874311cea332e10f'
}
def prior_lock():
 assert all(FILE(p)==h for p,h in PRIOR.items())
 for line in (CACHED/'SOURCE_SHA256.txt').read_text().splitlines():
  h,p=line.split();assert FILE(CACHED/p)==h
 return {str(p.relative_to(ROOT)):h for p,h in PRIOR.items()}
def source_lock():
 prior_lock();assert FILE(TIME_HELPER)==TIME_HELPER_SHA
 for line in (OUT/'SOURCE_SHA256.txt').read_text().splitlines():
  h,p=line.split();assert FILE(OUT/p)==h,(p,'source changed')
def normalize(x):
 x=np.asarray(x,dtype=float);return x/np.linalg.norm(x,axis=-1,keepdims=True)
def angle(a,b):
 return np.degrees(np.arccos(np.clip(np.sum(normalize(a)*normalize(b),axis=-1),-1,1)))
def xyz(a):
 q=a[..., [0,2,1]].copy();q[...,1]*=-1;return q
def decode_indices(a,v,b,nv):
 assert a['type']=='SCALAR' and a['componentType']==5125
 assert isinstance(nv,int) and nv>0
 count=a['count'];aoff=a.get('byteOffset',0);voff=v.get('byteOffset',0);size=v['byteLength']
 assert all(type(x) is int for x in (count,aoff,voff,size))
 assert count>0 and count%3==0 and v['buffer']==0 and v.get('byteStride',4)==4
 assert aoff>=0 and voff>=0 and aoff%4==0 and voff%4==0 and aoff+4*count<=size and voff+size<=len(b)
 q=np.frombuffer(b,'<u4',offset=voff+aoff,count=count).reshape(-1,3).copy()
 assert q.shape==(count//3,3) and int(q.max())<nv
 return q
def parser_units():
 vals=np.array([99,0,2,1,1,2,3,98],dtype='<u4').tobytes();a={'componentType':5125,'type':'SCALAR','count':6,'byteOffset':4};v={'buffer':0,'byteOffset':0,'byteLength':len(vals)}
 good=decode_indices(a,v,vals,4);assert good.tolist()==[[0,2,1],[1,2,3]]
 assert np.array_equal(good,decode_indices(a,dict(v,byteStride=4),vals,4))
 assert np.array_equal(good,decode_indices(dict(a,byteOffset=0),dict(v,byteOffset=4,byteLength=24),vals,4))
 negatives=[
 ('non_multiple',dict(a,count=5),v,vals,4),('zero',dict(a,count=0),v,vals,4),('incorrect_type',dict(a,type='VEC3'),v,vals,4),
 ('incorrect_component',dict(a,componentType=5123),v,vals,4),('wrong_stride',a,dict(v,byteStride=8),vals,4),('wrong_buffer',a,dict(v,buffer=1),vals,4),
 ('unaligned',dict(a,byteOffset=2),v,vals,4),('negative_offset',dict(a,byteOffset=-4),v,vals,4),('span',a,dict(v,byteLength=24),vals,4),
 ('view_outside',a,dict(v,byteLength=100),vals,4),('invalid_vertex',a,v,vals,3),('missing_schema',{k:z for k,z in a.items() if k!='count'},v,vals,4)]
 for name,aa,vv,bb,n in negatives:
  try:decode_indices(aa,vv,bb,n)
  except (AssertionError,KeyError):pass
  else:raise AssertionError(name+' invalid index accepted')
 return {'index_positive_exact':True,'index_stride_positive_exact':True,'index_offset_positive_exact':True,**{name+'_rejected':True for name,*_ in negatives}}
def glb(path=ASSET):
 raw=path.read_bytes();n,t=struct.unpack_from('<II',raw,12);assert t==0x4e4f534a
 d=json.loads(raw[20:20+n]);m,t=struct.unpack_from('<II',raw,20+n);assert t==0x004e4942 and len(raw)==28+n+m
 b=raw[28+n:];pr=d['meshes'][0]['primitives'][0]
 assert pr['mode']==4 and pr['material']==0 and len(d['materials'])==1
 def rd(k,n,dt):
  a=d['accessors'][pr['indices'] if k=='indices' else pr['attributes'][k]];v=d['bufferViews'][a['bufferView']]
  return np.frombuffer(b,dt,offset=v.get('byteOffset',0)+a.get('byteOffset',0),count=a['count']*n).reshape(-1,n).copy()
 imgs={i['name']:b[v['byteOffset']:v['byteOffset']+v['byteLength']] for i in d['images'] for v in [d['bufferViews'][i['bufferView']]]}
 ia=d['accessors'][pr['indices']];iv=d['bufferViews'][ia['bufferView']];F=decode_indices(ia,iv,b,d['accessors'][pr['attributes']['POSITION']]['count'])
 mat=d['materials'][0];assert mat['normalTexture']['scale']==1 and d['images'][d['textures'][mat['normalTexture']['index']]['source']]['name']=='procedural_clay_normal_ours'
 assert {k:SHA(v) for k,v in imgs.items()}==IMAGES
 assert F.shape==(79360,3) and ia['count']==238080
 return dict(P=xyz(rd('POSITION',3,'<f4')),N=xyz(rd('NORMAL',3,'<f4')),T=xyz(rd('TANGENT',4,'<f4')[:,:3]),W=rd('TANGENT',4,'<f4')[:,3],UV=rd('TEXCOORD_0',2,'<f4'),F=F,imgs=imgs,material=mat,color=rd('COLOR_0',3,'<f4'))
def identity(w,actual,normal_sha,pixel_hash,expected_pixel_hash,glb_sha):
 return bool(glb_sha==LOCK[ASSET] and normal_sha==IMAGES['procedural_clay_normal_ours'] and pixel_hash==expected_pixel_hash and len(w)==238080 and np.array_equal(actual,-w))
def put(name,d):
 q=OUT/name; q.write_text(json.dumps(d,indent=2,allow_nan=False)); print(name,FILE(q),flush=True)
def require_keys(d,keys):
 assert isinstance(d,dict) and set(d)==set(keys),(list(d),list(keys))

SCHEMAS={
 'source':('inputs','h0_sha','normal_pixel_sha','slope_RMS','metrics','analytical_angles','gates','all_pass'),
 'synthetic':('source_sha','aov_sha','patches','gates','graphs','render_s','wall_s','all_pass'),
 'render':('inputs','source_sha','bounds_frozen_from_base','ortho_scale','renders','all_pass','wall_s','after_locks','loop_source_sha'),
 'render_row':('file','sign','variant','seconds','sha','baseline_non_time_IDAT_exact','baseline_timing_values','geometry_and_graph','scene','cache_before','cache_after','scene_after_equal'),
 'cache':('pointers','array_sha','array_equal','world_exact','images_exact','graph_exact','all_pass'),
 'evaluation':('views','raster_cases','lower_mean_A_B','gates','all_numeric','art'),
 'view':('control_decoded_exact','proxy_levels','broad','stats_A','stats_B','local_ratio','bands_ratio','local_gate','rgb_diff_RMS','source_visible_pixels')
}
def schema_units():
 out={}
 for name,keys in SCHEMAS.items():
  good={k:None for k in keys};require_keys(good,keys)
  for bad in ({k:None for k in keys[:-1]},dict(good,unexpected_key=None)):
   try:require_keys(bad,keys)
   except AssertionError:pass
   else:raise AssertionError(name+' accepted wrong summary')
  out[name+'_complete_schema_controls']=True
 return out
