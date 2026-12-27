"""All distances in glTF world space. Camera samples are final rendered poses."""
import numpy as np
from glb import unit


class Sweep:
    def __init__(self,track,bounds):
        frames=track['frames']
        self.width=w=track['width']
        self.height=h=track['height']
        near,far=track.get('near',.01),track['far']
        if not (w>0 and h>0 and 0<near<far and len(frames)):raise ValueError('Camera range')
        self.eye=e=np.array([f['eye'] for f in frames],float)
        at=np.array([f['target'] for f in frames],float)
        if not np.isfinite(e).all() or not np.isfinite(at).all() or np.any(np.linalg.norm(at-e,axis=1)<1e-7):
            raise ValueError('Camera vectors')
        self.fwd=fwd=unit(at-e)
        up=np.array([f.get('up',[0,1,0]) for f in frames],float)
        self.right=u=unit(np.cross(fwd,up))
        if (np.linalg.norm(u,axis=1)<.99).any():raise ValueError('Use a non-parallel up vector')
        self.up=v=unit(np.cross(u,fwd))
        hf=np.array([f['hfov'] for f in frames])
        if not ((hf>0)&(hf<178)).all():raise ValueError('Horizontal field of view in degrees')
        a=np.tan(np.radians(hf)*.5)
        self.focal=w/(2*a)
        self.sun=unit(np.asarray(track['sun'],float))
        if not np.isclose(np.linalg.norm(self.sun),1):raise ValueError('Direction toward the sun required')
        # Project a padded finite view volume against the swept box. A caster
        # at p can affect q=p-t*sun, t >= 0, only if q is also inside scene bounds.
        edge=track.get('guard_px',6)
        if edge<0:raise ValueError('Negative border')
        x,y=(a*(1+2*edge/w))[:,None],(a*(h+2*edge)/w)[:,None]
        planes=np.stack([fwd,-fwd,u+x*fwd,-u+x*fwd,v+y*fwd,-v+y*fwd],1)
        b=-(planes*e[:,None,:]).sum(2)
        b[:,0]-=near
        b[:,1]+=far
        lo,hi=bounds
        extra=np.vstack((np.eye(3),-np.eye(3)))
        planes=np.concatenate([planes,np.broadcast_to(extra,(len(frames),6,3))],1)
        off=np.concatenate([b,np.broadcast_to(np.r_[-lo,hi],b.shape)],1)
        self.planes=planes
        self.offset=off
        self.d=planes @ self.sun
        # One shadow texel or an explicit safety margin for edge sampling.
        self.pad=track.get('padding',.002+track.get('shadow',[0,0,0,0])[3]/1024)
        if self.pad<0:raise ValueError('Negative margin')

    def classify(self,center,half):
        # center + [-1,1]^3 @ half, with arbitrary rotations and nonuniform scale
        support=np.sum(abs(self.planes@half.T),axis=2)
        reach=(self.planes@center)+self.offset+support+self.pad*np.linalg.norm(self.planes,axis=2)
        direct=np.all(reach>=0,axis=1)
        inv=np.divide(reach,self.d,out=np.zeros_like(reach),where=abs(self.d)>1e-12)
        lo=np.maximum(0,np.max(np.where(self.d< -1e-12,inv,-np.inf),axis=1))
        hi=np.min(np.where(self.d>1e-12,inv,np.inf),axis=1)
        caster=(hi>=lo)&np.all((abs(self.d)>1e-12)|(reach>=0),axis=1)
        if not direct.any() and not caster.any():return 'outside',0.,0.
        # The shadow can be closer than its source. Use the nearest admissible
        # receiver depth when choosing a level, including offscreen casters.
        z=((center-self.eye)*self.fwd).sum(1)-np.sum(abs(self.fwd@half.T),axis=1)
        d=self.fwd @ self.sun
        closest=z-np.maximum(d,0)*np.maximum(hi,0)
        ok=caster|direct
        ppm=np.max(self.focal[ok]/np.maximum(.001,closest[ok]))
        diameter=2*np.linalg.norm(half)
        return ('visible' if direct.any() else 'shadow'),min(self.width*10,ppm*diameter),ppm


def bounds(scene):
    meshes=[]
    for m in scene.doc['meshes']:
        pts=[scene.data(p['attributes']['POSITION'],True) for p in m['primitives']]
        lo=np.min([p.min(0) for p in pts],0).astype(float)
        hi=np.max([p.max(0) for p in pts],0).astype(float)
        meshes.append(((lo+hi)*.5,(hi-lo)*.5))
    objects={}
    for i,k,w in scene.objects:
        c,r=meshes[k]
        objects[i]=(w[:3,:3]@c+w[:3,3],w[:3,:3].T*r[:,None])
    limits=np.array([(c-abs(r).sum(0),c+abs(r).sum(0)) for c,r in objects.values()])
    return objects,(limits[:,0].min(0),limits[:,1].max(0))
