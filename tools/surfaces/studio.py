"""Headless, code-only material preview stage, in metres. No HDRI or denoising."""
import argparse
import os
import sys
from pathlib import Path
from math import radians
import time

import bpy
from mathutils import Vector

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from materials import make,apply,names

def point(obj,p):
    obj.rotation_euler=(Vector(p)-obj.location).to_track_quat('-Z','Y').to_euler()


def neutral(col):
    m=bpy.data.materials.new('Neutral')
    if bpy.app.version[0]<5:
        m.use_nodes=True
    b=m.node_tree.nodes.get('Principled BSDF')
    b.inputs['Base Color'].default_value=(*col,1)
    b.inputs['Roughness'].default_value=.62
    b.inputs['Emission Color'].default_value=(*col,1)
    b.inputs['Emission Strength'].default_value=.18
    b.inputs['Specular IOR Level'].default_value=.09
    return m


def setup(width,height,samples,threads):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene
    s.render.engine='CYCLES'
    s.cycles.device='CPU'
    s.cycles.samples=samples
    s.cycles.use_denoising=False
    s.cycles.use_adaptive_sampling=False
    s.cycles.max_bounces=5
    s.cycles.diffuse_bounces=1
    s.cycles.glossy_bounces=3
    s.cycles.transmission_bounces=5
    s.cycles.seed=431
    s.render.threads_mode='FIXED'
    s.render.threads=threads
    s.render.resolution_x=width
    s.render.resolution_y=height
    s.render.resolution_percentage=100
    s.render.image_settings.file_format='JPEG'
    s.render.image_settings.quality=95
    s.view_settings.view_transform='AgX'
    s.view_settings.look='AgX - Medium High Contrast'
    s.world=bpy.data.worlds.new('Soft north light')
    s.world.color=(.26,.279,.328)
    bpy.ops.object.camera_add(location=(0,-2.15,.582))
    s.camera=bpy.context.object
    s.camera.data.type='ORTHO'
    s.camera.data.ortho_scale=1.285
    point(s.camera,(0,0,.139))
    for pos,energy,w,h,tint in [
        ((-.74,-.78,1.22),31,.89,.79,(1,.901,.787)),
        ((.14,.61,.93),23,1.66,.23,(.81,.89,1.)),
        ((1.07,-.52,.54),9.3,.104,.69,(1.,.967,.89))]:
        bpy.ops.object.light_add(type='AREA',location=pos)
        lamp=bpy.context.object
        lamp.data.energy=energy
        lamp.data.shape='RECTANGLE'
        lamp.data.size=w
        lamp.data.size_y=h
        lamp.data.color=tint
        point(lamp,(0,0,.11))
    bpy.ops.mesh.primitive_plane_add(size=14)
    bpy.context.object.data.materials.append(neutral((.085,.086,.09)))
    return s


def samples(offset,material):
    bpy.ops.mesh.primitive_cube_add(size=1,location=(offset-.144,.032,.1425))
    panel=bpy.context.object
    panel.dimensions=(.252,.041,.285)
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    panel.rotation_euler.z=radians(-14)
    apply(panel,material)
    bevel=panel.modifiers.new('Rolled edge','BEVEL')
    bevel.width=.004
    bevel.segments=4
    bevel.harden_normals=True
    panel.modifiers.new('Stable face normals','WEIGHTED_NORMAL')
    bpy.ops.mesh.primitive_uv_sphere_add(segments=96,ring_count=64,radius=.134,
            location=(offset+.143,-.014,.134))
    orb=bpy.context.object
    for p in orb.data.polygons:
        p.use_smooth=True
    orb.data.materials.append(material)
    return panel,orb


def plate(name,out,args):
    start=time.monotonic()
    s=setup(1280,400,args.samples,args.threads)
    for side in (-1,1):
        m=make(name,age=0. if side<0 else 1.,resolution=args.size,distance=.22,pack=False)
        samples(side*.318,m)
    s.render.filepath=str(out/(name+'.jpg'))
    bpy.ops.render.render(write_still=True)
    print('RESULT',name,round(time.monotonic()-start,2),flush=True)


def detail(name,out,args):
    start=time.monotonic()
    s=setup(1254,836,args.samples,args.threads)
    m=make(name,age=.63,resolution=2048,distance=.1,pack=False)
    panel,orb=samples(.023,m)
    panel.rotation_euler.z=radians(-8)
    s.camera.data.ortho_scale=.138
    target=(-.054,-.003,.223)
    s.camera.location=(.003,-.099,.252)
    point(s.camera,target)
    s.render.filepath=str(out/('macro-'+name+'.jpg'))
    bpy.ops.render.render(write_still=True)
    print('DETAIL',name,round(time.monotonic()-start,2),flush=True)


DETAILS=['limestone','marble_green','plaster','terracotta','oak','olive','wool_coarse',
         'linen','belt_leather','papyrus','verdigris','ancient_glass']


def main(args):
    p=argparse.ArgumentParser()
    p.add_argument('out',type=Path)
    p.add_argument('keys',nargs='*')
    p.add_argument('--detail',action='store_true')
    p.add_argument('--samples',type=int,default=12)
    p.add_argument('--size',type=int,default=1024)
    p.add_argument('--threads',type=int,default=4)
    p.add_argument('--skip',action='store_true')
    args=p.parse_args(args)
    out=args.out.resolve()
    out.mkdir(parents=True,exist_ok=True)
    for name in args.keys or (DETAILS if args.detail else names()):
        f=out/(('macro-' if args.detail else '')+name+'.jpg')
        if not args.skip or not f.is_file():
            (detail if args.detail else plate)(name,out,args)


if __name__=='__main__':
    main(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else sys.argv[1:])
