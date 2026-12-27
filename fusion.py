"""Bidirectional non-recursive transport and surface-light estimation with NumPy."""
from pathlib import Path
import numpy as np
import os
import struct
import zlib
import passes

Y=np.array([.2126,.7152,.0722],dtype='f4')


def display(im):
    p=np.clip(im,0,1)
    return np.clip(np.where(p<=.0031308,p*12.92,1.055*np.power(p,1/2.4)-.055)*255+.5,0,255).astype('u1')


def png(path,pixels):
    """Lossless RGB, including exact sample differences in the comparison."""
    file=Path(path)
    h,w,_=pixels.shape
    def chunk(name,buf):
        return struct.pack('>I',len(buf))+name+buf+struct.pack('>I',zlib.crc32(name+buf))
    raw=b''.join(b'\0'+line.tobytes() for line in pixels)
    tmp=file.with_suffix('.part')
    tmp.write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',w,h,8,2,0,0,0))+
                    chunk(b'IDAT',zlib.compress(raw,1))+chunk(b'IEND',b''))
    os.replace(tmp,file)


def responsivity(albedo):
    # A dark floor bounds division near black ink. Remultiply at the same pixel.
    return np.maximum(albedo,.025)


def route(cur,other,sign):
    """Trace one step. Blender XY points back; ZW stores minus forward.
    In array coordinates positive image Y points down. Check round-trip motion
    before admitting either sample of a surface pair.
    """
    h,w=cur['z'].shape
    j,b=(0,2) if sign<0 else (2,0)
    flow=cur['flow']
    dx=flow[...,j]*(-sign)
    dy=flow[...,j+1]*sign
    x=np.rint(dx).astype('i4')+np.arange(w,dtype='i4')
    y=np.rint(dy).astype('i4')+np.arange(h,dtype='i4')[:,None]
    valid=(x>=0)&(x<w)&(y>=0)&(y<h)
    dst=np.clip(y,0,h-1)*w+np.clip(x,0,w-1)
    reverse=other['flow'].reshape(-1,4)[dst]
    valid&=(np.abs(dx+sign*reverse[...,b])<1.25)&(np.abs(dy-sign*reverse[...,b+1])<1.25)
    valid&=cur['index']==other['index'].ravel()[dst]
    if 'receiver' in cur and 'receiver' in other:
        valid&=cur['receiver']==other['receiver'].ravel()[dst]
    depth=other['z'].ravel()[dst]
    valid&=np.abs(cur['z']-depth)<(.004+np.minimum(cur['z'],depth)*.018)
    n=other['normal'].reshape(-1,3)[dst]
    valid&=(np.einsum('ijk,ijk->ij',cur['normal'],n)>.935)
    a=other['albedo'].reshape(-1,3)[dst]
    diff=a-cur['albedo']
    valid&=np.einsum('ijk,ijk->ij',diff,diff)<.030
    return dst,valid


def light_model(signal,guide,width=8,phases=2):
    """Estimate local irradiance on an object. Fit first-order radiance in
    each surface patch by least squares. Every output pixel retains its own
    material colour. No image convolution or RGB neighbourhood replacement.
    """
    h,w=signal.shape[:2]
    n=guide['normal']
    group=guide['index'].astype('i4')*8+(n[...,0]>0.5)*1+(n[...,1]>.5)*2+(n[...,2]>.5)*4
    out=np.zeros_like(signal)
    total=np.zeros((h,w),dtype='f')
    x=np.arange(w,dtype='i4')
    y=np.arange(h,dtype='i4')[:,None]
    for xo,yo in ((0,0),(width//2,width//2),(0,width//2),(width//2,0))[:phases]:
        u=(x+xo)%width
        v=(y+yo)%width
        ix=(u.astype('f')+.5)/width-.5
        iy=(v.astype('f')+.5)/width-.5
        cell=(x+xo)//width+((y+yo)//width)*(2+w//width)
        # Split each tile at object and normal discontinuities.
        key=cell.astype('i8')*262144+group
        keys,labels=np.unique(key.ravel(),return_inverse=True)
        del key,keys
        count=np.bincount(labels)
        def accum(val):
            return np.bincount(labels,np.broadcast_to(val,(h,w)).ravel()).astype('f')
        inv=1/np.maximum(1,count.astype('f'))
        mx,my=accum(ix)*inv,accum(iy)*inv
        xx=accum(ix*ix)*inv-mx*mx+.014
        yy=accum(iy*iy)*inv-my*my+.014
        xy=accum(ix*iy)*inv-mx*my
        determinant=np.maximum(.0001,xx*yy-xy*xy)
        wt=(.64-ix*ix*2.09)*(.64-iy*iy*2.09)
        wt*=np.minimum(1.,count[labels].reshape(h,w)*.085)
        total+=wt
        for c in range(3):
            channel=signal[:,:,c]
            dc=accum(channel)*inv
            cx=accum(ix*channel)*inv-mx*dc
            cy=accum(iy*channel)*inv-my*dc
            dx=(yy*cx-xy*cy)/determinant
            dy=(xx*cy-xy*cx)/determinant
            estimate=(dc-mx*dx-my*dy)[labels].reshape(h,w)
            estimate+=ix*dx[labels].reshape(h,w)+iy*dy[labels].reshape(h,w)
            out[...,c]+=estimate*wt
    return out/total[:,:,None]


def prepare(frame,fixed,moving,width=7,phases=2,sparse=False):
    base=frame['rgb']
    factor=responsivity(frame['albedo'])
    lit=base/factor
    signal=lit
    if fixed is not None:
        receiver=(frame['index']==fixed['index'])&~np.isin(frame['index'],moving)
        receiver&=np.abs(frame['z']-fixed['z'])<(.0001+.0001*frame['z'])
        receiver&=np.sum(np.abs(frame['albedo']-fixed['albedo']),axis=2)<.015
        # Match receiver, light sample and material, never the final colour.
        # The gain form of the control avoids negative radiance at contact.
        factor=np.where(receiver[...,None],responsivity(fixed['material']),factor)
        frame['receiver']=receiver
    light=np.maximum(0,light_model(signal,frame,width,phases))
    if fixed is not None:
        low=fixed['paired']
        # Equal paths imply gain = 1. Suppress corrections when the control
        # carries too little light for a stable ratio.
        target=fixed['estimate']
        scale=(light+.003)/(low+.003)
        if sparse:
            support=paired_support(frame,fixed,receiver,width)
            scale=1+(scale-1)*support[...,None]
        base=np.maximum(0,(target+.003)*scale-.003)
        confidence=np.minimum(1,(low@Y)*24)
        weight=(confidence*receiver)[...,None]
        light=light+(base-light)*weight
    frame['light']=np.maximum(light,0)
    frame['factor']=factor
    return frame


def prepare_reference(path,width=7,phases=2):
    if not path.exists():
        return None
    data=passes.load(path)
    lit=data['clean']/responsivity(data['material'])
    data['estimate']=np.maximum(0,light_model(lit,data,5))
    data['paired']=np.maximum(0,light_model(data['rgb']/responsivity(data['albedo']),data,width,phases))
    return data


def resolve(center,window):
    """Finite, symmetric shutter in sample space with disocclusion rejection."""
    cur=window[center]
    light=cur['light']
    h,w=light.shape[:2]
    acc=light.copy()
    mass=np.ones((h,w),dtype='f')
    links=[]
    for step in (-1,1):
        j=center
        anchor=cur
        supported=np.ones((h,w),bool)
        address=None
        while j+step in window:
            j+=step
            neighbour=window[j]
            dst,valid=route(anchor,neighbour,step)
            if address is not None:
                valid=valid.ravel()[address]
                dst=dst.ravel()[address]
            address=dst
            supported&=valid
            other=neighbour['light'].reshape(-1,3)[address]
            # Reject temporal lighting changes independently of visibility.
            contrast=np.abs((light-other)@Y)
            scale=.014+.40*(np.minimum(light,other)@Y)
            wt=(supported/(1+np.square(contrast/scale)))/(1+.07*abs(center-j))
            mass+=wt
            acc+=other*wt[...,None]
            links.append((j,int(supported.sum())))
            anchor=neighbour
    result=acc/mass[...,None]*cur['factor']
    # Background and visible emitters have no diffuse response.
    keep=(np.max(cur['albedo'],axis=2)<1.e-5)
    result[keep]=cur['rgb'][keep]
    if not np.isfinite(result).all():
        raise ArithmeticError('Check light transport and scene passes')
    return result,dict(mean_history=float(mass.mean()-1.),correspondences=links)


def paired_support(frame,reference,receiver,width):
    """Estimate confidence in a change using *path events*, never image colours.

    A softly lit wall often has only a few divergent paths in a patch. Use a
    summed area table of hit / miss events. Keep a fraction of even a sparse
    bounce correction. Keep the full change for coherent shadow boundaries.
    """
    delta=(frame['rgb']-reference['rgb'])@Y
    changed=(np.abs(delta)>.16*(.001+reference['rgb']@Y))&receiver
    r=max(6,width)
    m=np.pad(changed,r,mode='edge')
    sat=np.zeros((m.shape[0]+1,m.shape[1]+1),dtype=np.int32)
    np.cumsum(m,axis=0,out=sat[1:,1:])
    np.cumsum(sat,axis=1,out=sat)
    size=2*r+1
    density=(sat[size:,size:]+sat[:-size,:-size]-sat[:-size,size:]-sat[size:,:-size])
    t=np.clip((density.astype('f')/(size*size)-.16)/.21,0,1)
    return .21+.79*t*t*(3-2*t)


def silhouettes(linear,data,limit=.003):
    """Approximate subpixel area on a one-sample moving depth contour.

    Treat a grid crossing as a pair of complementary surface fragments.
    A bend occupies about one additional 1/16-pixel triangle. Accumulate
    the opposite fragment only at a depth cut with a moving side. No
    convolution inside a surface and no temporal reuse across the cut.
    """
    z=data['z']
    receiver=data['receiver']
    acc=np.zeros_like(linear)
    mass=np.zeros_like(z)
    for direction in (0,1):
        orth=1-direction
        def nxt(a,sign=1):
            return np.roll(a,sign,direction)
        dz=nxt(z)-z
        ok=(~(nxt(receiver)&receiver))&(np.abs(dz)>np.minimum(nxt(z),z)*limit)
        if direction==0:
            ok[0]=False
        else:
            ok[:,0]=False
        left=np.roll(dz,1,orth)
        right=np.roll(dz,-1,orth)
        turns=(left*dz<=0).astype('f')+(right*dz<=0).astype('f')
        area=(.13*(.52+.43*turns)*ok)
        mass+=area+nxt(area,-1)
        acc+=area[...,None]*nxt(linear)+nxt(area[...,None]*linear,-1)
    return linear+np.minimum(1,.50/np.maximum(mass,.001))[...,None]*(acc-mass[...,None]*linear)
