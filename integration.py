"""Check adaptive sample allocation and the live bpy entry point."""
import sys
from pathlib import Path
import tempfile
import json
import numpy as np
import bpy
sys.path.insert(0,str(Path(__file__).resolve().parent))
import scenes
import trace
import steady
import passes


def test(root):
    scenes.chamber()
    s=bpy.context.scene
    s.render.resolution_percentage=20
    s.frame_set(49)
    engine=s.render.engine
    trace.setup(s,'CPU')
    layer=bpy.context.view_layer
    layer.cycles.pass_debug_sample_count=True
    s.cycles.samples=32
    s.cycles.adaptive_min_samples=6
    s.cycles.use_adaptive_sampling=True
    s.cycles.adaptive_threshold=.22/np.sqrt(32)
    s.render.filepath=str(root/'counts.exr')
    bpy.ops.render.render(write_still=True)
    data,_=passes.read(root/'counts.exr')
    counts=data[layer.name+'.Debug Sample Count.X']*s.cycles.samples
    samples,n=np.unique(counts,return_counts=True)
    print('Allocation',list(zip(samples.tolist(),n.tolist())),flush=True)
    assert len(samples)>1 and counts.max()<=32
    layer.cycles.pass_debug_sample_count=False
    # Snapshotting a live scene cannot change the current camera or frame.
    s.render.resolution_percentage=10
    cam=s.camera.name
    steady.bpy_sequence(s,root/'live','49',1.,'CPU',
                        ['--samples','1','--fixed-samples','5','--sparse'])
    assert (root/'live/000049.png').is_file()
    assert s.camera.name==cam and s.frame_current==49 and s.render.engine==engine
    print('Live snapshot OK',flush=True)
    scenes.reset()
    s=bpy.context.scene
    s.render.resolution_percentage=10
    scenes.camera((2,2,2),(0,0,0),50)
    bpy.ops.mesh.primitive_cube_add()
    steady.bpy_sequence(s,root/'still','48-50',1.,'CPU',['--samples','2','--fixed-samples','8'])
    data={(root/f'still/{i:06}.png').read_bytes() for i in range(48,51)}
    assert len(data)==1
    assert json.loads((root/'still/000049.json').read_text())['static']
    assert not list((root/'still/cache').glob('*/raw-*.npz'))
    print('Fixed scene reused OK',flush=True)


if __name__=='__main__':
    with tempfile.TemporaryDirectory() as tmp:
        test(Path(tmp))
