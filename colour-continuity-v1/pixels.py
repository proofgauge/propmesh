"""sRGB PNG and scene-linear RGB(A) OpenEXR. Measurements use linear D65 RGB."""
import numpy as np
from PIL import Image
import png
from pathlib import Path

Y=np.array([.2126,.7152,.0722],np.float32)
XYZ=np.array([[.4124564,.3575761,.1804375],[.2126729,.7151522,.072175],[.0193339,.119192,.9503041]],np.float32)
def linear(v):
    return np.where(v<=.04045,v/12.92,((v+.055)/1.055)**2.4)

def encode(v):
    v=np.clip(v,0,1)
    return np.where(v<=.0031308,12.92*v,1.055*v**(1/2.4)-.055)

def lab(v):
    a=(np.asarray(v) @ XYZ.T)/np.array([.95047,1,1.08883],np.float32)
    k=6/29
    x,y,z=np.moveaxis(np.where(a>k**3,np.cbrt(a),a/(3*k*k)+4/29),-1,0)
    return np.stack([116*y-16,500*(x-y),200*(y-z)],axis=-1)

def delta(a,b):
    return np.linalg.norm(lab(a)-lab(b),axis=-1)

def read(path):
    path=Path(path)
    ext=path.suffix.lower()
    if ext=='.exr':
        import OpenEXR
        source=OpenEXR.File(str(path))
        if len(source.parts)!=1:raise ValueError('Expected a single EXR part')
        ch=source.channels()
        if set(ch) not in ({'RGB'},{'RGBA'}):raise ValueError('Expected RGB or RGBA without extra layers')
        a=next(iter(ch.values())).pixels.astype('f')
        if not np.isfinite(a).all():raise ValueError('Nonfinite image')
        return a[...,:3],a[...,3:] if a.shape[-1]==4 else None,32
    if ext!='.png':raise ValueError('PNG or EXR required')
    with path.open('rb') as f:
        header=f.read(26)
    if header[:8]!=b'\x89PNG\r\n\x1a\n' or header[25] not in (2,6) or header[24] not in (8,16):
        raise ValueError('Expected an 8 or 16 bit RGB or RGBA PNG')
    bits=header[24]
    if bits==16:
        w,h,data,info=png.Reader(filename=str(path)).read()
        a=np.vstack([np.asarray(row,np.uint16) for row in data]).reshape(h,w,info['planes'])
    else:
        with Image.open(path) as im:a=np.asarray(im)
    a=a.astype('f')/((1<<bits)-1)
    return linear(a[...,:3]),a[...,3:] if a.shape[-1]==4 else None,bits

def write(path,rgb,alpha,bits):
    if bits==32:
        import OpenEXR
        d={'RGB':np.ascontiguousarray(rgb,'f')} if alpha is None else {'RGBA':np.dstack([rgb,alpha]).astype('f')}
        OpenEXR.File({},d).write(str(path))
        return
    a=encode(rgb)
    if alpha is not None:a=np.dstack([a,alpha])
    a=np.rint(np.clip(a,0,1)*((1<<bits)-1)).astype('u1' if bits==8 else 'uint16')
    if bits==8:Image.fromarray(a).save(path,compress_level=2)
    else:
        h,w,n=a.shape
        with open(path,'wb') as f:
            png.Writer(w,h,bitdepth=16,alpha=n==4,greyscale=False).write(f,a.reshape(h,w*n))

def coeffs(ev,lift,warm):
    return np.exp2(np.array([ev+warm,ev,ev-warm]))-lift,float(lift)

def grade(a,controls):
    mult,offset=coeffs(*controls)
    return np.maximum(a*mult.astype('f')+offset,0)

def cube(path,controls,limit=1.,n=17):
    # Keep extrapolated negative vertices until after interpolation.
    s=np.linspace(0,limit,n)
    b,g,r=np.meshgrid(s,s,s,indexing='ij')
    rgb=np.stack([r,g,b],axis=-1).reshape(-1,3)
    scale,offset=coeffs(*controls)
    with open(path,'w') as f:
        f.write(f'LUT_3D_SIZE {n}\nDOMAIN_MIN 0 0 0\nDOMAIN_MAX {limit} {limit} {limit}\n')
        np.savetxt(f,rgb*scale+offset,fmt='%.9f')
