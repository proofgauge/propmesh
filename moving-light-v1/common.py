"""Shared conversion from photometric values to view lighting in Blender units."""
from math import sqrt,pi,sin,cos


def clamp(x):
    return min(1.,max(0.,x))


def smoother(x):
    q=clamp(x)
    return q*q*(3-2*q)


def lighting(s,f):
    # Compact display transfer for SDR. Original physical values stay in the track.
    sun,moon=f['sun'],f['moon']
    alt=sun['altitude']
    night=1.-smoother((alt+8.)/5.9)
    twilight=smoother((alt+12)/7)*(1-smoother((alt+2)/6))
    def key(body,scale,tint):
        rgb=body['rgb']
        y=sum(a*b for a,b in zip(rgb,(.2126,.7152,.0722)))
        return [v*t*body['lux']*scale/max(1.e-9,y) for v,t in zip(rgb,tint)]
    direct=key(sun,2.18/90000,[1,1.,1.])
    cold=key(moon,2.12*night,[.524,.859,1.631])
    sky=[.000084*v+a*(1+.74*night)+b*twilight+.08*direct[i]*max(0,sun['dir'][2])
         for i,(v,a,b) in enumerate(zip(f['sky'],[.018,.029,.053],[.198,.217,.335]))]
    gain=s.get('gain',1.)
    scaled=lambda q:[v*gain for v in q]
    lamps=[scaled([v*l['cd']*.045 for v in l['rgb']]) for l in f['lamps']]
    return dict(sun=scaled(direct),moon=scaled(cold),ambient=scaled(sky),lamps=lamps)


def unit(v):
    return [x/max(.0000001,sqrt(sum(y*y for y in v))) for x in v]


def cross(a,b):
    x,y,z=a
    i,j,k=b
    return [y*k-z*j,z*i-x*k,x*j-y*i]


def screen(screen,shift):
    n=unit(screen.get('normal',[0.,0.,1.]))
    u=unit(cross([0,1,0],n) if abs(n[2])>.95 else cross([0,0,1],n))
    v=cross(n,u)
    d=screen['size']
    center=[x+d*(a*shift[0]+b*shift[1]) for x,a,b in zip(screen['xyz'],u,v)]
    return center,n,u,v,d*shift[2]


def dust(s):
    # Deterministic positions for both Cycles and the quick view.
    import random
    r=random.Random(17341)
    for _ in range(s.get('dust_count',0)):
        a,b=s['dust_box']
        yield [r.uniform(x,y) for x,y in zip(a,b)],r.uniform(.00082,.00237),r.random()*2*pi


def drift(p,phase,t):
    # Adapted from fire-v1/src/volume.hpp
    return (p[0]+.021*t+.029*sin(t*1.47+phase+p[2]*3),
            p[1]+.027*cos(.722*t+phase+p[0]*6),
            p[2]+.032*sin(.853*t+phase)-.012*t)
