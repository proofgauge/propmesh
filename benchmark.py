"""Compare *whole* consecutive-frame costs on one CPU worker.

All measured trace, guide I/O, reconstruction and PNG conversion costs count.
Bench the centre before timing the independent, plain Cycles baseline.
No access to the comparison image until both sides have been timed.
"""
import json
from pathlib import Path
import sys
import time
import tempfile
import numpy as np
import bpy
sys.path.insert(0,str(Path(__file__).resolve().parent))
import passes
import trace
import fusion as f
import projection
from analyze import WIDTH,atomic,errors


def plain(sc,folder,i,n):
    sc.frame_set(i)
    sc.render.use_persistent_data=False
    sc.cycles.use_denoising=False
    sc.cycles.use_animated_seed=False
    sc.cycles.use_adaptive_sampling=False
    sc.cycles.time_limit=0.
    sc.cycles.seed=527
    sc.cycles.samples=n
    sc.render.image_settings.file_format='OPEN_EXR_MULTILAYER'
    sc.render.image_settings.color_depth='32'
    sc.render.image_settings.exr_codec='NONE'
    path=folder/'plain.exr'
    sc.render.filepath=str(path)
    bpy.context.view_layer.update()
    clock=time.process_time()
    start=time.perf_counter()
    status=bpy.ops.render.render(write_still=True)
    if 'FINISHED' not in status:
        raise RuntimeError('Incomplete baseline')
    raw,meta=passes.unpack(path)
    if int(meta['cycles.ViewLayer.samples'])!=n:
        raise RuntimeError('Unexpected sample count')
    out=f.display(raw['rgb'])
    f.png(folder/'plain.png',out)
    return out,dict(frame=i,spp=n,wall=time.perf_counter()-start,cpu=time.process_time()-clock)


def open_scene(d):
    bpy.ops.wm.open_mainfile(filepath=str(d/'scene.blend'),load_ui=False,use_scripts=False)
    sc=bpy.context.scene
    sc.render.threads_mode='FIXED'
    sc.render.threads=1
    return sc


def calibrate(d,tmp):
    root=d/'cache'
    width=WIDTH[d.name]
    info=json.loads((root/'setup.json').read_text())
    sc=open_scene(d)
    trace.setup(sc,'CPU')
    # Precomputation previously executed with up to four CPU threads.
    # Charge the full wall time x4 as a conservative processor budget.
    pre=next(p for p in (root/'plate.json',root/'fixed.json') if p.is_file())
    cpu=time.process_time()
    wall=time.perf_counter()
    fixed=f.prepare_reference(root/'fixed.npz',width)
    plate=projection.open_plate(root) if (root/'plate.npz').exists() else None
    seconds=json.loads(pre.read_text())['seconds']
    setup_wall=(time.perf_counter()-wall+seconds)/96
    setup_cpu=(time.process_time()-cpu+4*seconds)/96
    window={}
    def prepare(src,i):
        data=passes.load(src/f'raw-{i:06}.npz')
        if plate is not None:
            window[i]=projection.prepare(data,i,plate,width)
        else:
            window[i]=f.prepare(data,fixed,info['moving_ids'],width,sparse=d.name=='chamber')
    # Each frame enters the sliding window once. Charge exactly one new entry.
    for i in (48,50):
        prepare(root,i)
    wall=time.perf_counter()
    cpu=time.process_time()
    trace.capture(sc,tmp,49,info)
    prepare(tmp,49)
    linear=f.resolve(49,window)[0]
    if d.name in ('chamber','grove'):
        linear=f.silhouettes(linear,window[49])
    out=f.display(linear)
    f.png(tmp/'output.png',out)
    steady_cpu=time.process_time()-cpu
    steady_wall=time.perf_counter()-wall
    data=dict(shot=d.name,threads=1,new_spp=info['spp'],cpu=steady_cpu,wall=steady_wall,
              amortized_wall=setup_wall,amortized_cpu_upper=setup_cpu,
              budget_cpu=steady_cpu+setup_cpu)
    del window,plate,fixed
    sc=open_scene(d)
    n=2
    while True:
        default,cost=plain(sc,tmp,49,n)
        if cost['cpu']>=data['budget_cpu']:
            break
        n=max(n+1,round(n*data['budget_cpu']/cost['cpu']))
    ref=f.display(passes.unpack(d/'reference.exr')[0]['rgb'])
    mae,rmse=errors(out,ref)
    maeb,rmseb=errors(default,ref)
    data.update(ordinary_spp=n,ordinary_cpu=cost['cpu'],ordinary_wall=cost['wall'],
                mae=mae,rmse=rmse,ordinary_mae=maeb,ordinary_rmse=rmseb,
                ratio_mae=mae/maeb,ratio_rmse=rmse/rmseb)
    print('CALIBRATION',data,flush=True)
    dst=d/'ordinary'
    dst.mkdir(exist_ok=True)
    atomic(dst/'049.npy',default)
    passes.write_json(dst/'049.json',cost)
    atomic(d/'bench.npy',out)
    passes.write_json(d/'bench.json',data)


def sequence(d,tmp):
    sc=open_scene(d)
    meta=json.loads((d/'bench.json').read_text())
    n=meta['ordinary_spp']
    dest=d/'ordinary'
    for i in range(1,97):
        a=dest/f'{i:03}.npy'
        b=a.with_suffix('.json')
        if a.exists() and b.exists() and json.loads(b.read_text())['spp']==n:
            continue
        result,cost=plain(sc,tmp,i,n)
        atomic(a,result)
        passes.write_json(b,cost)
        print('BASE',d.name,cost,flush=True)


if __name__=='__main__':
    mode,*names=sys.argv[sys.argv.index('--')+1:]
    for name in names:
        d=(Path('build')/name).resolve()
        with tempfile.TemporaryDirectory(dir=d) as tmp:
            {'calibrate':calibrate,'sequence':sequence}[mode](d,Path(tmp))
