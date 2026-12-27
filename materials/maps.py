"""Lossless export and pre-integrated, period-preserving texture levels."""
import json
import os
from pathlib import Path
from dataclasses import asdict
import struct
import tempfile
import zlib
import numpy as np
from .fields import VERSION, Settings, generate


def png(path,values,depth=8):
    """Minimal RGB or grayscale PNG, with no external imaging library."""
    a=np.asarray(values)
    if not np.isfinite(a).all():
        raise ValueError('non-finite samples')
    data=np.rint(np.clip(a,0,1)*((1<<depth)-1)).astype('>u2' if depth==16 else 'u1')
    h,w=data.shape[:2]
    pixels=data.view('u1').reshape(h,-1)
    scan=np.empty((h,pixels.shape[1]+1),'u1')
    scan[:,0]=0
    scan[:,1:]=pixels
    def chunk(kind,s):
        return struct.pack('>I',len(s))+kind+s+struct.pack('>I',zlib.crc32(kind+s))
    stream=b'\x89PNG\r\n\x1a\n'
    stream+=chunk(b'IHDR',struct.pack('>IIBBBBB',w,h,depth,0 if data.ndim==2 else 2,0,0,0))
    stream+=chunk(b'IDAT',zlib.compress(memoryview(scan),1))+chunk(b'IEND',b'')
    atomic_write(path,stream)


def atomic_write(path,payload):
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as f:
        f.write(payload)
    os.replace(f.name,path)


def integrate(values,n):
    if len(values)==n:
        return values
    step=len(values)//n
    return values.reshape(n,step,n,step,-1).mean(axis=(1,3))


def levels(s):
    return (s.resolution,s.resolution//8,max(2,s.resolution//128))


def normal(p,settings):
    height=p[:,:,2]
    strength=.0005*settings.spec.depth*len(height)/settings.spec.period
    x=(np.roll(height,1,1)-np.roll(height,-1,1))*strength
    # Rows run downwards in a PNG. Positive tangent Y points upwards.
    y=(np.roll(height,-1,0)-np.roll(height,1,0))*strength
    scale=.5/np.sqrt(1+x*x+y*y)
    return np.stack([.5+x*scale,.5+y*scale,.5+scale],axis=-1)


def write(s,folder,full=False):
    folder=Path(folder)
    folder.mkdir(exist_ok=True,parents=True)
    color,p=generate(s)
    for i,n in enumerate(levels(s)):
        suffix='' if not i else '_'+str(i)
        rgb=color if i==0 else integrate(color**2.2,n)**(1/2.2)
        data=integrate(p,n)
        png(folder/('color'+suffix+'.png'),rgb)
        png(folder/('surface'+suffix+'.png'),data)
        if full and i==0:
            png(folder/'height.png',data[:,:,2],16)
            png(folder/'normal.png',normal(data,s))
            png(folder/'roughness.png',data[:,:,0])
            png(folder/'metallic.png',data[:,:,1])
    meta=dict(version=VERSION,key=s.key,settings=asdict(s),material=asdict(s.spec),
              tile_m=s.spec.period*s.scale,height_m=s.spec.depth*s.scale*.001,
              normal='OpenGL +Y',color='sRGB',surface=['roughness','metallic','height'],
              levels=levels(s))
    atomic_write(folder/'tile.json',json.dumps(meta,ensure_ascii=False,indent=2).encode())
    return folder


def cache(s,directory=None):
    home=Path(directory or os.environ.get('MATERIALS_CACHE') or Path(tempfile.gettempdir())/'propmesh-maps')
    folder=home/s.key
    if (folder/'tile.json').exists() and all((folder/(k+i+'.png')).exists()
                for k in ('color','surface') for i in ('','_1','_2')):
        return folder
    return write(s,folder)


def bake(name,directory,**kwargs):
    """Write seamless maps, physical dimensions and options to a directory."""
    return write(Settings(name,**kwargs),directory,True)
