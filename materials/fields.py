"""Periodic surface signals. Distances wrap on a two-dimensional torus."""
from dataclasses import asdict, dataclass
import hashlib
import json
import math
import numpy as np
from .library import LIBRARY, ALIASES

TAU = 2*np.pi
VERSION = 1


def sat(v):
    return np.clip(v,0,1)


def ease(v):
    a=sat(v)
    return a*a*(3-2*a)


def smooth(a,b,v):
    return ease((v-a)/(b-a))


def pulse(v,k):
    return np.exp(-k*v*v)


def colour(rgb):
    return np.frombuffer(bytes.fromhex(rgb),dtype=np.uint8).astype('f')/255


@dataclass(frozen=True)
class Settings:
    name: str
    age: float = .25
    wet: float = 0.
    dust: float = 0.
    soot: float = 0.
    scratches: float = .1
    edge_wear: float = .5
    saturation: float = 1.
    scale: float = 1.
    seed: int = 4
    resolution: int = 2048

    def __post_init__(self):
        object.__setattr__(self,'name',ALIASES.get(self.name,self.name))
        if self.name not in LIBRARY:
            raise KeyError(f'Unknown material {self.name!r}. See materials.names().')
        for key in ('age','wet','dust','soot','scratches','edge_wear'):
            if not 0<=getattr(self,key)<=1:
                raise ValueError(key+' must be in [0,1]')
        if not 0<=self.saturation<=3 or not 0<self.scale<=10000:
            raise ValueError('saturation must be 0..3 and scale must be positive')
        if type(self.seed) is not int:
            raise TypeError('seed must be an integer')
        if self.resolution not in (128,256,512,1024,2048,4096):
            raise ValueError('Use a power of two from 128 to 4096')

    @property
    def spec(self):
        return LIBRARY[self.name]

    @property
    def key(self):
        record=json.dumps([VERSION,asdict(self),asdict(self.spec)],sort_keys=True)
        return self.name+'-'+hashlib.sha256(record.encode()).hexdigest()[:18]


class Tile:
    def __init__(self,settings,shift=(0,0)):
        self.s=settings
        self.spec=settings.spec
        self.size=n=settings.resolution
        self.a=settings.age
        self.shift=shift
        self.k=settings.name
        self.rng=np.random.default_rng(settings.seed % (2**64))
        line=(np.arange(n,dtype='f')+.5)/n
        self.x=np.roll(line,shift[0])[None,:]
        self.y=np.roll(line,shift[1])[:,None]
        self.rgb=np.broadcast_to(colour(self.spec.base)[:,None,None],(3,n,n)).copy()
        self.h=np.full((n,n),.5,'f')
        self.r=np.full_like(self.h,self.spec.rough)
        self.m=np.full_like(self.h,self.spec.metal)
        self.low=self.noise(5)
        self.mid=self.noise(27)
        self.fine=self.noise(119)
        self.grit=self.noise(507)
        self.dirt=.49*self.mid+.26*self.low+.18*self.fine+.09*self.grit

    def noise(self,nx,ny=None):
        """Separable Hermite interpolation of random lattice values."""
        ny=ny or nx
        if nx==ny and nx<=600:
            # Random Fourier modes with a radial power spectrum. An integer
            # number of wavelengths always fits, including diagonal directions.
            n=self.size
            fx=np.fft.rfftfreq(n).astype('f')*n
            fy=np.fft.fftfreq(n).astype('f')*n
            d=(fx[None,:]**2+fy[:,None]**2)/(nx*nx)
            window=np.exp(-4.55*d)*(1-np.exp(-84*d))
            z=self.rng.standard_normal(d.shape,dtype='f')+1j*self.rng.standard_normal(d.shape,dtype='f')
            field=np.fft.irfft2(z*window,s=(n,n)).astype('f')
            field*=.729/max(1e-10,float(field.std()))
            return np.roll(field,self.shift,(1,0)) if any(self.shift) else field
        def axis(u,n):
            index=np.floor(u*n).astype('i')
            return index%n,(index+1)%n,ease(u*n-index.astype('f'))
        u,v,du=axis(self.x[0],nx)
        j,k,dv=axis(self.y,ny)
        data=self.rng.standard_normal((ny,nx),dtype='f')
        # Choose the less expensive intermediate for long grain or threads.
        if nx<ny:
            rows=data[j[:,0]]*(1-dv)+data[k[:,0]]*dv
            return rows[:,u]*(1-du)+rows[:,v]*du
        cols=data[:,u]*(1-du)+data[:,v]*du
        return cols[j[:,0]]*(1-dv)+cols[k[:,0]]*dv

    def cell(self,nx,ny=None,warp=0.):
        """Return distance to nearest inclusion, bisector proxy, per-cell tone."""
        ny=ny or nx
        x=self.x*nx+warp*self.mid
        y=self.y*ny+warp*self.fine
        i=x.astype('i') if not warp else np.floor(x).astype('i')
        j=y.astype('i') if not warp else np.floor(y).astype('i')
        x=x-i.astype('f')
        y=y-j.astype('f')
        grid=self.rng.random((3,ny,nx),dtype='f')
        first=np.full_like(self.h,9)
        second=first.copy()
        tone=np.zeros_like(first)
        for dy in (-1,0,1):
            for dx in (-1,0,1):
                u,v,c=grid[:,(j+dy)%ny,(i+dx)%nx]
                d=(dx+.14+.72*u-x)**2+(dy+.14+.72*v-y)**2
                tone=np.where(d<first,c,tone)
                second=np.minimum(second,np.maximum(first,d))
                first=np.minimum(first,d)
        return np.sqrt(first),np.sqrt(second)-np.sqrt(first),tone

    def tone(self,v):
        self.rgb+=v

    def mix(self,mask,value=None):
        c=colour(value or self.spec.accent)
        for layer,t in zip(self.rgb,c):
            layer+=(t-layer)*mask

    def finish(self):
        s=self.s
        faded=s.age
        soft=self.spec.family in ('cloth','hide','fibre')
        clear=self.spec.family=='glass' or self.k in ('oil','ink')
        patches=sat(.42+.5*self.dirt+.15*self.grit)
        if s.scratches:
            # A scratch follows the warp only over a short section of the tile.
            lines=self.noise(337,7)+.22*self.mid+.09*self.fine
            gate=smooth(.65,1.32,self.noise(15,9))
            scar=s.scratches*gate*smooth(1.12,1.65,lines)
            self.h-=scar*.19
            self.r+=scar*.23
            self.tone(scar*(.11 if soft else .22))
        # Abrasion on local ridges is independent of mesh-edge wear in Cycles.
        worn=smooth(.56,.74,self.h)*s.edge_wear*(.24+.76*faded)
        self.r-=.12*worn
        self.tone(.076*worn)
        film=(.13 if clear else .22)*faded*patches
        self.mix(film,'7f776d' if self.spec.metal else 'ad987e')
        self.r+=film*.72
        if s.dust:
            powder=s.dust*sat(.36+.44*self.dirt+.83*(.5-self.h))
            self.mix(powder,'bca988')
            self.r+=(.88-self.r)*powder
            self.m*=1-powder
            self.h+=powder*.056
        if s.soot:
            dark=s.soot*sat(.48-.51*self.dirt+.17*self.fine)
            self.mix(dark,'241e1b')
            self.r+=(.9-self.r)*dark
            self.m*=1-dark
        if s.wet:
            wet=s.wet*sat(.92+.26*self.low+.47*(.5-self.h))
            self.rgb*=1-(.235 if not self.spec.metal else .055)*wet
            self.r+=(.068-self.r)*wet
        if s.saturation!=1:
            r,g,b=self.rgb
            lum=.299*r+.587*g+.114*b
            self.rgb[:]=lum+(self.rgb-lum)*s.saturation
        # Keep 8-bit albedo in display space. Packed data channels are linear.
        return (np.moveaxis(sat(self.rgb),0,-1),np.stack(
            (np.clip(self.r,.025,.995),sat(self.m),sat(self.h)),axis=-1))


def generate(settings,shift=(0,0)):
    from .patterns import FAMILIES
    t=Tile(settings,shift)
    FAMILIES[t.spec.family](t)
    return t.finish()
