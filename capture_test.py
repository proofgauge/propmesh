"""Prepare full-resolution test inputs. Use Blender background mode."""
import sys
from pathlib import Path
import bpy
sys.path.insert(0,str(Path(__file__).resolve().parent))
import trace
import passes
import json

def run(name,output,frames,samples=1):
    folder=Path(output).resolve()/name
    bpy.ops.wm.open_mainfile(filepath=str(folder/'scene.blend'),load_ui=False,use_scripts=False)
    sc=bpy.context.scene
    root=folder/'cache'
    root.mkdir(exist_ok=True)
    info=trace.setup(sc,'CPU')
    info.update(seed=527,spp=samples,cache=info['can_cache'])
    passes.write_json(root/'setup.json',info)
    for frame in frames:
        trace.capture(sc,root,frame,info)
    trace.static_scene(sc,root,49,info,max(20,samples*6))


if __name__=='__main__':
    folder,mode,*names=sys.argv[sys.argv.index('--')+1:]
    for name in names:
        run(name,folder,range(46,53) if mode=='probe' else range(1,97))
