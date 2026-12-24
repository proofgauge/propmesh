"""Opt-in GLB material grouping, real generated geometry, no render/network cost."""
from collections import Counter
from dataclasses import replace
import json
import struct

import numpy as np
import pytest

from propmesh import export_glb, generate_prop, mesh_to_glb_bytes
from propmesh.cli import main as cli_main
from propmesh.generator import MATERIALS
from propmesh.presets import PRESETS


def _parse(raw):
    magic, ver, total = struct.unpack_from("<4sII", raw)
    assert magic == b"glTF" and ver == 2 and total == len(raw)
    n, typ = struct.unpack_from("<II", raw, 12)
    assert typ == 0x4E4F534A and n % 4 == 0
    g = json.loads(raw[20:20+n])
    size, typ = struct.unpack_from("<II", raw, 20+n)
    assert typ == 0x004E4942 and size == len(raw) - 28 - n
    b = raw[28+n:]
    assert g["buffers"][0]["byteLength"] == len(b)
    return g, b


def _access(g, b, i):
    a = g["accessors"][i]
    v = g["bufferViews"][a["bufferView"]]
    n = 3 if a["type"] == "VEC3" else 1
    dt = "<f4" if a["componentType"] == 5126 else "<u4"
    start = v["byteOffset"] + a.get("byteOffset", 0)
    assert start % 4 == 0 and v["byteLength"] == 4*a["count"]*n
    arr = np.frombuffer(b, dtype=dt, offset=start, count=a["count"]*n)
    return arr.reshape(-1,n) if n > 1 else arr


def _linear(x):
    # Independent reference formula in float64, compared with float32 write.
    c = np.asarray(x, np.float64)
    return np.where(c <= .04045, c/12.92, ((c+.055)/1.055)**2.4)


@pytest.mark.parametrize("preset", list(PRESETS))
def test_opt_in_preserves_every_face_and_authored_material(preset):
    m = generate_prop(preset, seed=42, hue=.25, weathering=.4)
    originals = [x.tobytes() for x in (m.vertices,m.normals,m.colors,m.faces,m.material_ids,m.emissive)]
    legacy = mesh_to_glb_bytes(m)
    g,b = _parse(mesh_to_glb_bytes(m, surface_materials=True))
    assert len(g["meshes"][0]["primitives"]) >= len(np.unique(m.material_ids))
    assert np.array_equal(_access(g,b,0),m.vertices)
    assert np.array_equal(_access(g,b,1),m.normals)
    lin = _access(g,b,2)
    assert np.allclose(lin,_linear(m.colors),rtol=1e-6,atol=2e-7)
    expected = Counter()
    for f, mid in zip(m.faces,m.material_ids,strict=True):
        e = float(m.emissive[f[0]]) if m.emissive[f].max() > np.float32(.3) else 0.
        factor = tuple(float(v)*e for v in lin[f[0]]) if e else (0.,0.,0.)
        expected[(MATERIALS[mid][0],e,factor,*map(int,f))] += 1
    actual = Counter()
    for p in g["meshes"][0]["primitives"]:
        assert p["attributes"] == {"POSITION":0,"NORMAL":1,"COLOR_0":2}
        mat = g["materials"][p["material"]]
        name = mat["extras"]["sourceMaterial"]
        e = mat["extras"]["authoredLuminous"]
        fac = tuple(mat.get("emissiveFactor",[0.,0.,0.]))
        assert all(0 <= x <= 1 for x in fac)
        assert (e > 0) == ("emissiveFactor" in mat)
        assert mat["pbrMetallicRoughness"]["baseColorFactor"] == [1.,1.,1.,1.]
        for f in _access(g,b,p["indices"]).reshape(-1,3):
            actual[(name,e,fac,*map(int,f))] += 1
    assert actual == expected
    assert mesh_to_glb_bytes(m) == legacy
    assert originals == [x.tobytes() for x in (m.vertices,m.normals,m.colors,m.faces,m.material_ids,m.emissive)]
    old,_ = _parse(legacy)
    assert len(old["meshes"][0]["primitives"]) == 1


def test_different_hues_change_true_emission_not_geometry():
    m1 = generate_prop("torii-lantern",seed=3,hue=0)
    m2 = generate_prop("torii-lantern",seed=3,hue=.25)
    g1,b1 = _parse(mesh_to_glb_bytes(m1,surface_materials=True))
    g2,b2 = _parse(mesh_to_glb_bytes(m2,surface_materials=True))
    assert np.array_equal(_access(g1,b1,0),_access(g2,b2,0))
    assert [m.get("emissiveFactor") for m in g1["materials"]] != [m.get("emissiveFactor") for m in g2["materials"]]


def test_invalid_authored_data_rejected_before_output(tmp_path):
    m = generate_prop("torii-lantern")
    f = m.faces.copy();f[0,0] = m.vertex_count
    e = m.emissive.copy(); e[0] = np.nan
    color = m.colors.copy(); color[0,0] = np.nan
    normal = m.normals.copy(); normal[0] = 0
    pos = m.vertices.copy(); pos[0,0] = np.nan
    ids = m.material_ids.copy();ids[0] = len(MATERIALS)
    for bad in (replace(m,faces=f), replace(m,emissive=e),replace(m,colors=color),
                replace(m,normals=normal),replace(m,vertices=pos),replace(m,material_ids=ids)):
        with pytest.raises(ValueError):
            export_glb(bad,tmp_path/"not-created"/"bad.glb",surface_materials=True)
        assert not (tmp_path/"not-created").exists()
    glow = m.faces[np.flatnonzero(m.emissive[m.faces].max(axis=1)>np.float32(.3))[0]]
    e = m.emissive.copy();e[glow[0]]=0
    with pytest.raises(ValueError,match="uniform"):
        mesh_to_glb_bytes(replace(m,emissive=e),surface_materials=True)


def test_cli_surface_mode_and_obj_error(tmp_path):
    p = tmp_path/"surface.glb"
    assert cli_main(["export","--preset","torii-lantern","--surface-materials","-o",str(p)]) == 0
    g,_ = _parse(p.read_bytes())
    assert len(g["materials"]) > 1
    o = tmp_path/"no.obj"
    with pytest.raises(SystemExit) as error:
        cli_main(["export","--format","obj","--surface-materials","-o",str(o)])
    assert error.value.code == 2 and not o.exists()

def test_canonical_weak_accent_boundary_and_real_arrays(tmp_path):
    m = generate_prop("torii-lantern")
    f = m.faces[0]
    for e0, luminous in ((np.float32(.3),False),(np.nextafter(np.float32(.3),np.float32(1)),True)):
        e = np.full_like(m.emissive,e0)
        colors = np.broadcast_to(np.array([.2,.3,.4],np.float32),m.colors.shape).copy()
        g,_ = _parse(mesh_to_glb_bytes(replace(m,emissive=e,colors=colors),surface_materials=True))
        assert all(("emissiveFactor" in mat)==luminous for mat in g["materials"])
    for attr in ("vertices","normals","colors","emissive"):
        bad = getattr(m,attr).astype(np.complex64) + .01j
        with pytest.raises(ValueError, match="real finite"):
            mesh_to_glb_bytes(replace(m,**{attr:bad}),surface_materials=True)
    with pytest.raises(ValueError):
        mesh_to_glb_bytes(m,surface_materials="false")
    with pytest.raises(ValueError):
        export_glb(m,tmp_path/"invalid"/"a.glb",surface_materials="false")
    assert not (tmp_path/"invalid").exists()
