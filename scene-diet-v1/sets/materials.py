"""Periodic mineral, earth, textile and grain fields. Distances on maps in metres."""
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import map_coordinates

ROOT = Path(__file__).resolve().parent.parent/'work'
# Base texture, linear scale, roughness, metal fraction
MATS = {
    'Tuff': ('tuff', 1.65, .92, 0),
    'Brick': ('brick', 1.66, .87, 0),

    'Lime': ('lime', 1.74, .81, 0),
    'Paving': ('flag', 1.45, .71, 0),
    'Chalk': ('flag', 1.07, .57, 0),
    'Mortar': ('earth', 1.22, .96, 0),
    'Road': ('earth', 2.35, .94, 0),
    'Stucco': ('stucco', 2.9, .85, 0),
    'Timber': ('wood', 1.52, .62, 0),
    'Reed': ('wood', .45, .72, 0),
    'Ash': ('ash', .68, .97, 0),
    'Carbon': ('carbon', .28, .96, 0),
    'Ember': ('carbon', .18, .88, 0),
    'Terracotta': ('stucco', .48, .69, 0),
    'Bronze': ('stucco', .33, .4, .72),
    'Iron': ('lime', .48, .58, .68),
    'Wool': ('wool', .68, .96, 0),
    'Leaf': ('stucco', .085, .74, 0),
    'Water': (None, 1, .12, .05),
    'WickLight': (None, 1, .65, 0),
}
def pack(name,base,heights,marks=0):
    # JPEG row 0 is v=0. Positive green in the tangent basis points towards -V.
    v = heights
    dx = (np.roll(v,1,1)-np.roll(v,-1,1))*.5
    dy = (np.roll(v,-1,0)-np.roll(v,1,0))*.5
    n = np.stack((dx,dy,np.ones_like(v)),2)
    n /= np.linalg.norm(n,axis=2,keepdims=True)
    for kind,rgb,q in [('color', np.float32(base)+marks,93),('normal',127.5*n+127.5,91)]:
        Image.fromarray(np.clip(rgb,0,255).astype('uint8')).save(
            ROOT/'maps'/f'{name}_{kind}.jpg',quality=q-4,subsampling=0)

def material(name,size,seed):
    rng = np.random.default_rng(seed)
    y,x = np.indices((size,size),dtype='f')
    def field(scale,vs=None,u=x,v=y):
        w,h = max(2,round(size/scale)),max(2,round(size/(vs or scale)))
        if h==w==size and u is x:
            return rng.standard_normal(x.shape,dtype='f')
        coarse = rng.standard_normal((h,w),dtype='f')
        return map_coordinates(coarse,[v*(h/size),u*(w/size)],order=3,mode='grid-wrap')
    def ramp(f):
        return np.clip(f,0,1)
    def color(a,b=0):
        return a[...,None]+np.asarray(b)[...,None]*np.float32([.92,0,-1])
    f,g,grain = field(1),field(2.5),field(6)
    d,p,q = field(24),field(84),field(262)
    fracture = field(157)+.55*p+.24*d+.075*grain+.03*g+.01*f
    pit = ramp((g*.88+grain*.49+.53*d+.24*f-1.77)*1.55)
    if name in ('lime','flag'):
        flag = name=='flag'
        u=x*.07+grain*.36+g*.2
        r = field(6,2.9,x+q*16+d*3,y+.25*u+2*grain)
        seam = np.exp(-np.abs(fracture)*90)*ramp(d+.38)
        fossils = ramp((grain+.39*g+.21*f-1.55)*2)
        stain = ramp((p*.74+q*.55+.67*d+.53*grain+.24*f-.8)*1.32)
        blush = field(120,40)
        veining = np.sin(6.28318*(y*11/size+.44*p+.14*d+.032*grain))
        chisel = ramp(.69*field(155)+.37*d-.53)*field(12,2,x,y+6*np.sin(x*6.28318*4/size)+d+g*.3)
        l = 8*q+7*p+8*d+5*grain+5*g+8*f+5*r-45*pit-33*seam+21*fossils-25*stain+3*veining+10*chisel
        height = 2.1*d+2.4*p+.91*grain+.32*g+.115*f+.13*r-1.15*pit-.78*seam+.44*chisel-.59*stain
        pack(name,[194,179,153] if flag else [195,174,144],height*(.48 if flag else .85),
             color(l*(.79 if flag else .98),blush*3+4*stain-4*q))
    elif name in ('tuff','brick'):
        if name=='tuff':
            s=ramp(1.8*(grain+.44*g+d*.4-1.1))
            pack(name,[164,121,87],3*d+2.6*p+grain+.5*g+.25*f-1.7*s-1.9*pit,
                 color(10*p+13*d+11*grain+11*g+11*f-33*s-55*pit,8*q))
        else:
            # Horizontal fired-clay courses in chalk mortar.
            v=y/54+.011*grain+.025*d+.006*g
            u=x/216+.5*(np.floor(v)%2)+.009*d+.002*grain
            edge=np.minimum(np.abs(v-np.round(v))*54,np.abs(u-np.round(u))*216)
            t=ramp((edge-2.8-.42*g-.27*f)/1.78)
            h=rng.uniform(-1,1,(16,4))[np.int32(np.floor(v))%16,np.int32(np.floor(u))%4]
            pack(name,[187,161,132],t*(1.94+.45*d)+.21*grain+.15*g+.154*f-.51*pit,
                 color(7*q+4*d+8*grain+11*g+14*f-22*pit+(22*h-36)*t,32*t))
    elif name=='stucco':
        # Older red coat showing through limewash along worn edges.
        band = field(58,142)+.42*q+.31*d+.21*grain+.115*g+.08*f
        through = ramp((band-1.35)*6)
        scab = ramp((band-1.12)*5)
        fleck = ramp((g+f*.45+grain*.65-1.78)*2)
        pack(name,[222,205,177],.67*d+.23*grain+.12*g+.09*f-.84*through-.48*scab-.3*fleck,
             color(7*q+6*p+5*d+5*grain+7*f-15*scab-29*through-25*fleck,4*q+7*through))
    elif name=='earth' or name=='ash':
        ash = name=='ash'
        stone = ramp((grain+.37*g+.14*f-1.42)*3)
        fleck = ramp((g+.56*f+.38*grain-1.67)*3)
        height = .84*d+.54*grain+.43*g+.22*f+stone*.83+fleck*.54
        k = 12*q+9*p+9*d+9*grain+11*g+12*f+24*stone+27*fleck
        if ash:
            k += 9*f - 53*pit-49*ramp((-g-.58*f-d*.3-1.35)*2)
        pack(name,[170,162,149] if ash else [140,115,89],height,color(k,1 if ash else 4*q))
    elif name=='wood':
        # Cut across growth rings, deflect fibres around a few knots.
        v = y+4*p+d*1.3+g*.2+f*.08+field(226)*16
        heart = 0
        knots = 0
        for i in range(7):
            px,py = rng.random(2)*size
            a,b = ((t-j+size*.5)%size-size*.5 for t,j in ((x,px),(y,py)))
            r = np.hypot(a*.5,b)
            c = rng.uniform(12,37)
            v += b*np.exp(-(r/(2*c))**2)*1.32
            heart += np.exp(-(r/(c*.71))**2)
            knots += np.exp(-(r/(c*1.1))**2)*np.sin(.49*r+.3*grain)
        long = field(234,4,x,v)
        fiber = field(80,1.55,x,v)
        ring = 2*np.pi*v*(43/size)+long*.76+fiber*.22
        streak = ramp((field(138,1.8,x,v)+.34*g-.88)*2)
        split = ramp((field(227,2,x,v)+.46*long+.15*g-1.63)*4)
        marks = 10*p+7*d+6*f+8*long+7*fiber+5*np.cos(ring)+7*knots-41*heart-16*streak-38*split
        pack(name,[158,110,68],.24*long+.22*fiber+.137*np.cos(ring)-.26*heart-.41*streak-.8*split+.094*f,color(marks,5*p))
    elif name=='carbon':
        from scipy.spatial import cKDTree
        # Shrinkage checks. Thin cracks emit, broad faces carry cinders.
        u = (x+4*d+1.7*grain+.45*g+.14*f)%size
        v = (y+4*p+2*d+grain+.54*g+.19*f)%size
        ds,_ = cKDTree(rng.random((218,2))*[size*.45,size],boxsize=[size*.45,size]).query(np.stack([u*.45,v],2),k=2)
        fissure = ds[:,:,1]-ds[:,:,0]
        line = np.exp(-fissure*.45)
        red = (line*.94+.44*np.exp(-fissure*.09))*ramp(.61+q*.38+p*.38+d*.21+grain*.2)
        red += ramp((d*.55+p*.33+.37*g-1.15)*3)*.65
        red *= (1+f*.13)
        ash = ramp((grain*.43+d*.52+q*.4+.26*g+.18*f-.34)*1.8)
        marks = 7*grain+9*f+6*g+7*d+88*ash-line*27+11*field(36,4)
        pack(name,[42,36,34],.32*grain+.19*g+.15*f-1.8*line+.36*field(42,3),color(marks))
        glow = np.stack((ramp(red*1.6),ramp(red*.92)**1.4,ramp(red*.62)**2),2)
        Image.fromarray((255*glow).astype('uint8')).save(ROOT/'maps'/'carbon_glow.jpg',quality=96,subsampling=0)
    else:
        a = np.sin(2*np.pi*x*161/size+grain*.12)
        b = np.cos(2*np.pi*y*169/size+grain*.13)
        pack(name,[213,197,169],.23*a*b+.07*g+.12*f,color(18*a*b+5*q+5*d+12*f))
if __name__=='__main__':
    import time
    start=time.perf_counter()
    (ROOT/'maps').mkdir(exist_ok=True)
    for i,(name,size) in enumerate(dict(lime=1024,flag=1024,stucco=1024,earth=768,tuff=1024,wood=1024,carbon=384,wool=512,brick=864).items()):
        material(name,size,2460+i)
        print(name,round(time.perf_counter()-start,2),flush=True)
