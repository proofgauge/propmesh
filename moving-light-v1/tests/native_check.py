"""Hold solar angles and exposure fixed. Only the card transforms advance."""
import bpy,json,sys
from pathlib import Path
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
from blender_demo import stage,attach,render

if not bpy.app.background or bpy.data.filepath or '--factory-startup' not in sys.argv:
    raise RuntimeError('Open an empty background process')
for name in ('coast','moon','leaves'):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    t=json.loads((root/'work'/(name+'.json')).read_text())
    s=t['settings']
    for f in t['frames']:
        for k in ('sun','moon','sky'):f[k]=t['frames'][0][k]
    scene=stage(s)
    attach(scene,t,world=True,adjust_range=True)
    for i in (1,96,192):
        scene.frame_set(i)
        render(scene,480,5,root/'work'/(name+'-card-'+str(i)+'.jpg'))
