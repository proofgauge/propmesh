"""Optional pigment/roughness maps for the domestic earthenware jar.

Observations from Met 36.1.109 and neighboring Hierakonpolis desert-clay
catalogue photographs (viewed 2026-12-25). Surface is not a scan. All sizes,
fractions and colors are authored estimates; material flecks do not claim a
specific mineral or measured archaeological recipe. No copied textures,
photographs or baked highlights/shadows. This is separate from the existing
PBR exporter, with identical geometry and normal map.
"""
from __future__ import annotations
import io,json,struct
import numpy as np
from PIL import Image
from .earthenware_pbr import mesh_to_earthenware_pbr_glb
from .exporter import _pad4


def _pigment_roughness(seed:int,resolution:int,base_linear=None):
    rng=np.random.default_rng(seed ^ 0x7F22B9)
    width=.58  # authored nominal belly circumference; UV metric varies
    length=.52 # authored approximate inner+outer arc length
    fx=np.fft.rfftfreq(resolution,d=width/resolution)[None,:]
    fy=np.fft.fftfreq(resolution,d=length/resolution)[:,None]
    radius=np.hypot(fx,fy)
    def band(center,spread):
        f=np.fft.rfft2(rng.standard_normal((resolution,resolution)))
        w=np.exp(-.5*((radius-center)/spread)**2);w[0,0]=0.
        a=np.fft.irfft2(f*w,s=(resolution,resolution))
        return a/max(float(a.std()),1e-12)
    # Broad pigment mottling, then finer clay composition. Avoid assigning
    # either noise band the direction of a lamp or the orientation of a pit.
    broad=np.tanh(band(9.,6.))
    mottled=np.tanh(band(50.,25.))
    fine=band(190.,110.)
    # Preserve the mean linear pigment of the actual source GLB. The
    # generator's RGB values are authored sRGB and exporter already linearizes
    # vertex colors; treating them as linear made the first candidate pale.
    base=np.asarray([.39852428,.15755957,.06974396] if base_linear is None else base_linear,dtype=np.float64)
    albedo=base[None,None,:]*(1+.12*broad[...,None]+.075*mottled[...,None]+.026*np.tanh(fine)[...,None])
    # Rare color inclusions, independent of the normal-map pits. A white
    # mineral-like fleck is pigment, never a highlight. Color data only.
    # V2's evenly spaced pale pinpoints read as sprinkled salt in the
    # actual studio renders. This one candidate uses two inclusion scales
    # and spatially varying concentration, with weaker inclusion contrast.
    # It remains a material color pattern, not an artifact photo or shading.
    concentration=np.tanh(band(12.,6.))
    coarse=band(95.,42.)
    pale=np.clip((fine-(2.40+.45*concentration))/.70,0.,1.)
    coarse_pale=np.clip((coarse-3.0)/.75,0.,1.)
    pale=np.maximum(pale,.45*coarse_pale)
    dark=np.clip((-fine-(2.50-.35*concentration))/.70,0.,1.)
    pale=pale*pale*(3-2*pale);dark=dark*dark*(3-2*dark)
    dark=np.where(pale>0,0.,dark)
    albedo=albedo*(1-.34*pale[...,None]-.46*dark[...,None])
    albedo+=.34*pale[...,None]*np.array([.62,.48,.31])
    albedo+=.46*dark[...,None]*np.array([.15,.055,.025])
    albedo+=base-np.mean(albedo,axis=(0,1))
    albedo=np.clip(albedo,0.,1.)
    # GLTF base color texture interpreted as sRGB; values above are linear.
    srgb=np.where(albedo<=.0031308,12.92*albedo,1.055*albedo**(1/2.4)-.055)
    albedo8=np.rint(np.clip(srgb,0.,1.)*255).astype(np.uint8)
    # Matte gloss variation shares mottled pigment/pale fields, independent
    # of normal-height map; metallic channel zero, R unused.
    rough=np.clip(.92+.035*mottled+.020*np.tanh(band(170.,70.))-.03*pale,.82,.98)
    mr=np.zeros((resolution,resolution,3),np.uint8);mr[...,0]=255;mr[...,1]=np.rint(rough*255).astype(np.uint8)
    def to_png(a):
        out=io.BytesIO();Image.fromarray(a,'RGB').save(out,format='PNG',compress_level=5);return out.getvalue()
    return to_png(albedo8),to_png(mr),albedo,rough,pale,dark


def mesh_to_earthenware_weathered_glb(*,seed:int=42,segments:int=160,resolution:int=1024)->bytes:
    """Opt-in clay jar with procedural pigment/roughness, preserving geometry."""
    # The existing exporter performs strict validation of seed, segments and
    # texture resolution. It remains unchanged, including its previous bytes.
    raw=mesh_to_earthenware_pbr_glb(seed=seed,segments=segments,resolution=resolution,desert_finish=True)
    size,kind=struct.unpack_from('<II',raw,12)
    assert kind==0x4E4F534A
    doc=json.loads(raw[20:20+size])
    n,kind=struct.unpack_from('<II',raw,20+size)
    assert kind==0x004E4942
    payload=bytearray(raw[28+size:28+size+n])
    attr=doc['meshes'][0]['primitives'][0]['attributes']
    cv=doc['accessors'][attr['COLOR_0']]
    view=doc['bufferViews'][cv['bufferView']]
    assert cv['componentType']==5126 and cv['type']=='VEC3' and view['byteLength']==cv['count']*12
    # This new variant supplies color through albedo, not double-multiplication
    # with the old vertex pigment. Existing source GLB is not changed.
    off=view['byteOffset'];base=np.frombuffer(payload[off:off+view['byteLength']],dtype='<f4').reshape(-1,3).astype(np.float64).mean(axis=0)
    payload[off:off+view['byteLength']]=np.ones((cv['count'],3),dtype='<f4').tobytes()
    albedo,mr,*_=_pigment_roughness(seed,resolution,base)
    def add_image(data,name):
        while len(payload)%4:payload.append(0)
        off=len(payload);payload.extend(data)
        doc['bufferViews'].append({'buffer':0,'byteOffset':off,'byteLength':len(data)})
        doc['images'].append({'bufferView':len(doc['bufferViews'])-1,'mimeType':'image/png','name':name})
        doc['textures'].append({'source':len(doc['images'])-1,'sampler':0})
        return len(doc['textures'])-1
    a=add_image(albedo,'procedural_clay_pigment_ours')
    r=add_image(mr,'procedural_clay_matte_roughness_ours')
    mat=doc['materials'][0]
    mat['name']='earthenware_weathering_procedural'
    mrmat=mat['pbrMetallicRoughness']
    mrmat['baseColorTexture']={'index':a};mrmat['metallicRoughnessTexture']={'index':r}
    mrmat['roughnessFactor']=1.;mrmat['metallicFactor']=0.
    doc['buffers'][0]['byteLength']=len(payload)
    bb=_pad4(bytes(payload),b'\x00');js=_pad4(json.dumps(doc,separators=(',',':'),allow_nan=False).encode(),b' ')
    return struct.pack('<4sII',b'glTF',2,12+8+len(js)+8+len(bb))+struct.pack('<II',len(js),0x4E4F534A)+js+struct.pack('<II',len(bb),0x004E4942)+bb
