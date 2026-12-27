"""Decode comparison clips with Blender and test the source-frame alignment."""
import sys
import tempfile
from pathlib import Path
import numpy as np
import bpy
sys.path.insert(0,str(Path(__file__).resolve().parent))
import exhibit
import passes
import fusion


def verify(key,work):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    r=scene.render
    scene.view_settings.view_transform='Standard'
    r.resolution_x=exhibit.W
    r.resolution_y=exhibit.H
    r.resolution_percentage=100
    r.fps=24
    r.fps_base=1
    r.use_sequencer=True
    r.use_compositing=False
    r.image_settings.file_format='OPEN_EXR'
    r.image_settings.exr_codec='NONE'
    r.image_settings.color_mode='RGB'
    r.image_settings.color_depth='32'
    editor=scene.sequence_editor_create()
    tracks=editor.strips if hasattr(editor,'strips') else editor.sequences
    path=exhibit.OUT/(key+'.mp4')
    video=tracks.new_movie('Check',str(path),1,1)
    if video.frame_duration!=96 or abs(video.fps-24)>.00001:
        raise ValueError('Expected a four second movie at 24 fps')
    rows={}
    for frame in [1,49,96]:
        scene.frame_set(frame)
        file=work/f'{frame:03}.exr'
        r.filepath=str(file)
        if 'FINISHED' not in bpy.ops.render.render(write_still=True):
            raise RuntimeError('Movie decoding failed')
        channels,_=passes.read(file)
        rgb=fusion.display(np.stack([channels[c] for c in 'RGB'],axis=-1))
        if frame==49:
            fusion.png(exhibit.ROOT/(key+'-decoded.png'),rgb[::2,::2])
        # Native-resolution row. H.264 chroma subsampling and quantisation
        # introduce losses, so compare both correct and wrong timestamps.
        x,y=exhibit.SHOTS[key][3]
        scores=[]
        for at in [1,49,96]:
            err=[]
            for j,source in enumerate(exhibit.sources(exhibit.ROOT/key,at)):
                target=source[y:y+359,x:x+640]
                got=rgb[476:835,j*640:(j+1)*640]
                err.append(float(np.mean(np.abs(got.astype('f')-target))))
            scores.append(err)
        exact=np.array(scores)[[1,49,96].index(frame)]
        print('DECODED',key,frame,exact,flush=True)
        if not np.allclose(exact,np.min(scores,axis=0)) or max(exact)>25:
            raise AssertionError(f'Decoded frame alignment incorrect {key} {frame}: {scores}')
        rows[str(frame)]=scores
    passes.write_json(Path('qa')/(key+'-decoded.json'),dict(
        frame_count=video.frame_duration,fps=video.fps,
        rows='source frames 1,49,96',columns='reference, ordinary, steady',
        decoded_frame_mae=rows))


if __name__=='__main__':
    with tempfile.TemporaryDirectory() as temp:
        for name in sys.argv[sys.argv.index('--')+1:]:
            verify(name,Path(temp))
