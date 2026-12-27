"""CPU light study of the same surfaces and keyed sources as the Blender scene."""
import argparse,ctypes as ct,json,math,subprocess,time,csv
from pathlib import Path
import numpy as np
from PIL import Image
from common import lighting,screen,dust,drift
ROOT=Path(__file__).resolve().parent
WORK=ROOT/'work'
ROOMS=['court','leaves','bay','window','lamps','steps']
MOVIES=['court','leaves','coast','moon','window','lamps','steps']
TAGS={'Skin':2,'Face':3,'Finger':4,'Sea':5,'WickLight':6,'Fire':6,'Ember':7,'City':8,'Mountain':9,'Foliage':10,'Ink':11}
def address(a):
    return ct.c_void_p(a.ctypes.data)


def parameters(s,f,index):
    rgb=lighting(s,f)
    items=[*rgb['sun'],*f['sun']['dir'],*rgb['moon'],*f['moon']['dir'],*rgb['ambient'],
           math.radians(f['sun']['diameter']*.5),math.radians(f['moon']['diameter']*.5),f['time'],len(f['lamps']),len(f['shifts'])]
    lamps=np.zeros((4,7),'f')
    assert len(f['lamps'])<=4 and len(f['shifts'])<=2
    for j,(l,c) in enumerate(zip(f['lamps'],rgb['lamps'])):
        lamps[j]=[*c,*l['xyz'],l['radius']]
    items.extend(lamps[:,:3].ravel())
    items.extend(lamps[:,3:6].ravel())
    items.extend(lamps[:,6])
    for g,shift in zip(s.get('screens',[]),f['shifts']):
        q,n,u,v,d=screen(g,shift)
        mask=g['kind']+str(g.get('variant',''))
        items.extend([*q,*n,*u,*v,d,index[mask],int(g['kind']!='leaves')])
    return np.pad(np.array(items,'f'),(0,78-len(items)))


def unit(q):return q/np.linalg.norm(q)


class View:
    def __init__(self,name,width,spp=4,ao=9,taps=20):
        self.lib=lib=ct.CDLL(str(WORK/'quick.so'))
        for fn in ('reset_textures','texture','prepare','view','specks'):getattr(lib,fn).restype=None
        track=json.loads((WORK/(name+'.json')).read_text())
        self.frames=track['frames']
        self.s=s=track['settings']
        self.w,self.h=w,h=width,width*9//16
        self.dust=list(dust(s))
        self.textures={}
        self.numbers={}
        lib.reset_textures()
        def texture(name):
            if name is None:return -1
            if name not in self.textures:
                a=np.asarray(Image.open(ROOT/'maps'/name).convert('RGB'))
                assert a.shape[0]==a.shape[1]
                self.textures[name]=a
                self.numbers[name.rsplit('.',1)[0]]=len(self.textures)-1
                lib.texture(len(a),address(a))
            return self.numbers[name.rsplit('.',1)[0]]
        with np.load(WORK/(s['room']+'.npz')) as m:
            self.v=m['v']
            self.f=m['f']
            mats=json.loads(m['mats'].item())
        values=[]
        used=set(np.unique(self.f[:,3]))
        for name,(tex,sz,rough,metal) in mats.items():
            if len(values) not in used:tex=None
            values.append((texture(tex+'_color.jpg') if tex else -1,texture(tex+'_normal.jpg') if tex else -1,
                           TAGS.get(name,1),rough,metal))
        self.props=np.array(values,dtype='i,i,i,f,f')
        for g in s.get('screens',[]):texture(g['kind']+str(g.get('variant',''))+'.png')
        eye,at,angle=s['camera']
        z=unit(np.subtract(at,eye))
        right=unit(np.cross(z,[0.,0.,1.]))*2*math.tan(math.radians(angle*.5))
        camera=np.float32([eye,z,right,np.cross(right,z)])
        self.tags=np.zeros((h,w),'i')
        self.depth=np.empty((h,w),'f')
        self.pixels=np.empty((h,w,3),'f')
        self.direct=np.zeros((h,w),'f')
        buf=parameters(s,self.frames[0],self.numbers)
        lib.prepare(w,h,ROOMS.index(s['room']),address(camera),len(self.v),address(self.v),len(self.f),address(self.f),
                    address(self.props),address(buf),spp,ao,taps,address(self.depth),address(self.tags))
        self.lut=np.uint8(np.clip(255*np.power((np.arange(65536)/8000)/(1+np.arange(65536)/8000),1/2.2)+.5,0,255))
    def frame(self,f):
        buf=parameters(self.s,f,self.numbers)
        self.lib.view(address(buf),address(self.pixels),address(self.direct))
        if self.dust:
            motes=np.float32([[*drift(p,a,f['time']),r] for p,r,a in self.dust])
            self.lib.specks(address(buf),address(self.pixels),len(motes),address(motes))
        gain=dict(court=1.14,steps=1.06,leaves=1.1,lamps=1.65,window=1.22,bay=1.08)[self.s['room']]
        return self.lut[np.clip(self.pixels*(8000*gain),0,65535).astype('i')]


def run(name,w,frames,spp,ao,samples,directory):
    view=View(name,w,spp,ao,samples)
    for i in frames:
        start=time.perf_counter()
        rgb=view.frame(view.frames[i])
        elapsed=time.perf_counter()-start
        suffix=str(i) if len(view.frames)>1 else ''
        Image.fromarray(rgb).save(directory/(name+suffix+'.jpg'),quality=96,subsampling=0)
        print(name,i,round(elapsed,4),round(float(rgb.mean()),3),
              [round(float(rgb[view.tags==k].mean()),2) for k in [3,4] if (view.tags==k).any()],flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('names',nargs='+')
    p.add_argument('--width',type=int,default=736)
    p.add_argument('--frames',type=int,nargs='+',default=[0])
    p.add_argument('--spp',type=int,default=4)
    p.add_argument('--ao',type=int,default=9)
    p.add_argument('--taps',type=int,default=20)
    p.add_argument('--out',type=Path,default=WORK)
    a=p.parse_args()
    a.out.mkdir(exist_ok=True,parents=True)
    for name in a.names:run(name,a.width,a.frames,a.spp,a.ao,a.taps,a.out)
