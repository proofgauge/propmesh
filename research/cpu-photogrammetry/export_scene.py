"""Export own COLMAP reconstruction into portable JSON for the CPU depth experiment."""
import argparse,json
from pathlib import Path
import pycolmap as pc
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('sparse_model', type=Path)
p.add_argument('output',type=Path)
a=p.parse_args()
if a.output.exists():p.error('output already exists')
r=pc.Reconstruction(a.sparse_model)
data={'xyz':[p.xyz.tolist() for p in r.points3D.values()],'rgb':[p.color.tolist() for p in r.points3D.values()],'cameras':{}}
for im in r.images.values():
 if not im.has_pose:continue
 t=im.cam_from_world();c=im.camera
 if c.model != pc.CameraModelId.SIMPLE_RADIAL:
  p.error("this experiment only accepts SIMPLE_RADIAL input")
 data['cameras'][im.name]={'rotation':t.rotation.matrix().tolist(),'translation':t.translation.tolist(),'params':c.params.tolist(),'width':c.width,'height':c.height}
a.output.write_text(json.dumps(data,allow_nan=False)+'\n')
