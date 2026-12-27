"""Reference CPU renderer. Static GLBs with one sun and base color textures."""
import hashlib,json,io,time,ctypes as ct
from pathlib import Path
import numpy as np
from PIL import Image
from glb import File,unit
from sweep import Sweep,bounds

ROOT=Path(__file__).resolve().parent
WORK=ROOT/'work'
lib=ct.CDLL(str(WORK/'raster.so'))
for fn in ('reset','addTexture','addObject','addBatch','render','shadowMap','loadMap'):getattr(lib,fn).restype=None


def ptr(array):return ct.c_void_p(array.ctypes.data)


class Render:
    current=None
    def __init__(self,src,track):
        self.file=file=File(src)
        self.track=cam=json.loads(Path(track).read_text()) if not isinstance(track,dict) else track
        d=file.doc
        self.path=p=Sweep(cam,bounds(file)[1])
        self.images=[]
        self.nodes=[]
        self.batches=[]
        self.buffers={}
        self.h,self.w=p.height,p.width
        for img in d.get('images',[]):
            self.images.append(np.asarray(Image.open(io.BytesIO(file.view(img['bufferView']))).convert('RGB')))
        for node,m,w in file.objects:
            a=w[:3,:3]
            inv=np.linalg.inv(a)
            transform=np.float32(np.r_[a.ravel(),w[:3,3],inv.T.ravel()])
            index=len(self.nodes)
            self.nodes.append((node,transform))
            for j,part in enumerate(d['meshes'][m]['primitives']):
                mat=part.get('material',-1)
                info=d['materials'][mat] if mat>=0 else {}
                pbr=info.get('pbrMetallicRoughness',{})
                tex=-1
                if 'baseColorTexture' in pbr:
                    slot=pbr['baseColorTexture']['index']
                    tex=d['textures'][slot]['source']
                if (m,j) not in self.buffers:
                    attr=part['attributes']
                    pos=file.data(attr['POSITION'],True)
                    def get(k,default):
                        return file.data(attr[k],True) if k in attr else np.broadcast_to(default,(len(pos),len(default)))
                    rgb=get('COLOR_0',[1,1,1,1])
                    if rgb.shape[1]==3:rgb=np.c_[rgb,np.ones(len(pos))]
                    c=rgb*pbr.get('baseColorFactor',[1,1,1,1])
                    n=get('NORMAL',[0.,1.,0.])
                    mesh=np.ascontiguousarray(np.c_[pos,n,c,get('TEXCOORD_0',[0.,0.])],dtype='f')
                    tri=np.ascontiguousarray(file.faces(part),dtype='u4')
                    if mesh.shape[1]!=12:raise ValueError('Invalid vertex shape')
                    self.buffers[m,j]=mesh,tri
                buf,ids=self.buffers[m,j]
                alpha=info.get('alphaCutoff',.5) if info.get('alphaMode')=='MASK' else 0.
                self.batches.append((index,mat,len(buf),len(ids),tex,int(info.get('doubleSided',False)),
                    int(info.get('name')=='Sea'),int(np.linalg.det(a)<0),ct.c_float(alpha),ptr(buf),ptr(ids)))
        fwd=-p.sun
        r=unit(np.cross(fwd,[0,1,0] if abs(fwd[1])<.95 else [1,0,0]))
        self.shadow=np.r_[cam['shadow'][:3],r,np.cross(fwd,r),fwd]
        self.img=np.empty((self.h,self.w,3),'u1')
        self.id=np.empty((self.h,self.w),'u4')
        self.timer=np.zeros((len(self.nodes),2))
        self.resolution=0

    def bind(self):
        if Render.current is self:return
        lib.reset()
        for a in self.images:lib.addTexture(a.shape[1],a.shape[0],ptr(a))
        for _,x in self.nodes:lib.addObject(ptr(x))
        for args in self.batches:lib.addBatch(*args)
        Render.current=self
        self.resolution=0

    def signature(self,size):
        h=hashlib.sha256(self.file.raw)
        h.update(np.asarray(self.shadow,dtype='<f8').tobytes())
        h.update(np.float64(self.track['shadow'][3]).tobytes())
        h.update(str(size).encode())
        h.update(b'single-sun-v1')
        return h.hexdigest()

    def bake(self,dest,size=2048):
        self.bind()
        q=self.params(0)
        depth=np.empty((size,size),'f')
        timing=np.zeros(len(self.nodes),'d')
        lib.shadowMap(ptr(q),size,ptr(depth),ptr(timing))
        np.savez_compressed(dest,depth=depth,signature=self.signature(size))
        self.resolution=size
        return timing

    def load(self,path,size=2048):
        with np.load(path,allow_pickle=False) as cache:
            if cache['signature'].item()!=self.signature(size):
                raise ValueError('Stale depth map. Rebuild it for this scene, sun and resolution.')
            depth=np.ascontiguousarray(cache['depth'])
        if depth.shape!=(size,size) or depth.dtype!=np.float32:raise ValueError('Invalid depth')
        self.bind()
        lib.loadMap(size,ptr(depth))
        self.resolution=size

    def params(self,i):
        p,cam=self.path,self.track
        q=np.float32(np.r_[p.eye[i],p.right[i],-p.up[i],p.fwd[i],self.shadow,
            p.focal[i],cam['shadow'][3],cam['near'],cam['far'],cam.get('fill',1.)])
        return q

    def frame(self,i,aa=1,size=2048,reuse=False):
        self.bind()
        q=self.params(i)
        self.timer.fill(0)
        start=time.perf_counter()
        lib.render(ptr(q),self.w,self.h,aa,size,int(reuse and self.resolution==size),
                   ptr(self.img),ptr(self.timer),ptr(self.id))
        self.seconds=time.perf_counter()-start
        self.resolution=size
        return self.img


if __name__=='__main__':
    import sys
    for name in sys.argv[1:]:
        for group in ('input','output'):
            r=Render(ROOT/group/(name+'.glb'),ROOT/'input'/(name+'.json'))
            for j in (47,48):
                img=r.frame(j)
                print(group,name,'frame',j,round(r.seconds,4),r.timer.sum(0).round(4),flush=True)
            Image.fromarray(img).save(WORK/(name+'-'+group+'.jpg'),quality=96,subsampling=0)
