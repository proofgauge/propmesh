import io
import json
import struct
import numpy as np
import pytest
from PIL import Image
from propmesh.earthenware import generate_earthenware_jar
from propmesh.earthenware_pbr import _surface_chart, _normal_texture,mesh_to_earthenware_pbr_glb
from propmesh.exporter import _srgb_to_linear

@pytest.mark.parametrize("seed,segments",[(0,48),(42,160),(2**32-1,192)])
def test_uv_unwrap_preserves_oriented_geometry_and_attribute_values(seed,segments):
    m=generate_earthenware_jar(seed=seed,segments=segments)
    chart,uv,tang,src,length=_surface_chart(m,segments)
    assert len(chart.faces)==len(m.faces) and length>.4
    assert np.array_equal(chart.vertices[chart.faces],m.vertices[m.faces])
    assert np.array_equal(chart.normals[chart.faces],m.normals[m.faces])
    assert np.array_equal(chart.colors[chart.faces],m.colors[m.faces])
    assert np.array_equal(chart.material_ids,m.material_ids)
    assert np.isfinite(uv).all() and uv.min()>=0 and uv.max()<=1
    assert np.all(np.isin(tang[:,3],(-1.,1.)))
    assert np.max(np.abs(np.sum(tang[:,:3]*chart.normals,axis=1)))<1e-6
    assert np.allclose(np.linalg.norm(tang[:,:3],axis=1),1,rtol=0,atol=1e-6)
    f=chart.faces;uvs=uv[f].astype(np.float64);a=uvs[:,1]-uvs[:,0];b=uvs[:,2]-uvs[:,0]
    d=a[:,0]*b[:,1]-a[:,1]*b[:,0]
    assert np.min(np.abs(d))>1e-9
    # Face tangent orientation matches explicit tangent.w. Fan caps planar.
    p=chart.vertices[f].astype(np.float64);e1=p[:,1]-p[:,0];e2=p[:,2]-p[:,0]
    bit=(-e1*b[:,0,None]+e2*a[:,0,None])/d[:,None]
    n=chart.normals[f[:,0]];t=tang[f[:,0]]
    assert np.sum(np.cross(n,t[:,:3])*t[:,3,None]*bit,axis=1).min()>0

def test_actual_embedded_texture_and_geometry_schema():
    res=512;seed=42;segments=48
    m=generate_earthenware_jar(seed=seed,segments=segments)
    chart,uv,tan,src,length=_surface_chart(m,segments)
    glb=mesh_to_earthenware_pbr_glb(seed=seed,segments=segments,resolution=res)
    assert glb==mesh_to_earthenware_pbr_glb(seed=seed,segments=segments,resolution=res)
    tag,ver,tl=struct.unpack_from('<4sII',glb)
    assert tag==b'glTF' and ver==2 and tl==len(glb)
    js,kind=struct.unpack_from('<II',glb,12);assert kind==0x4e4f534a
    doc=json.loads(glb[20:20+js]);blen,bkind=struct.unpack_from('<II',glb,20+js)
    assert bkind==0x004e4942 and blen%4==0
    binary=glb[28+js:]
    assert len(binary)==blen and 0<=len(binary)-doc['buffers'][0]['byteLength']<=3
    def get(i,dtype,dim):
        a=doc['accessors'][i];v=doc['bufferViews'][a['bufferView']]
        return np.frombuffer(binary,dtype=dtype,count=a['count']*dim,offset=v['byteOffset']).reshape(-1,dim)
    p=doc['meshes'][0]['primitives'][0];attrs=p['attributes']
    assert np.array_equal(get(attrs['POSITION'],'<f4',3),chart.vertices)
    assert np.array_equal(get(attrs['NORMAL'],'<f4',3),chart.normals)
    assert np.array_equal(get(attrs['COLOR_0'],'<f4',3),_srgb_to_linear(chart.colors))
    assert np.array_equal(get(attrs['TEXCOORD_0'],'<f4',2),uv)
    assert np.array_equal(get(attrs['TANGENT'],'<f4',4),tan)
    assert np.array_equal(get(p['indices'],'<u4',1).reshape(-1,3),chart.faces)
    mat=doc['materials'][0];assert mat['normalTexture']=={'index':0,'scale':1.0}
    assert mat['pbrMetallicRoughness']['metallicFactor']==0 and 'emissiveFactor' not in mat
    v=doc['bufferViews'][doc['images'][0]['bufferView']]
    png=binary[v['byteOffset']:v['byteOffset']+v['byteLength']]
    arr=np.asarray(Image.open(io.BytesIO(png)))
    raw,height,vec=_normal_texture(seed,length,res)
    assert png==raw and arr.shape==(res,res,3)
    assert np.isfinite(height).all() and np.linalg.norm(vec,axis=2).min()>.999999
    assert arr[:,:,2].min()>220
    assert doc['samplers'][0]['wrapS']==10497 and doc['samplers'][0]['wrapT']==10497

@pytest.mark.parametrize("bad",[0,256,4096,512.0,True,"512",None])
def test_resolution_rejects_without_texture_allocation(bad):
    with pytest.raises(ValueError):
        mesh_to_earthenware_pbr_glb(resolution=bad)

@pytest.mark.parametrize("bad",[0,1,"true",None,np.bool_(True)])
def test_desert_finish_rejects_nonboolean(bad):
    with pytest.raises(ValueError):
        mesh_to_earthenware_pbr_glb(desert_finish=bad)

def test_desert_finish_preserves_mesh_payload_and_changes_only_texture():
    def parse(glb):
        j=struct.unpack_from('<I',glb,12)[0]
        return json.loads(glb[20:20+j]),glb[28+j:]
    a,x=parse(mesh_to_earthenware_pbr_glb(seed=42,segments=48,resolution=512))
    b,y=parse(mesh_to_earthenware_pbr_glb(seed=42,segments=48,resolution=512,desert_finish=True))
    assert a['accessors']==b['accessors'] and a['materials']==b['materials']
    i=a['images'][0]['bufferView'];off=a['bufferViews'][i]['byteOffset']
    assert a['bufferViews'][:i]==b['bufferViews'][:i] and x[:off]==y[:off]
    assert x[off:]!=y[off:]
