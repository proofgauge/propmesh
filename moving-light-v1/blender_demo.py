"""Load the examples, test native light keys, render or time Cycles."""
import argparse,json,sys,time,math,csv
from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from blender_rig import attach
from common import lighting,screen


def material(name,params):
    tex,scale,rough,metal=params
    mat=bpy.data.materials.new(name)
    mat.use_nodes=True
    tree=mat.node_tree
    nodes=tree.nodes
    surface=nodes.get('Principled BSDF')
    surface.inputs['Roughness'].default_value=rough
    surface.inputs['Metallic'].default_value=metal
    col=nodes.new('ShaderNodeVertexColor')
    col.layer_name='Tint'
    final=col.outputs[0]
    if tex:
        color=nodes.new('ShaderNodeTexImage')
        color.image=bpy.data.images.load(str(ROOT/'maps'/(tex+'_color.jpg')),check_existing=True)
        if not color.image.packed_file:color.image.pack()
        mix=nodes.new('ShaderNodeMixRGB')
        mix.blend_type='MULTIPLY'
        mix.inputs[0].default_value=1.
        tree.links.new(color.outputs[0],mix.inputs[1])
        tree.links.new(final,mix.inputs[2])
        final=mix.outputs[0]
    tree.links.new(final,surface.inputs[0])
    if name in ('WickLight','Fire','Ember'):
        surface.inputs['Emission Color'].default_value=(1.,.346,.055,1.) if name!='Ember' else (1.,.057,.008,1.)
        surface.inputs['Emission Strength'].default_value=.76 if name=='Ember' else 6.
        if name=='Fire':
            tree.links.new(final,surface.inputs['Emission Color'])
            surface.inputs['Emission Strength'].default_value=2.1
    return mat


def stage(s):
    scene=bpy.context.scene
    scene.render.engine='CYCLES'
    scene.cycles.device='CPU'
    scene.cycles.use_denoising=False
    scene.cycles.use_adaptive_sampling=False
    scene.cycles.max_bounces=3
    scene.cycles.transparent_max_bounces=8
    scene.render.resolution_percentage=100
    scene.render.use_persistent_data=True
    scene.render.use_motion_blur=False
    cam=bpy.data.cameras.new('View')
    obj=bpy.data.objects.new('View',cam)
    scene.collection.objects.link(obj)
    scene.camera=obj
    eye,look,fov=s['camera']
    obj.location=eye
    obj.rotation_euler=(Vector(look)-Vector(eye)).to_track_quat('-Z','Y').to_euler()
    cam.angle=math.radians(fov)
    cam.clip_end=1700
    cam.clip_start=.015
    with np.load(ROOT/'work'/(s['room']+'.npz')) as group:
        points=group['v']
        tri=group['f']
        mats=json.loads(group['mats'].item())
        material_table={}
        vi=fi=0
        for name,key,n,k in json.loads(group['ranges'].item()):
            if key not in material_table:material_table[key]=material(key,mats[key])
            mesh=bpy.data.meshes.new(name)
            data=points[vi:vi+n]
            idx=(tri[fi:fi+k,:3]-vi).ravel()
            mesh.vertices.add(n)
            mesh.vertices.foreach_set('co',data[:,:3].ravel())
            mesh.loops.add(3*k)
            mesh.loops.foreach_set('vertex_index',idx)
            mesh.polygons.add(k)
            mesh.polygons.foreach_set('loop_start',np.arange(0,3*k,3,dtype='i'))
            mesh.update()
            color=mesh.color_attributes.new(name='Tint',type='FLOAT_COLOR',domain='POINT')
            color.data.foreach_set('color',np.float32(np.c_[data[:,12:15],np.ones(n)]).ravel())
            uv=mesh.uv_layers.new(name='UV')
            coords=np.float32(data[idx,10:12])
            coords[:,1]=1-coords[:,1]
            uv.data.foreach_set('uv',coords.ravel())
            mesh.polygons.foreach_set('use_smooth',np.ones(k,dtype=bool))
            mesh.normals_split_custom_set_from_vertices(data[:,3:6].tolist())
            mesh.materials.append(material_table[key])
            obj=bpy.data.objects.new(name,mesh)
            if key in ('Fire','WickLight'):obj.visible_shadow=False
            scene.collection.objects.link(obj)
            vi+=n
            fi+=k
    return scene


def test(scene,track,coll):
    err=0.
    for f in track['frames']:
        scene.frame_set(f['frame'])
        colors=lighting(track['settings'],f)
        for k in ('sun','moon'):
            ob=coll.objects[k]
            ref=Vector(f[k]['dir'])
            toward=ob.rotation_quaternion@Vector([0,0,1])
            angle=math.degrees(2*math.asin((toward-ref).length/2))
            err=max(err,angle)
            assert abs(ob.data.energy-math.pi*max(colors[k]))<.0001,(f['frame'],k)
        for i,lamp in enumerate(f['lamps']):
            ob=coll.objects[2+i]
            assert abs(ob.data.energy-4*math.pi**2*max(colors['lamps'][i]))<.0001
        for i,g in enumerate(track['settings'].get('screens',[])):
            ob=coll.objects[2+len(f['lamps'])+i]
            c,n,u,v,d=screen(g,f['shifts'][i])
            x,y,k=[scene[ob['key_prefix']+q] for q in 'xyk']
            p=Vector([(.5-x)/k-.5,(.5-y)/k-.5,0.])
            assert (ob.matrix_world@p-Vector(c)).length<.0002 and abs(ob.scale.x/k-d)<.0002
    print('TRACK',len(track['frames']),err,flush=True)
    assert err<.001
    scene.frame_set(1)
    return err


def render(scene,width,samples,file=None):
    scene.render.resolution_x=width
    scene.render.resolution_y=width*9//16
    scene.cycles.samples=samples
    if file:
        scene.render.filepath=str(file)
        scene.render.image_settings.file_format='JPEG'
        scene.render.image_settings.quality=96
    bpy.ops.render.render(write_still=bool(file))


def main():
    if not bpy.app.background or bpy.data.filepath or '--factory-startup' not in sys.argv:
        raise RuntimeError('Run a new background process with --factory-startup')
    p=argparse.ArgumentParser()
    p.add_argument('names',nargs='+')
    p.add_argument('--save',action='store_true')
    p.add_argument('--render',type=int)
    p.add_argument('--samples',type=int,default=8)
    p.add_argument('--bench',action='store_true')
    p.add_argument('--width',type=int,default=640)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    for name in a.names:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        track=json.loads((ROOT/'work'/(name+'.json')).read_text())
        scene=stage(track['settings'])
        rig=attach(scene,track,world=True,adjust_range=True)
        err=test(scene,track,rig)
        (ROOT/'work'/('keys-'+name+'.txt')).write_text(str(err))
        if a.save:
            scene.cycles.samples=48
            scene.render.resolution_x=1280
            scene.render.resolution_y=720
            bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'work'/(name+'.blend')),compress=True)
        if a.render:
            scene.frame_set(a.render)
            render(scene,a.width,a.samples,ROOT/'work'/('native-'+name+'.jpg'))
        if a.bench:
            # Freeze the same keyed rig on its midpoint for the fixed-light case.
            # Identical objects, camera, bounces, sampling and frame changes.
            datablocks=[scene,*rig.objects,*(ob.data for ob in rig.objects if ob.type=='LIGHT'),scene.world.node_tree]
            datablocks.extend(ob.data.shape_keys for ob in rig.objects if ob.type=='MESH' and ob.data.shape_keys)
            datablocks.extend(ob.data.materials[0].node_tree for ob in rig.objects
                              if ob.type=='MESH' and ob.visible_shadow)
            actions=[(d,d.animation_data.action) for d in datablocks if d.animation_data and d.animation_data.action]
            def settings(dynamic):
                scene.frame_set(96)
                for d,action in actions:d.animation_data.action=action if dynamic else None
                bpy.context.view_layer.update()
            rows=[]
            for group,order in enumerate([(False,True),(True,False),(False,True),(True,False)]):
                for dyn in order:
                    settings(dyn)
                    render(scene,a.width,a.samples)
                    for frame in (22,71,130,172):
                        start=time.perf_counter()
                        scene.frame_set(frame)
                        render(scene,a.width,a.samples)
                        rows.append([group,'move' if dyn else 'held',frame,time.perf_counter()-start])
            with (ROOT/'numeric'/('cycles-'+name+'.csv')).open('w') as out:
                w=csv.writer(out,lineterminator='\n')
                w.writerow(('pair','mode','frame','seconds'))
                w.writerows(rows)
            med=[float(np.median([r[3] for r in rows if r[1]==k])) for k in ('move','held')]
            print('CYCLES',name,med,med[0]/med[1],flush=True)
            assert med[0]<med[1]*1.15


if __name__=='__main__':main()
