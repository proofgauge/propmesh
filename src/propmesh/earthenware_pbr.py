"""Optional self-contained glTF material research for the domestic jar.

Created procedurally, with no textures, scans, light or shadow copied from
the Met / Hierakonpolis Expedition references. Height and wavelength settings
are ours, not measured ceramics. Existing generic exporters are unchanged.
"""
from __future__ import annotations

import io
import json
import math
import struct
import numpy as np
from PIL import Image
from .earthenware import generate_earthenware_jar
from .generator import MeshData
from .exporter import mesh_to_glb_bytes, _pad4


def _surface_chart(mesh: MeshData, segments: int):
    """Detach UV seams and cap fans without changing any oriented geometry."""
    n=mesh.vertex_count
    rings=(n-2)//segments
    assert rings*segments+2==n
    body=mesh.vertices[:rings*segments].astype(np.float64).reshape(rings,segments,3)
    # Ring-path arclength, including the inner surface, is our V coordinate.
    arc=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(body,axis=0),axis=2).mean(axis=1))]
    length=float(arc[-1])
    uv=np.empty((n,2),np.float32)
    uv[:rings*segments,0]=np.tile(np.arange(segments)/segments,rings)
    uv[:rings*segments,1]=np.repeat(arc/length,segments)
    uv[-2:]=.5
    # A distinct tangent from the actual azimuthal and ringwise directions.
    tang=np.roll(body,-1,axis=1)-np.roll(body,1,axis=1)
    vdir=np.empty_like(body);vdir[1:-1]=body[2:]-body[:-2]
    vdir[0]=body[1]-body[0];vdir[-1]=body[-1]-body[-2]
    normals=mesh.normals[:rings*segments].astype(np.float64).reshape(rings,segments,3)
    tang=tang-normals*np.sum(normals*tang,axis=2,keepdims=True)
    tang/=np.linalg.norm(tang,axis=2,keepdims=True)
    w=np.where(np.sum(np.cross(normals,tang)*vdir,axis=2)<0,-1.,1.)
    tangent=np.vstack([np.c_[tang.reshape(-1,3),w.ravel()],np.zeros((2,4))]).astype(np.float32)

    # Ring-seam duplicates of j=0. The last two center vertices belong to
    # cap faces only; cap chart points are separated below.
    seam=np.arange(rings,dtype=np.int64)*segments
    source=list(range(n))+list(seam)
    uv_rows=list(uv)+[np.array([1.,uv[i,1]],np.float32) for i in seam]
    tangent_rows=list(tangent)+[tangent[i] for i in seam]
    face=mesh.faces.copy()
    cap_mask=(face>=n-2).any(axis=1)
    seam_faces=np.flatnonzero(~cap_mask & (face%segments==0).any(axis=1) & (face%segments==segments-1).any(axis=1))
    for i in seam_faces:
        for j in range(3):
            old=int(face[i,j])
            if old%segments==0:face[i,j]=n+old//segments

    # Cap center/fan chart: separate planar UV, same outward normal, same
    # exact source vertex. No new triangles or altered orientation.
    caps={}
    for i in np.flatnonzero(cap_mask):
        inside=int(n-1 in face[i]); key_prefix=inside
        for j in range(3):
            old=int(face[i,j]);key=(key_prefix,old)
            if key not in caps:
                caps[key]=len(source);source.append(old)
                px,_,pz=mesh.vertices[old]
                uv_rows.append(np.array([.5+px/.22,.5+pz/.22],np.float32))
                normal=mesh.normals[old].astype(np.float64)
                t=np.array([1.,0.,0.]);t-=normal*np.dot(t,normal)
                t/=np.linalg.norm(t)
                sign=-1. if np.dot(np.cross(normal,t),[0.,0.,1.])<0 else 1.
                tangent_rows.append(np.r_[t,sign].astype(np.float32))
            face[i,j]=caps[key]
    src=np.asarray(source,dtype=np.int64)
    chart=MeshData(mesh.vertices[src],face,mesh.normals[src],mesh.colors[src],mesh.emissive[src],
                   mesh.material_ids.copy(),mesh.part_count,mesh.preset,mesh.seed,mesh.dimensions_m)
    uva=np.asarray(uv_rows,dtype=np.float32);ta=np.asarray(tangent_rows,dtype=np.float32)
    # Unused original fan center vertices: valid unit tangents for accessor
    # even though no index refers to these two originals.
    ta[n-2]=ta[caps[(0,n-2)]]
    ta[n-1]=ta[caps[(1,n-1)]]
    assert np.array_equal(chart.vertices[chart.faces],mesh.vertices[mesh.faces])
    assert np.array_equal(chart.colors[chart.faces],mesh.colors[mesh.faces])
    return chart,uva,ta,src,length


def _normal_texture(seed:int, length:float, resolution:int=1024):
    """Periodic height slopes -> tangent-space normal map; no baked lighting."""
    if type(resolution) is not int or resolution not in (512,1024):
        raise ValueError("normal texture resolution must be 512 or 1024")
    width_m=.58  # ours: nominal circumference near belly; not exact neck metric.
    rng=np.random.default_rng(seed ^ 0x61A2FC)
    fy=np.fft.fftfreq(resolution,d=length/resolution)[:,None]
    fx=np.fft.rfftfreq(resolution,d=width_m/resolution)[None,:]
    radius=np.hypot(fx,fy)
    def band(center,spread):
        spectral=np.fft.rfft2(rng.standard_normal((resolution,resolution)))
        weights=np.exp(-.5*((radius-center)/spread)**2);weights[0,0]=0.
        z=np.fft.irfft2(spectral*weights,s=(resolution,resolution))
        return z/max(float(z.std()),1e-12)
    fine=band(320.,130.);coarse=band(102.,65.)
    pore=np.clip((-fine-1.05)/1.1,0.,1.);pore=pore*pore*(3-2*pore)
    height=.000024*fine+.000018*coarse-.000075*pore
    # Texture coordinates grow right/down as in glTF images.
    du=(np.roll(height,-1,axis=1)-np.roll(height,1,axis=1))*(resolution/(2*width_m))
    dv=(np.roll(height,-1,axis=0)-np.roll(height,1,axis=0))*(resolution/(2*length))
    vec=np.stack((-du,-dv,np.ones_like(du)),axis=2)
    vec/=np.linalg.norm(vec,axis=2,keepdims=True)
    packed=np.rint(np.clip(vec*.5+.5,0.,1.)*255).astype(np.uint8)
    out=io.BytesIO();Image.fromarray(packed,'RGB').save(out,format='PNG',compress_level=5)
    return out.getvalue(),height,vec


def mesh_to_earthenware_pbr_glb(*, seed:int=42, segments:int=160, resolution:int=1024)->bytes:
    """Opt-in jar-only GLB with generated, embedded normal texture and UVs."""
    if type(resolution) is not int or resolution not in (512,1024):
        raise ValueError("normal texture resolution must be 512 or 1024")
    mesh=generate_earthenware_jar(seed=seed,segments=segments)
    chart,uv,tang,_,length=_surface_chart(mesh,segments)
    raw=mesh_to_glb_bytes(chart,surface_materials=True)
    json_size,kind=struct.unpack_from('<II',raw,12)
    assert kind==0x4E4F534A
    doc=json.loads(raw[20:20+json_size]);n,kind=struct.unpack_from('<II',raw,20+json_size)
    assert kind==0x004E4942
    payload=bytearray(raw[28+json_size:28+json_size+n])
    def view(blob:bytes, target=None)->int:
        while len(payload)%4:payload.append(0)
        offset=len(payload);payload.extend(blob)
        out={'buffer':0,'byteOffset':offset,'byteLength':len(blob)}
        if target is not None:out['target']=target
        doc['bufferViews'].append(out)
        return len(doc['bufferViews'])-1
    def accessor(a:np.ndarray,typ):
        vi=view(np.ascontiguousarray(a,dtype='<f4').tobytes(),34962)
        doc['accessors'].append({'bufferView':vi,'componentType':5126,'count':len(a),'type':typ})
        return len(doc['accessors'])-1
    attrs=doc['meshes'][0]['primitives'][0]['attributes']
    attrs['TEXCOORD_0']=accessor(uv,'VEC2');attrs['TANGENT']=accessor(tang,'VEC4')
    png,_,_=_normal_texture(seed,length,resolution)
    im=view(png)
    doc['images']=[{'bufferView':im,'mimeType':'image/png','name':'procedural_clay_normal_ours'}]
    doc['samplers']=[{'magFilter':9729,'minFilter':9987,'wrapS':10497,'wrapT':10497}]
    doc['textures']=[{'source':0,'sampler':0}]
    mat=doc['materials'][0];mat['normalTexture']={'index':0,'scale':1.0}
    mat['name']='earthenware_matte_procedural'
    doc['buffers'][0]['byteLength']=len(payload)
    bin_blob=_pad4(bytes(payload),b'\x00')
    js=_pad4(json.dumps(doc,separators=(',',':'),allow_nan=False).encode('utf-8'),b' ')
    return struct.pack('<4sII',b'glTF',2,12+8+len(js)+8+len(bin_blob))+struct.pack('<II',len(js),0x4E4F534A)+js+struct.pack('<II',len(bin_blob),0x004E4942)+bin_blob
