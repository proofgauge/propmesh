"""Opt-in ancient-inspired domestic ceramic scene prop (no downloaded assets).

Visual reference: Met 36.1.109, globular necked jar, Egypt, Predynastic
https://www.metmuseum.org/art/collection/search/552612 (viewed 2026-12-25 JST).
Both catalogue photographs visually consulted; no source images or meshes used.
Every numerical profile, color and scale below is ours, not an exact reconstruction.
"""
from __future__ import annotations
import math
import numpy as np
from .generator import MeshData, MAT_REGOLITH, _compute_smooth_normals

# Curved outer bowl surface, dimensions in metres; no traced photograph.
# Monotone y plus shape-preserving cubic radial interpolation.
_PROFILE = np.array([
    [0.000,.043], [.004,.055], [.012,.066], [.028,.079],
    [.052,.091], [.086,.097], [.120,.096], [.149,.089],
    [.173,.076], [.187,.059], [.196,.045], [.205,.041],
    [.212,.040], [.219,.0415], [.225,.044]
],dtype=np.float64)

def _radius(ys: np.ndarray) -> np.ndarray:
    x,y = _PROFILE.T
    h=np.diff(x); d=np.diff(y)/h
    m=np.zeros(len(x),dtype=np.float64)
    m[0]=d[0];m[-1]=d[-1]
    for i in range(1,len(x)-1):
        if d[i-1]*d[i]>0:
            w1=2*h[i]+h[i-1]; w2=h[i]+2*h[i-1]
            m[i]=(w1+w2)/(w1/d[i-1]+w2/d[i])
    idx=np.clip(np.searchsorted(x,ys,side='right')-1,0,len(x)-2)
    t=(ys-x[idx])/h[idx]; t2=t*t;t3=t2*t
    return (2*t3-3*t2+1)*y[idx]+(t3-2*t2+t)*h[idx]*m[idx]+(-2*t3+3*t2)*y[idx+1]+(t3-t2)*h[idx]*m[idx+1]

def generate_earthenware_jar(*,seed:int=42,segments:int=160) -> MeshData:
    """Detached GLB-ready ceramic mesh with actual hollow cavity and rounded lip.

    All options tightly bounded. Uses existing rough-regolith material category
    as a dielectric proxy; no photorealism, food safety or reproduction claims.
    """
    if type(seed) is not int or not 0<=seed<2**32:
        raise ValueError("seed must be an integer in 0..2**32-1")
    if type(segments) is not int or not 48<=segments<=192:
        raise ValueError("segments must be an integer in 48..192")
    rng=np.random.default_rng(seed)
    theta=np.arange(segments,dtype=np.float64)*(2*math.pi/segments)
    p=rng.uniform(0,2*math.pi,5)
    # The same restrained azimuthal displacement on both walls preserves
    # a positive radial thickness. The base plane stays on y=0.
    def ring(y,r):
        t=y/.233
        delta=(.00115*np.sin(2*theta+p[0]+.7*t)+.00065*np.sin(3*theta+p[1]-t)+
               .00032*np.sin(9*theta+p[2]+4*t))
        # Low-amplitude circumferential tool marks and irregularity, actual
        # geometry, not shadows baked into the color.
        rr=r+delta+.000055*np.sin(y*2*math.pi/.006+0.7*np.sin(3*theta+p[3]))
        rr+=.00008*np.sin(23*theta+197*y+p[2])*np.sin(17*theta-233*y+p[4])
        dy=.0008*t**2*np.sin(theta+p[4])+.00035*t**4*np.sin(5*theta+p[1])
        # Restrained hand-form drift (ours): non-axisymmetric shape in
        # material coordinates, with identical offsets for inner and outer
        # rings at the same height. Keep the flat ground base unchanged.
        form=np.sin(math.pi*min(1.0,max(0.0,t)))**2
        shift_x=.0017*form*math.sin(p[0]+1.6*t)
        shift_z=.0013*form*math.cos(p[1]+1.2*t)
        rr+=.0012*form*np.sin(theta+p[4]+3.0*t)
        return np.stack((rr*np.cos(theta)+shift_x,np.broadcast_to(y+dy,rr.shape),rr*np.sin(theta)+shift_z),axis=1)
    yo=np.unique(np.r_[np.linspace(0,.225,105),_PROFILE[:,0]])
    outer=[ring(y,r) for y,r in zip(yo,_radius(yo),strict=True)]
    # An actual curved elliptical lip cross section starts at the last
    # outer profile ring and turns continuously inwards. Exact dimensions
    # are artistic "ours", not taken from the photograph.
    phi=np.linspace(-math.pi/2,math.pi+math.pi/6,19)[1:]
    lip=[ring(.2314+.0064*math.sin(a),.044+.0068*math.cos(a)) for a in phi]
    yi=np.unique(np.r_[np.linspace(.008,.225,100),_PROFILE[(_PROFILE[:,0]>.008)&(_PROFILE[:,0]<.225),0]])[::-1]
    inner=[ring(y,r-.006) for y,r in zip(yi,_radius(yi),strict=True)]
    rings=outer+lip+inner
    verts=np.vstack(rings+[np.array([[0.,0.,0.],[0.,.008,0.]])]).astype(np.float32)
    sides=[]
    for i in range(len(rings)-1):
        for j in range(segments):
            a=i*segments+j;b=i*segments+(j+1)%segments
            c=a+segments;d=b+segments
            sides.extend(((a,c,b),(b,c,d)))
    bottom=len(verts)-2;inside=len(verts)-1;off=(len(rings)-1)*segments
    for j in range(segments):
        n=(j+1)%segments
        sides.extend(((bottom,j,n),(inside,off+n,off+j)))
    faces=np.asarray(sides,dtype=np.uint32)
    normals=_compute_smooth_normals(verts,faces)
    xyz=verts.astype(np.float64);x,y,z=xyz.T
    broad=.024*np.sin(29*x+13*z+4*p[0])+.018*np.sin(46*z-18*y+p[2])
    fine=.012*rng.standard_normal(len(verts))
    # Sparse mineral inclusions and mottled pigment, not shaded pits.
    sparse=rng.random(len(verts))
    flecks=np.where(sparse<.012,.055,np.where(sparse>.985,-.065,0.))
    mottled=.020*np.sin(120*x+91*z+p[3])*np.sin(83*y-67*z+p[0])
    slight_bands=.004*np.sin(2*math.pi*y/.030 + .9*np.sin(43*x+12*z))
    var=broad+fine+slight_bands+mottled+flecks
    # Base color is pigment variation only: no lighting or shadows.
    colors=np.clip(np.array([.66,.43,.29])+var[:,None]*np.array([1.0,.82,.65]),0,1).astype(np.float32)
    dim=tuple(float(v) for v in np.ptp(verts,axis=0))
    return MeshData(verts,faces,normals,colors,np.zeros(len(verts),np.float32),
                    np.full(len(faces),MAT_REGOLITH,np.uint8),1,"earthenware-jar",seed,dim)
