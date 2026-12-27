"""Rigid transforms from the GLB model to a table, a pair of pads or a palm.
Vectors and matrices here use metric, right-handed East/North/Up coordinates.
"""
import json
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parent

def hit(v,f,origin,direction):
    # Moller-Trumbore restricted to the projected triangle bounding rectangles.
    axis=int(np.argmax(abs(direction)))
    mask=np.ones(len(f),bool)
    for j in range(3):
        if axis==j:continue
        tri=v[:,j][f]
        mask&=(tri.min(1)<=origin[j])&(origin[j]<=tri.max(1))
    p=v[f[mask]].astype(float)
    a=p[:,0];u=p[:,1]-a;b=p[:,2]-a
    c=np.cross(direction,b);det=np.sum(u*c,axis=1)
    inv=np.divide(1.,det,out=np.zeros_like(det),where=abs(det)>1e-18)
    delta=origin-a
    q=np.cross(delta,u)
    r=(c*delta).sum(1)*inv
    t=(q@direction)*inv
    depth=(q*b).sum(1)*inv
    return depth[(r>=-1e-8)&(t>=-1e-8)&(r+t<=1.0000001)&(depth>0)]

def grip(parts,pivot,axis):
    direction=np.eye(3)[axis]
    origin=np.asarray(pivot)-direction
    dist=np.concatenate([hit(v,f,origin,direction) for v,f in parts])
    assert len(dist)>=2,(pivot,axis)
    p,q=origin+dist.min()*direction,origin+dist.max()*direction
    assert 0<np.linalg.norm(p-q)<.095, (p,q)
    return np.stack([p,q])

def matrix(pivot,R):
    T=np.eye(4)
    T[:3,:3]=R
    T[:3,3]=-R@pivot
    return T

def define(k,parts):
    points=np.vstack([p for p,_ in parts])
    w,d,h=np.ptp(points,axis=0)
    # Approach all slender objects through the thickness, cup by its stem.
    opts={'chalice':[(0,0,.034,0)],'key':[(.001,-.012,0,2)],'matrix':[(0,0,.015,2)],
          'sherd':[(.015,.006,0,2)],'lamp':[(0,0,.023,0)],
          'tapers':[(-.092,0,.157,1),(.092,0,.157,1)]}
    pads=[grip(parts,p[:3],p[3]) for p in opts.get(k,[(0,0,0,2)])]
    # Use a vertex at the plane as proof of support for each independent foot.
    supports=[x[x[:,2].argmin()] for x in ([points[points[:,0]<0],points[points[:,0]>0]] if k=='tapers' else [points])]
    anchor=np.mean(supports,0);anchor[2]=points[:,2].min()
    center=np.mean(pads,axis=(0,1))
    # z goes between the opposing fingertips, x along the handle.
    axis=np.abs(pads[0][0]-pads[0][1]).argmax()
    R=np.eye(3)[[(axis+1)%3,(axis+2)%3,axis]]
    if axis==2:R=np.array([[0,1,0],[-1,0,0],[0,0,1]])
    obj={}
    for mode,T,contacts in [('rest',np.eye(4),supports),('grasp',matrix(center,R),np.vstack(pads)),
                            ('palm',matrix(anchor,np.array([[0,-1,0],[1,0,0],[0,0,1]])),supports)]:
        local=(np.array(contacts)@T[:3,:3].T+T[:3,3])
        if mode!='grasp':assert np.max(abs(local[:,2]))<.001, (k,local)
        obj[mode]=dict(matrix=T.tolist(),contacts_m=local.tolist())
    return obj
def place(name,how='rest',origin=(0,0,0),rotation=np.eye(3)):
    """Column-vector transform and contact coordinates in the caller's Z-up frame."""
    entry=json.loads((ROOT/'poses.json').read_text())[name][how]
    M=np.eye(4);M[:3,:3]=rotation;M[:3,3]=origin
    if not np.allclose(M[:3,:3].T@M[:3,:3],np.eye(3)) or np.linalg.det(M)<0:
        raise ValueError('proper rotation required')
    return M@entry['matrix'],np.array(entry['contacts_m'])@M[:3,:3].T+M[:3,3]
