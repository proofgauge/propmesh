"""Render the independent animation references in Cycles, never using temporal data.

Use one Blender worker for each shot (or call serially). Individual reference
frames may resume; frame 49 already exists at full precision from make_test.py.
"""
import sys
import os
import json
import time
import subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))


def reference_job(root,log,seconds,minimum,offset=0,stride=1):
    import numpy as np
    import bpy
    import passes
    from fusion import display
    scene=bpy.context.scene
    folder=root/'hq'
    folder.mkdir(exist_ok=True)
    scene.render.use_persistent_data=False
    scene.render.image_settings.file_format='OPEN_EXR_MULTILAYER'
    scene.render.image_settings.color_depth='32'
    scene.render.image_settings.exr_codec='NONE'
    scene.cycles.use_denoising=False
    scene.cycles.use_animated_seed=False
    scene.cycles.use_adaptive_sampling=False
    scene.cycles.seed=93131
    order=[1+x*37%96 for x in range(96)]
    def complete(i):
        return all((folder/f'{i:03}.{suffix}').is_file() for suffix in ('json','npy'))
    # Optional extra CPU slots walk from the far end in disjoint lanes.
    # Stop early where the forward job will take over.
    indices=order if not offset else order[::-1][offset-1::stride]
    for index in indices:
        if offset:
            # Count actual work between workers. Resuming a sparse set
            # can leave widely separated indices only one frame apart.
            remaining=sum(not complete(k) for k in order[:order.index(index)])
            if remaining<5*stride:
                break
        stamp=folder/f'{index:03}'
        if stamp.with_suffix('.json').exists() and stamp.with_suffix('.npy').exists():
            continue
        scene.frame_set(index)
        if index==49:
            data,_=passes.unpack(root/'reference.exr')
            rgb=data['rgb']
            elapsed=json.loads((root/'reference.json').read_text())['seconds']
            count=None
        else:
            tmp=folder/f'reference-{offset}.exr'
            scene.render.filepath=str(tmp)
            start=time.perf_counter()
            count=0
            elapsed=0.
            # Fixed independent samples; the trace duration is a lower
            # bound, never a reason to stop before the requested minimum.
            while count<minimum or elapsed<seconds:
                n=minimum if count==0 else max(1,int((seconds-elapsed)*count/elapsed))
                scene.cycles.time_limit=0.
                scene.cycles.seed=93131+count*241
                scene.cycles.samples=n
                scene.frame_set(index)
                bpy.context.view_layer.update()
                if tmp.exists():
                    tmp.unlink()
                status=bpy.ops.render.render(write_still=True)
                if 'FINISHED' not in status or not tmp.is_file():
                    raise RuntimeError('Incomplete reference render')
                fresh,meta=passes.unpack(tmp)
                if int(meta['cycles.ViewLayer.samples'])!=n:
                    raise RuntimeError('Unexpected sample allocation')
                result=fresh['rgb']
                rgb=result if count==0 else (rgb*count+result*n)/(count+n)
                count+=n
                elapsed=time.perf_counter()-start
            elapsed=time.perf_counter()-start
            tmp.unlink()
        if elapsed<=120:
            raise ValueError('High sample reference needs more than 120 seconds')
        if complete(index):
            continue
        image=stamp.with_suffix(f'.{offset}.partial')
        with image.open('wb') as stream:
            np.save(stream,display(rgb))
        os.replace(image,stamp.with_suffix('.npy'))
        passes.write_json(stamp.with_suffix('.json'),dict(seconds=elapsed,spp=count))
        print(f'REF {index} {elapsed:.3f}s {count}',flush=True)


def worker(root,threads,seconds,minimum,offset=0,stride=1):
    log=root/(f'references-{offset}.log' if offset else 'references.log')
    args=['blender','--factory-startup','-b','-t',str(threads),'--disable-autoexec',
          str(root/'scene.blend'),'--python-exit-code','1','-P',str(HERE/'references.py'),
          '--',str(root),str(log),str(seconds),str(minimum),str(offset),str(stride)]
    with log.open('ab',buffering=0) as out:
        return subprocess.Popen(args,stdout=out,stderr=subprocess.STDOUT)


if __name__=='__main__':
    if 'bpy' in sys.modules:
        args=sys.argv[sys.argv.index('--')+1:]
        reference_job(Path(args[0]),Path(args[1]),float(args[2]),int(args[3]),int(args[4]),int(args[5]))
    else:
        import argparse
        p=argparse.ArgumentParser()
        p.add_argument('root',type=Path)
        p.add_argument('names',nargs='+')
        p.add_argument('--threads',type=int,default=1)
        p.add_argument('--seconds',type=float,default=124.)
        p.add_argument('--minimum',type=int,default=12)
        p.add_argument('--offset',type=int,default=0)
        p.add_argument('--stride',type=int,default=1)
        a=p.parse_args()
        if not 0<=a.offset<=a.stride or a.stride<1 or a.seconds<124 or a.minimum<12:
            p.error('Invalid lane or insufficient reference quality')
        jobs=[worker(a.root.resolve()/name,a.threads,a.seconds,a.minimum,a.offset,a.stride) for name in a.names]
        codes=[job.wait() for job in jobs]
        if any(codes):
            raise SystemExit(codes)
