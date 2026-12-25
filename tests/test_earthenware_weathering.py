import io,json,struct
import numpy as np
import pytest
from PIL import Image
from propmesh.earthenware_pbr import mesh_to_earthenware_pbr_glb
from propmesh.earthenware_weathering import mesh_to_earthenware_weathered_glb,_pigment_roughness

def parse(raw):
 assert raw[:4]==b'glTF'
 n,kind=struct.unpack_from('<II',raw,12);assert kind==0x4E4F534A
 doc=json.loads(raw[20:20+n]);m,k=struct.unpack_from('<II',raw,20+n);assert k==0x004E4942
 return doc,raw[28+n:28+n+m]
def blob(doc,bin,i):
 view=doc['bufferViews'][i];start=view.get('byteOffset',0)
 return bin[start:start+view['byteLength']]
def attr_bytes(doc,bin,key):
 attrs=doc['meshes'][0]['primitives'][0]['attributes'];a=doc['accessors'][attrs[key]]
 return blob(doc,bin,a['bufferView'])
def test_opt_in_geometry_and_normal_bit_exact():
 args=dict(seed=42,segments=64,resolution=512)
 d0,b0=parse(mesh_to_earthenware_pbr_glb(**args,desert_finish=True))
 d1,b1=parse(mesh_to_earthenware_weathered_glb(**args))
 for key in ('POSITION','NORMAL','TEXCOORD_0','TANGENT'):
  assert attr_bytes(d0,b0,key)==attr_bytes(d1,b1,key)
 a0=d0['accessors'][d0['meshes'][0]['primitives'][0]['indices']]
 a1=d1['accessors'][d1['meshes'][0]['primitives'][0]['indices']]
 assert blob(d0,b0,a0['bufferView'])==blob(d1,b1,a1['bufferView'])
 assert blob(d0,b0,d0['images'][0]['bufferView'])==blob(d1,b1,d1['images'][0]['bufferView'])
 assert np.all(np.frombuffer(attr_bytes(d1,b1,'COLOR_0'),dtype='<f4')==1.)
 mat=d1['materials'][0]['pbrMetallicRoughness']
 assert mat['metallicFactor']==0. and mat['roughnessFactor']==1.
 assert mat['baseColorTexture']['index']==1 and mat['metallicRoughnessTexture']['index']==2
 assert len(d1['images'])==3
 old_linear=np.frombuffer(attr_bytes(d0,b0,'COLOR_0'),dtype='<f4').reshape(-1,3).astype(np.float64).mean(0)
 with Image.open(io.BytesIO(blob(d1,b1,d1['images'][1]['bufferView']))) as im:
  enc=np.asarray(im,dtype=np.float64)/255
 lin=np.where(enc<=.04045,enc/12.92,((enc+.055)/1.055)**2.4)
 assert np.max(np.abs(lin.mean(axis=(0,1))-old_linear))<.001
 with Image.open(io.BytesIO(blob(d1,b1,d1['images'][2]['bufferView']))) as im:
  mr=np.asarray(im)
 assert mr.shape==(512,512,3) and (mr[:,:,2]==0).all() and mr[:,:,1].min()>=209 and mr[:,:,1].max()<=250
def test_seed_determinism_and_independent_pigment():
 args=dict(seed=123,segments=48,resolution=512)
 a=mesh_to_earthenware_weathered_glb(**args);b=mesh_to_earthenware_weathered_glb(**args)
 assert a==b
 albedo,mr,col,rough,pale,dark=_pigment_roughness(123,512)
 assert np.isfinite(col).all() and .82<=rough.min()<=rough.max()<=.98
 assert np.count_nonzero(pale)>0 and np.count_nonzero(dark)>0 and not ((pale>0)&(dark>0)).any()
 assert col.min()>=0 and col.max()<=1
 assert _pigment_roughness(124,512)[0]!=albedo
@pytest.mark.parametrize('kwargs',[{'seed':True},{'seed':-1},{'segments':47},{'segments':193},{'resolution':256},{'resolution':1024.0}])
def test_invalid_input(kwargs):
 with pytest.raises(ValueError):mesh_to_earthenware_weathered_glb(**kwargs)
