"""Attach precomputed keys to an existing scene. Only new lighting is added."""
import json,math
from pathlib import Path
import bpy
from mathutils import Vector,Matrix
from common import lighting,screen,dust,drift

ROOT=Path(__file__).resolve().parent
Z=Vector((0,0,1))


def mesh(name,points,faces):
    data=bpy.data.meshes.new(name)
    data.from_pydata(points,[],faces)
    data.update()
    return data


def shadow_card(name,mask,prop):
    plane=mesh(name,[(-.5,-.5,0),(.5,-.5,0),(.5,.5,0),(-.5,.5,0)],[(0,1,2,3)])
    uv=plane.uv_layers.new(name='UV')
    for i,q in enumerate([(0,0),(1,0),(1,1),(0,1)]):uv.data[i].uv=q
    mat=bpy.data.materials.new(name)
    mat.use_nodes=True
    nt=mat.node_tree
    n=nt.nodes
    n.clear()
    image=n.new('ShaderNodeTexImage')
    image.image=bpy.data.images.load(str(ROOT/'maps'/(mask+'.png')),check_existing=False)
    image.image.colorspace_settings.name='Non-Color'
    image.image.pack()
    image.extension='EXTEND' if mask in ('band','gap') else 'CLIP'
    coords=n.new('ShaderNodeTexCoord')
    mapping=n.new('ShaderNodeMapping')
    mapping.name='Wind'
    nt.links.new(coords.outputs['UV'],mapping.inputs['Vector'])
    nt.links.new(mapping.outputs[0],image.inputs['Vector'])
    shift=n.new('ShaderNodeCombineXYZ')
    nt.links.new(shift.outputs[0],mapping.inputs['Location'])
    for i,key in enumerate(('x','y','k')):
        attr=n.new('ShaderNodeAttribute')
        attr.attribute_type='VIEW_LAYER'
        attr.attribute_name='["'+prop+key+'"]'
        nt.links.new(attr.outputs['Fac'],shift.inputs[i] if i<2 else mapping.inputs['Scale'])
    reverse=n.new('ShaderNodeInvert')
    tr=n.new('ShaderNodeBsdfTransparent')
    out=n.new('ShaderNodeOutputMaterial')
    nt.links.new(image.outputs[0],reverse.inputs[1])
    nt.links.new(reverse.outputs[0],tr.inputs[0])
    nt.links.new(tr.outputs[0],out.inputs['Surface'])
    plane.materials.append(mat)
    return plane


def attach(scene,track,start=1,world=False,adjust_range=False,stationary=False):
    """Add lights to any metre-scale Cycles scene. Input is a dictionary or file."""
    if isinstance(track,(str,Path)):track=json.loads(Path(track).read_text())
    s,frames=track['settings'],track['frames']
    coll=bpy.data.collections.new('Moving light')
    scene.collection.children.link(coll)
    def add(name,data):
        ob=bpy.data.objects.new(name,data)
        coll.objects.link(ob)
        return ob
    if adjust_range:
        scene.frame_start=start
        scene.frame_end=start+len(frames)-1
        scene.render.fps=s.get('fps',24)
        scene.render.fps_base=1.
    keys={}
    for body in ('sun','moon'):
        light=bpy.data.lights.new(body,'SUN')
        ob=add(body,light)
        ob.rotation_mode='QUATERNION'
        ob.location=(0,0,4 if body=='sun' else 5)
        keys[body]=ob
    lamps=[]
    for i,entry in enumerate(frames[0]['lamps']):
        ob=add(entry['kind'],bpy.data.lights.new(entry['kind'],'POINT'))
        ob.location=entry['xyz']
        ob.data.shadow_soft_size=entry['radius']
        lamps.append(ob)
    panes=[]
    for g in s.get('screens',[]):
        tag=g['kind']+str(g.get('variant',''))
        prop='wind_'+coll.name+'_'+str(len(panes))+'_'
        card=add(tag,shadow_card(tag,tag,prop))
        card['key_prefix']=prop
        card.visible_camera=False
        card.visible_diffuse=False
        card.visible_glossy=False
        card.visible_transmission=False
        card.visible_volume_scatter=False
        card.visible_shadow=True
        card.display_type='WIRE'
        panes.append(card)
    if world:
        sky=bpy.data.worlds.new('Ambient sky')
        scene.world=sky
        sky.use_nodes=True
        bg=sky.node_tree.nodes.get('Background')
        sky.node_tree.nodes.get('Background').inputs['Strength'].default_value=1.
    def key(id,attr,frame):
        if not stationary:id.keyframe_insert(data_path=attr,frame=frame)
    def chroma(ob,v,scale,frame):
        a=max(max(v),1e-10)
        ob.data.energy=scale*a if max(v)>1e-9 else 0.
        ob.data.color=[q/a for q in v]
        key(ob.data,'color',frame)
        key(ob.data,'energy',frame)
    for i,f in enumerate(frames[:1] if stationary else frames):
        at=start+i
        l=lighting(s,f)
        for body,ob in keys.items():
            vector=Vector(f[body]['dir'])
            q=(-vector).to_track_quat('-Z','Y')
            if i and ob.rotation_quaternion.dot(q)<0:q.negate()
            ob.rotation_quaternion=q
            key(ob,'rotation_quaternion',at)
            ob.data.angle=math.radians(f[body]['diameter'])
            key(ob.data,'angle',at)
            chroma(ob,l[body],math.pi,at)
        if world:
            bg.inputs[0].default_value=(*l['ambient'],1.)
            key(bg.inputs[0],'default_value',at)
        for ob,rgb in zip(lamps,l['lamps']):
            chroma(ob,rgb,4*math.pi**2,at)
        for ob,g,shift in zip(panes,s.get('screens',[]),f['shifts']):
            center,n,u,v,d=screen(g,shift)
            if i==0:ob.rotation_euler=Matrix([u,v,n]).transposed().to_euler()
            if i==0:
                ob.location=g['xyz']
                ob.scale=(g['size']*2.6,g['size']*2.6,1.)
            # Advect texture coordinates, so Cycles can reuse the whole scene BVH.
            for label,z in zip('xyk',(.5-(1.3+shift[0])/shift[2],
                                     .5-(1.3+shift[1])/shift[2],2.6/shift[2])):
                prop=ob['key_prefix']+label
                scene[prop]=float(z)
                key(scene,'["'+prop+'"]',at)
    if s.get('dust_count'):
        motes=list(dust(s))
        def points(t):
            for p,r,phase in motes:
                q=Vector(drift(p,phase,t))
                for a in [(1.,0,-.5),(-.5,.866,-.5),(-.5,-.866,-.5),(0,0,1)]:
                    yield q+r*Vector(a)
        faces=[tuple(j*4+i for i in face) for j in range(len(motes))
               for face in [(0,2,1),(0,1,3),(1,2,3),(2,0,3)]]
        motes_ob=add('Suspended dust',mesh('Motes',list(points(0)),faces))
        # Single scattering only. Dust never occludes other sources or sends
        # secondary rays back to the room.
        motes_ob.visible_shadow=False
        motes_ob.visible_diffuse=False
        motes_ob.visible_glossy=False
        motes_ob.visible_transmission=False
        motes_ob.visible_volume_scatter=False
        mat=bpy.data.materials.new('Scattering specks')
        mat.use_nodes=True
        tree=mat.node_tree
        response=tree.nodes.new('ShaderNodeBsdfDiffuse')
        response.inputs[0].default_value=(2.8,2.03,1.1,1.)
        tree.links.new(response.outputs[0],tree.nodes.get('Material Output').inputs['Surface'])
        mat.cycles.emission_sampling='NONE'
        motes_ob.data.materials.append(mat)
        if not stationary:
            motes_ob.shape_key_add(name='Start')
            stops=sorted(set(range(0,len(frames),12))|{len(frames)-1})
            for i in range(1,len(stops)):
                k=stops[i]
                item=motes_ob.shape_key_add(name='Drift %d'%k,from_mix=False)
                for a,q in zip(item.data,points(frames[k]['time'])):a.co=q
                for j in stops[i-1:i+2]:
                    item.value=float(j==k)
                    key(item,'value',start+j)
    scene.frame_set(scene.frame_current)
    return coll
