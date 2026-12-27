"""Cycles capture and deterministic background / receiver separation."""
import bpy
from pathlib import Path
import time
import math
import numpy as np
import passes


def choose(scene,kind):
    scene.render.engine='CYCLES'
    if kind=='OPTIX':
        p=bpy.context.preferences.addons['cycles'].preferences
        try:
            p.compute_device_type='OPTIX'
            p.refresh_devices()
            devices=[d for d in p.devices if d.type=='OPTIX']
        except (TypeError,RuntimeError):
            devices=[]
        if not devices:
            raise RuntimeError('No OptiX device in this Blender build. Request --device CPU explicitly.')
        for d in p.devices:
            d.use=(d.type=='OPTIX')
        scene.cycles.device='GPU'
        return [d.name for d in devices]
    scene.cycles.device='CPU'
    return ['CPU']


def animated(o):
    return o and getattr(o,'animation_data',None) is not None


def moves(o):
    while o:
        if animated(o) or animated(o.data) or o.constraints:
            return True
        if getattr(o.data,'shape_keys',None) or o.instance_type!='NONE':
            return True
        if any(m.type not in ('BEVEL','WEIGHTED_NORMAL','SUBSURF','MIRROR','SOLIDIFY','TRIANGULATE')
               for m in o.modifiers):
            return True
        for slot in o.material_slots:
            mat=slot.material
            if mat and (animated(mat) or animated(mat.node_tree)):
                return True
        o=o.parent
    return False


def setup(scene,device):
    chosen=choose(scene,device)
    scene.render.use_persistent_data=True
    scene.render.use_compositing=False
    scene.render.use_sequencer=False
    scene.render.use_motion_blur=False
    scene.render.use_border=False
    scene.render.use_crop_to_border=False
    scene.render.use_file_extension=True
    scene.render.use_multiview=False
    scene.render.image_settings.file_format='OPEN_EXR_MULTILAYER'
    scene.render.image_settings.exr_codec='NONE'
    scene.render.image_settings.color_depth='32'
    scene.cycles.use_denoising=False
    scene.cycles.time_limit=0
    scene.cycles.use_animated_seed=False
    scene.cycles.sample_offset=0
    layer=bpy.context.view_layer
    for vl in scene.view_layers:
        vl.use=vl==layer
    layer.use_pass_z=True
    layer.use_pass_normal=True
    layer.use_pass_vector=True
    layer.use_pass_object_index=True
    layer.use_pass_diffuse_color=True
    ids=[]
    index=0
    fixed_lighting=not (animated(scene.world) or
               animated(getattr(scene.world,'node_tree',None)) or len(scene.timeline_markers))
    for obj in scene.objects:
        if obj.type=='LIGHT' and moves(obj):
            fixed_lighting=False
        if obj.type in ('EMPTY','CAMERA','LIGHT','ARMATURE') or (obj.hide_render and not moves(obj)):
            continue
        index+=1
        if index>32767:
            raise ValueError('Object index exceeds Cycles range')
        obj.pass_index=index
        if moves(obj):
            ids.append(index)
    camera_motion=moves(scene.camera)
    return dict(device=chosen,layer=layer.name,can_cache=fixed_lighting and not camera_motion,
                can_project=bool(fixed_lighting and camera_motion and not ids and
                                 scene.camera and scene.camera.data.type=='PERSP'),
                moving_ids=ids)


def render(sc,f,root,n,seed,adaptive=True):
    sc.frame_set(f)
    c=sc.cycles
    c.seed=seed
    c.samples=n
    c.use_adaptive_sampling=adaptive and n>=5
    if c.use_adaptive_sampling:
        c.adaptive_min_samples=max(2,n//5)
        c.adaptive_threshold=min(.18,.22/math.sqrt(n))
    path=root/'passes.exr'
    sc.render.filepath=str(path.resolve())
    t=time.perf_counter()
    for attempt in range(2):
        if path.exists():
            path.unlink()
        bpy.context.view_layer.update()
        status=bpy.ops.render.render(write_still=True)
        if 'FINISHED' not in status:
            raise RuntimeError('Cycles capture interrupted')
        layer=bpy.context.view_layer.name
        raw,meta=passes.unpack(path,layer)
        path.unlink()
        # Invalidate a stale persistent render session if its film retained
        # the previous sample count at the same frame.
        if int(meta.get(f'cycles.{layer}.samples',n))==n:
            break
        sc.render.use_persistent_data=False
    else:
        raise RuntimeError('Cycles did not honour the requested sample count')
    cost=time.perf_counter()-t
    return raw,cost


def measure_budget(sc,root,frame,budget,override,width=7,radius=1):
    # Measure the actual resolution and guides, using a 1 and 3 spp probe.
    if override:
        return dict(spp=override,manual=True)
    t0=time.perf_counter()
    import fusion
    pilot,a=render(sc,frame,root,1,71)
    t=time.perf_counter()
    test=root/'pilot.npz'
    passes.pack(test,pilot)
    pilot=passes.load(test)
    test.unlink()
    fusion.prepare(pilot,None,[],width)
    window={i:pilot for i in range(-radius,radius+1)}
    test=root/'pilot.png'
    fusion.png(test,fusion.display(fusion.resolve(0,window)[0]))
    test.unlink()
    post=time.perf_counter()-t
    del pilot,window
    _,b=render(sc,frame,root,3,71)
    slope=max(.001,b/5,(b-a)/2)
    overhead=max(0.,b-3*slope)
    target=max(1,min(8192,int((budget*.94-overhead-post)/slope)))
    return dict(spp=target,manual=False,probe1=a,probe3=b,slope=slope,
                estimated_render=target*slope+overhead,post_estimate=post,
                exceeds_budget=target*slope+overhead+post>budget,
                probe_seconds=time.perf_counter()-t0)


def static_scene(sc,root,frame,info,quality):
    if not info['cache'] or ((root/'fixed.npz').exists() and (root/'fixed.json').exists()):
        return
    sc.frame_set(frame)
    t=time.perf_counter()
    movers=[obj for obj in sc.objects if obj.pass_index in info['moving_ids'] and
            not obj.hide_render and obj.type not in ('EMPTY','CAMERA','ARMATURE','LIGHT')]
    try:
        for o in movers:
            o.hide_render=True
        low,_=render(sc,frame,root,info['spp'],info['seed'])
        high,_=render(sc,frame,root,quality,38171)
        low['clean']=high['rgb']
        low['material']=high['albedo']
        passes.pack(root/'fixed.npz',low)
    finally:
        for o in movers:
            o.hide_render=False
    passes.write_json(root/'fixed.json',dict(seconds=time.perf_counter()-t,samples=quality))


def capture(sc,root,frame,info,retry=False):
    file=root/f'raw-{frame:06}.npz'
    if file.exists() and file.with_suffix('.json').exists() and not retry:
        return
    start=time.perf_counter()
    seed=info['seed']+(0 if info['cache'] else (frame*1583)%10000019)
    data,render_s=render(sc,frame,root,info['spp'],seed)
    passes.pack(file,data)
    elapsed=time.perf_counter()-start
    passes.write_json(file.with_suffix('.json'),dict(frame=frame,seed=seed,render_s=render_s,raw_s=elapsed))
    print(f'TRACED {frame} {render_s:.4f} s, with cache IO {elapsed:.4f} s',flush=True)
