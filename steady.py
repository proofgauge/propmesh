#!/usr/bin/env python3
"""Deterministic short-window Cycles reconstruction. Usable as CLI or from bpy."""
from pathlib import Path
import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import time
import shutil
import tempfile

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
VERSION=4


def arguments(argv):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('scene',type=Path)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--frames',default='1-96',help='Frame number or inclusive range start-end')
    parser.add_argument('--budget',type=float,default=3.,help='Target seconds per output frame')
    parser.add_argument('--device',choices=('OPTIX','CPU'),default='CPU')
    parser.add_argument('--seed',type=int,default=527)
    parser.add_argument('--samples',type=int,help='Override pilot')
    parser.add_argument('--radius',type=int,default=1,choices=range(1,5))
    parser.add_argument('--patch',type=int,default=7,choices=range(3,21))
    parser.add_argument('--fixed-samples',type=int,default=20)
    parser.add_argument('--sparse',action='store_true',help='Reduce isolated indirect-light changes')
    parser.add_argument('--silhouettes',action='store_true',help='Estimate subpixel area on one-sample motion silhouettes')
    parser.add_argument('--cache',choices=('auto','off'),default='auto')
    parser.add_argument('--redo',action='store_true',help='Retrace the requested frame numbers')
    parser.add_argument('--exr',action='store_true',help='Also save scene-linear RGB OpenEXR')
    parser.add_argument('--threads',type=int,default=4)
    parser.add_argument('--blender',default='blender')
    parser.add_argument('--baseline',action='store_true',help='Also export the unprocessed input')
    args=parser.parse_args(argv)
    if not (0<args.budget<86400 and 0<=args.seed<2**30 and 0<args.threads<=256 and
            1<=args.fixed_samples<=65536 and (args.samples is None or 1<=args.samples<=65536)):
        parser.error('Invalid time, sampling, seed or thread count')
    if not re.fullmatch(r'[0-9]+(-[0-9]+)?',args.frames):
        parser.error('Expected a nonnegative frame or range')
    span=list(map(int,args.frames.split('-')))
    args.first,args.last=span[0],span[-1]
    if args.last<args.first:
        parser.error('Reversed span')
    return args


def fingerprint(a):
    import bpy
    h=hashlib.sha256()
    h.update(bpy.app.version_string.encode())
    # The snapshot parent is a fresh temporary directory at every launch.
    if a.scene.name!='capture.blend':
        h.update(str(a.scene.resolve()).encode())
    with a.scene.open('rb') as f:
        for chunk in iter(lambda:f.read(1<<20),b''):
            h.update(chunk)
    h.update(str((VERSION,a.device,a.seed,a.budget,a.samples,a.fixed_samples,a.cache,a.threads,a.patch,a.radius,a.sparse,a.silhouettes)).encode())
    return h.hexdigest()


def save_linear(path,image):
    import bpy
    import numpy as np
    h,w=image.shape[:2]
    layer=bpy.data.images.new('RGB',width=w,height=h,float_buffer=True,alpha=False)
    try:
        data=np.ones((h,w,4),dtype=np.float32)
        data[:,:,:3]=image[::-1]
        layer.pixels.foreach_set(data.ravel())
        layer.file_format='OPEN_EXR'
        layer.filepath_raw=str(path.resolve())
        layer.save()
    finally:
        bpy.data.images.remove(layer)


def process(scene,a):
    """Run on the current bpy scene. The caller works on an expendable copy."""
    import bpy
    import trace
    import passes
    import fusion
    import projection
    dst=a.out.resolve()
    dst.mkdir(parents=True,exist_ok=True)
    if a.first<scene.frame_start or a.last>scene.frame_end:
        raise ValueError('Requested frames are outside the scene range')
    scene.render.threads_mode='FIXED'
    scene.render.threads=a.threads
    cache_key=fingerprint(a)
    root=dst/'cache'/cache_key[:16]
    root.mkdir(exist_ok=True,parents=True)
    info=trace.setup(scene,a.device)
    path=root/'setup.json'
    if path.exists():
        info=json.loads(path.read_text())
    else:
        info.update(cache=info['can_cache'] and a.cache!='off',seed=a.seed,budget=a.budget,
                    project=info['can_project'] and a.cache!='off')
        info.update(trace.measure_budget(scene,root,a.first,a.budget,a.samples,a.patch,a.radius))
        passes.write_json(path,info)
    if info.get('exceeds_budget'):
        print('WARNING: even one sample plus processing exceeds the requested budget',flush=True)
    passes.write_json(dst/'settings.json',dict(info,cache_key=cache_key,patch=a.patch,radius=a.radius))
    todo=[]
    for i in range(a.first,a.last+1):
        out=dst/f'{i:06}.png'
        marker=out.with_suffix('.json')
        if not a.redo and out.exists() and marker.exists():
            old=json.loads(marker.read_text())
            if (old.get('config')==[cache_key,a.patch,a.radius] and
                (not a.exr or out.with_suffix('.exr').exists()) and
                (not a.baseline or (dst/f'input-{i:06}.png').exists())):
                continue
        todo.append(i)
    if not todo:
        return info
    trace.static_scene(scene,root,scene.frame_start,info,max(a.fixed_samples,info['spp']*4))
    fixed=fusion.prepare_reference(root/'fixed.npz',a.patch)
    if fixed is not None and not info['moving_ids']:
        # A completely static shot needs exactly one pair of renders.
        for frame in todo:
            tick=time.perf_counter()
            out=dst/f'{frame:06}.png'
            if a.baseline:
                fusion.png(dst/f'input-{frame:06}.png',fusion.display(fixed['rgb']))
            if a.exr:
                save_linear(out.with_suffix('.exr'),fixed['clean'])
            fusion.png(out,fusion.display(fixed['clean']))
            passes.write_json(out.with_suffix('.json'),dict(seconds=time.perf_counter()-tick,
                frame=frame,config=[cache_key,a.patch,a.radius],static=True))
        return info
    plate=None
    if info['project']:
        projection.bake(scene,root)
        plate=projection.open_plate(root)
    window={}
    traced=set()
    for frame in todo:
        tick=time.perf_counter()
        (dst/f'{frame:06}.json').unlink(missing_ok=True)
        lo=max(scene.frame_start,frame-a.radius)
        hi=min(scene.frame_end,frame+a.radius)
        window={i:r for i,r in window.items() if lo<=i<=hi}
        for neighbour in range(lo,hi+1):
            if neighbour in window:
                continue
            if neighbour not in traced:
                trace.capture(scene,root,neighbour,info,a.redo and a.first<=neighbour<=a.last)
                traced.add(neighbour)
            raw=passes.load(root/f'raw-{neighbour:06}.npz')
            if plate is not None:
                window[neighbour]=projection.prepare(raw,neighbour,plate,a.patch)
            else:
                window[neighbour]=fusion.prepare(raw,fixed,info['moving_ids'],a.patch,sparse=a.sparse)
        linear,report=fusion.resolve(frame,window)
        if a.silhouettes and info['spp']==1 and info['cache']:
            linear=fusion.silhouettes(linear,window[frame])
        out=dst/f'{frame:06}.png'
        if a.baseline:
            fusion.png(dst/f'input-{frame:06}.png',fusion.display(window[frame]['rgb']))
        if a.exr:
            save_linear(out.with_suffix('.exr'),linear)
        fusion.png(out,fusion.display(linear))
        report.update(seconds=time.perf_counter()-tick,frame=frame,config=[cache_key,a.patch,a.radius])
        passes.write_json(out.with_suffix('.json'),report)
        print('READY',frame,report['seconds'],flush=True)
    return info


def bpy_sequence(scene,out,frames='1-96',budget=3.,device='CPU',extra=()):
    """Snapshot a live scene to a private temporary .blend without changing its render settings."""
    import bpy
    p=Path(out).resolve()
    p.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=p) as folder:
        snap=Path(folder)/'capture.blend'
        scene_owner=bpy.context.window
        if scene_owner is None or scene_owner.scene!=scene:
            raise ValueError('Make the scene active before calling bpy_sequence')
        bpy.ops.wm.save_as_mainfile(filepath=str(snap),copy=True,relative_remap=True)
        return launch([str(snap),'--out',str(p),'--frames',frames,'--budget',str(budget),
                       '--device',device,'--blender',bpy.app.binary_path,*extra])


def launch(argv):
    p=arguments(argv)
    if not p.scene.is_file():
        raise FileNotFoundError(p.scene)
    exe=shutil.which(p.blender)
    if not exe:
        raise RuntimeError('Install Blender or set --blender /path/to/blender')
    cmd=[exe,'--background','--factory-startup','--disable-autoexec','-t',str(p.threads),
         str(p.scene.resolve()),'--python-exit-code','1','--python',str(Path(__file__).resolve()),'--',*argv]
    env=os.environ.copy()
    env.setdefault('OPENBLAS_NUM_THREADS','1')
    subprocess.run(cmd,check=True,env=env)


if __name__=='__main__':
    if 'bpy' in sys.modules and '--' in sys.argv:
        import bpy
        process(bpy.context.scene,arguments(sys.argv[sys.argv.index('--')+1:]))
    else:
        launch(sys.argv[1:])
