import json
import struct
from collections import Counter
import numpy as np
import pytest

from propmesh.earthenware import generate_earthenware_jar
from propmesh import mesh_to_glb_bytes

@pytest.mark.parametrize("seed,segments",[(0,48),(42,160),(2**32-1,192)])
def test_jar_closed_surface_and_real_cavity(seed,segments):
    m=generate_earthenware_jar(seed=seed,segments=segments)
    v=m.vertices.astype(np.float64); f=m.faces.astype(np.int64)
    assert np.isfinite(v).all() and v[:,1].min()==0
    assert np.all((np.array(m.dimensions_m)>.18)&(np.array(m.dimensions_m)<.25))
    n=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]])
    assert np.linalg.norm(n,axis=1).min()>0
    signed=np.einsum('ij,ij->i',v[f[:,0]],n).sum()/6
    assert .00035<signed<.0012
    directs=Counter(map(tuple,np.vstack((f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]))))
    assert all(count==1 and directs[(b,a)]==1 for (a,b),count in directs.items())
    assert len(v)-len(directs)//2+len(f)==2
    assert np.allclose(np.linalg.norm(m.normals,axis=1),1.,rtol=0.,atol=1e-6)
    # There is no polygon filling the mouth: the only axis vertices are the
    # exterior and interior bottom fan points.
    axis=np.flatnonzero((v[:,0]==0)&(v[:,2]==0))
    assert len(axis)==2 and v[axis,1].max()<.009
    assert np.all(m.emissive==0)

@pytest.mark.parametrize("value",[-1,2**32,True,1.1,float('nan'),"2"])
def test_invalid_seed(value):
    with pytest.raises(ValueError):generate_earthenware_jar(seed=value)

@pytest.mark.parametrize("value",[47,193,True,160.0,float('nan'),"160"])
def test_invalid_resolution(value):
    with pytest.raises(ValueError):generate_earthenware_jar(segments=value)

def test_deterministic_glb_and_pigment_changes():
    a=generate_earthenware_jar(seed=7,segments=48); b=generate_earthenware_jar(seed=7,segments=48)
    c=generate_earthenware_jar(seed=8,segments=48)
    buf=mesh_to_glb_bytes(a,surface_materials=True)
    assert buf==mesh_to_glb_bytes(b,surface_materials=True)
    assert buf!=mesh_to_glb_bytes(c,surface_materials=True)
    n,kind=struct.unpack_from('<II',buf,12)
    assert kind==0x4e4f534a
    scene=json.loads(buf[20:20+n])
    assert len(scene['meshes'][0]['primitives'])==1
    p=scene['meshes'][0]['primitives'][0]
    assert scene['accessors'][p['indices']]['count']==3*a.face_count
    assert not np.array_equal(a.colors,c.colors)
