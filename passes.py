"""Read the uncompressed, single-part, full-float scanlines emitted by Cycles."""
from pathlib import Path
import json
import os
import struct
import zipfile
import numpy as np


def cstr(f):
    a=bytearray()
    while True:
        c=f.read(1)
        if not c:
            raise ValueError('Incomplete header')
        if c==b'\0':
            return a.decode()
        a+=c


def read(path):
    import io
    with open(path,'rb') as f:
        magic,flags=struct.unpack('<II',f.read(8))
        if magic!=20000630 or flags&0x1a00:
            raise ValueError('Need a flat, single-part OpenEXR')
        info={}
        while name:=cstr(f):
            field_type=cstr(f)
            n=int.from_bytes(f.read(4),'little')
            info[name]=f.read(n)
        if info['compression']!=b'\0':
            raise ValueError('Use exr_codec=NONE')
        records=io.BytesIO(info['channels'])
        names=[]
        while name:=cstr(records):
            typ,_,sx,sy=struct.unpack('<4i',records.read(16))
            if typ!=2 or sx!=1 or sy!=1:
                raise ValueError('Use full 32-bit channels')
            names.append(name)
        x0,y0,x1,y1=struct.unpack('<4i',info['dataWindow'])
        w,h=x1-x0+1,y1-y0+1
        starts=np.fromfile(f,count=h,dtype='<u8')
        size=4*w*len(names)
        data=np.empty((h,len(names),w),np.float32)
        for row,offset in enumerate(starts):
            f.seek(int(offset))
            y,n=struct.unpack('<ii',f.read(8))
            if n!=size or y-y0!=row or f.readinto(data[row])!=n:
                raise ValueError('Unexpected or partial scanline')
    meta={k:v.decode() for k,v in info.items() if k.startswith('cycles.')}
    return {key:data[:,j] for j,key in enumerate(names)},meta


def unpack(path,layer='ViewLayer'):
    a,info=read(path)
    def field(kind,channels):
        return np.stack([a[f'{layer}.{kind}.{c}'] for c in channels],axis=-1)
    raw=dict(rgb=field('Combined','RGB'))
    if f'{layer}.Depth.Z' in a:
        raw.update(z=a[f'{layer}.Depth.Z'],normal=field('Normal','XYZ'),
                   albedo=field('DiffCol','RGB'),flow=field('Vector','XYZW'),
                   index=a[f'{layer}.IndexOB.X'].astype('u2'))
    return raw,info


def write_json(path,obj):
    path=Path(path)
    tmp=path.with_suffix('.partial')
    tmp.write_text(json.dumps(obj,ensure_ascii=False,allow_nan=False,indent=2)+'\n')
    os.replace(tmp,path)


def pack(path,data):
    path=Path(path)
    tmp=path.with_suffix('.partial')
    with tmp.open('wb') as f:
        small={}
        for k,v in data.items():
            if k=='normal':
                a=np.rint(v*127).astype('i1')
            elif k in ('index','z'):
                a=v
            else:
                a=np.clip(v,-65504,65504).astype('<f2')
            small[k]=a
        with zipfile.ZipFile(f,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=1) as store:
            for k,a in small.items():
                with store.open(k+'.npy','w') as item:
                    np.lib.format.write_array(item,a,allow_pickle=False)
    os.replace(tmp,path)


def load(path):
    with np.load(path,allow_pickle=False) as f:
        data={k:f[k].astype('f4',copy=False) if k!='index' else f[k] for k in f.files}
    if 'normal' in data:
        data['normal']/=127
    return data
