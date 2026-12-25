"""Construct disconnected observed-depth patches, without joining views or filling gaps."""
import json,argparse
from pathlib import Path
import numpy as np
from PIL import Image
parser=argparse.ArgumentParser()
parser.add_argument('reconstruction',type=Path)
parser.add_argument('depthmaps',type=Path)
parser.add_argument('photo_root',type=Path)
parser.add_argument('output',type=Path)
args=parser.parse_args()
scene=json.loads(args.reconstruction.read_text())
report=json.loads((args.depthmaps/'report.json').read_text())
W,H=report['resolution']
v,u=np.mgrid[:H,:W].astype(np.float64)
vertices=[];colors=[];faces=[];counts={};offset=0
for name,c in sorted(scene['cameras'].items()):
 rel=Path(name);root=args.photo_root.resolve();photo=root/rel
 if rel.is_absolute() or '..' in rel.parts or photo.is_symlink() or not photo.is_file() or not photo.resolve().is_relative_to(root):
  raise ValueError('invalid local photo path')
 data=np.load(args.depthmaps/(name.replace('/','_')+'.npz'))
 depth=data['depth'];valid=data['verified']&np.isfinite(depth)&(depth>0)
 r=np.asarray(c['rotation']); t=np.asarray(c['translation'])
 f,cx,cy,k=c['params'];sx=W/c['width'];sy=H/c['height']
 fx=f*sx;fy=f*sy;cx=cx*sx-.5;cy=cy*sy-.5
 xd=(u-cx)/fx;yd=(v-cy)/fy
 x=xd.copy();y=yd.copy()
 for _ in range(5):
  m=1+k*(x*x+y*y);x=xd/m;y=yd/m
 cam=np.stack([x,y,np.ones_like(x)],axis=-1)*np.nan_to_num(depth,nan=0)[...,None]
 world=(cam-t)@r
 idx=np.arange(W*H).reshape(H,W)
 # A triangle must consist of three directly measured neighboring samples;
 # use 3 x local pixel footprint as a conservative discontinuity rejection.
 tri=np.concatenate([np.stack([idx[:-1,:-1],idx[:-1,1:],idx[1:,:-1]],axis=-1).reshape(-1,3),
                     np.stack([idx[1:,1:],idx[1:,:-1],idx[:-1,1:]],axis=-1).reshape(-1,3)])
 good=valid.ravel()[tri].all(axis=1)
 tri=tri[good]
 pv=world.reshape(-1,3)[tri];dep=depth.ravel()[tri]
 edge=np.linalg.norm(pv-np.roll(pv,1,axis=1),axis=-1)
 bound=3*np.min(dep,axis=1)/min(fx,fy)
 good=np.max(edge,axis=1)<=bound
 tri=tri[good][:,[0,2,1]]
 # +x right, +y down, +z forward: face the originating camera.
 q=world.reshape(-1,3)[tri]
 normal=np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0])
 camera_center=-(r.T@t)
 toward=np.einsum('ij,ij->i',normal,camera_center-q.mean(axis=1))
 tri=tri[(np.linalg.norm(normal,axis=1)>1e-15)&(toward>0)]
 # Do not emit any unconnected points as fabricated triangles.
 unique=np.unique(tri.ravel())
 remap=np.full(H*W,-1,dtype=np.int32);remap[unique]=np.arange(len(unique),dtype=np.int32)+offset
 rgb=np.asarray(Image.open(photo).convert('RGB').resize((W,H),Image.Resampling.LANCZOS)).reshape(-1,3)
 vertices.append(world.reshape(-1,3)[unique]);colors.append(rgb[unique]);faces.append(remap[tri]);offset+=len(unique)
 counts[name]={'depth_verified_pixels':int(valid.sum()),'vertices_in_triangles':len(unique),'triangles':len(tri)}
p=np.concatenate(vertices);c=np.concatenate(colors);f=np.concatenate(faces)
with args.output.open('xb') as file:
 file.write(f'ply\nformat binary_little_endian 1.0\nelement vertex {len(p)}\nproperty float x\nproperty float y\nproperty float z\nproperty uchar red\nproperty uchar green\nproperty uchar blue\nelement face {len(f)}\nproperty list uchar int vertex_indices\nend_header\n'.encode())
 a=np.empty(len(p),dtype=[('x','<f4'),('y','<f4'),('z','<f4'),('r','u1'),('g','u1'),('b','u1')])
 for j,k in enumerate('xyz'):a[k]=p[:,j]
 for j,k in enumerate('rgb'):a[k]=c[:,j]
 file.write(a.tobytes())
 fa=np.empty(len(f),dtype=[('n','u1'),('idx','<i4',(3,))]);fa['n']=3;fa['idx']=f
 file.write(fa.tobytes())
result={'vertices':len(p),'triangle_count':len(f),'connected_closed_surface':False,'weld_across_views':False,'face_winding':'front-facing toward originating camera; rejected degenerate/backward','filled_gaps':False,'metric_accuracy':False,'max_edge_rule':'3 times local minimum depth divided by smaller focal length in pixels','views':counts}
args.output.with_suffix('.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result,indent=2))
