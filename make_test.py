"""Create the procedural .blend, then trace the independent reference at frame 49."""
from pathlib import Path
import sys
import time
import json
import bpy
sys.path.insert(0,str(Path(__file__).resolve().parent))
import scenes


def build(name,root,seconds=135):
    out=Path(root).resolve()/name
    out.mkdir(parents=True,exist_ok=True)
    getattr(scenes,name)()
    sc=bpy.context.scene
    sc.frame_set(49)
    sc.cycles.samples=48
    sc.render.filepath='//stills/'
    bpy.ops.wm.save_as_mainfile(filepath=str(out/'scene.blend'),compress=True)
    sc.render.image_settings.file_format='OPEN_EXR_MULTILAYER'
    sc.render.image_settings.exr_codec='NONE'
    sc.render.image_settings.color_depth='32'
    sc.render.filepath=str(out/'reference.exr')
    sc.cycles.time_limit=seconds
    sc.cycles.samples=4096
    sc.cycles.use_adaptive_sampling=False
    sc.cycles.use_animated_seed=False
    sc.cycles.seed=93131
    sc.cycles.use_denoising=False
    t=time.perf_counter()
    bpy.ops.render.render(write_still=True)
    elapsed=time.perf_counter()-t
    (out/'reference.json').write_text(json.dumps(dict(seconds=elapsed,frame=49),indent=2))
    if elapsed<=120:
        raise RuntimeError('Reference took less than two minutes')


if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:]
    for scene in args[1:]:
        build(scene,args[0])
