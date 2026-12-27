"""Cycles 4/5 shader assembly and signed, mesh-local wear masks."""
import math
import bpy
import numpy as np
from .maps import cache, levels


def wear_masks(obj):
    """Interpolate distances to each sharp edge independently across a face.

    Taking the maximum of the four interpolants in the shader avoids filling
    the entire face of a six-quad box with worn material.
    """
    import bmesh
    if obj.type!='MESH' or obj.mode!='OBJECT':
        raise ValueError('A mesh in Object mode is required')
    mesh=obj.data
    bm=bmesh.new()
    bm.from_mesh(mesh)
    bm.normal_update()
    sharp={}
    for e in bm.edges:
        if e.is_manifold:
            angle=e.calc_face_angle_signed(0.)
            if abs(angle)>.21:
                sharp[e.index]=int(angle<0)
        elif e.is_boundary:
            sharp[e.index]=0
    bm.free()
    scores=np.zeros((2,len(mesh.loops),4),dtype='f')
    for f in mesh.polygons:
        slots=[0,0]
        for j in f.loop_indices:
            k=mesh.loops[j].edge_index
            if k not in sharp:
                continue
            side=sharp[k]
            if slots[side]>=4:
                continue
            a,b=(mesh.vertices[i].co for i in mesh.edges[k].vertices)
            unit=(b-a).normalized()
            for i in f.loop_indices:
                q=mesh.vertices[mesh.loops[i].vertex_index].co
                distance=(q-a).cross(unit).length
                scores[side,i,slots[side]]=1.-.01*distance
            slots[side]+=1
    for name,values in zip(('pm_convex','pm_cavity'),scores):
        attr=mesh.color_attributes.get(name)
        if attr is None:
            attr=mesh.color_attributes.new(name=name,type='FLOAT_COLOR',domain='CORNER')
        if attr.data_type!='FLOAT_COLOR' or attr.domain!='CORNER':
            raise ValueError('Existing attribute has incorrect type: '+name)
        attr.data.foreach_set('color',values.ravel())
    mesh.update()


def build(s,projection,distance,pack,directory):
    if projection not in ('BOX','UV'):
        raise ValueError('projection must be BOX or UV')
    if distance is not None and (not math.isfinite(distance) or distance<0):
        raise ValueError('distance must be non-negative metres')
    path=cache(s,directory)
    spec=s.spec
    period=spec.period*s.scale
    mat=bpy.data.materials.new(s.name)
    if bpy.app.version[0]<5:
        mat.use_nodes=True
    tree=mat.node_tree
    tree.nodes.clear()
    def node(kind,x,y,label=''):
        n=tree.nodes.new('ShaderNode'+kind)
        n.location=(x,y)
        n.label=label
        return n
    def feed(socket,value):
        if isinstance(value,bpy.types.NodeSocket):
            tree.links.new(value,socket)
        else:
            socket.default_value=value
    def op(kind,u,v,x,y,clamp=False):
        n=node('Math',x,y)
        n.operation=kind
        n.use_clamp=clamp
        feed(n.inputs[0],u)
        feed(n.inputs[1],v)
        return n.outputs[0]
    def mix(f,a,b,x,y,mode='MIX'):
        n=node('MixRGB',x,y)
        n.blend_type=mode
        for i,arg in enumerate((f,a,b)):
            feed(n.inputs[i],arg)
        return n.outputs[0]
    def separate(v,x,y):
        n=node('SeparateXYZ',x,y)
        feed(n.inputs[0],v)
        return n.outputs
    def ramp(v,lo,hi,x,y):
        n=node('MapRange',x,y)
        n.clamp=True
        n.interpolation_type='SMOOTHSTEP'
        feed(n.inputs[0],v)
        n.inputs[1].default_value=lo
        n.inputs[2].default_value=hi
        return n.outputs[0]
    coords=node('TexCoord',-2100,280)
    scale=node('VectorMath',-1870,280,'Metres per tile')
    scale.operation='SCALE'
    feed(scale.inputs[0],coords.outputs['Object' if projection=='BOX' else 'UV'])
    scale.inputs['Scale'].default_value=1/(period if projection=='BOX' else s.scale)
    vector=scale.outputs[0]
    woodcut=projection=='BOX' and spec.family=='wood'
    if woodcut:
        # A single cut through a virtual log. Annual rings stay continuous
        # on the pole and on the sawn edge instead of turning 90 degrees.
        u,v,w=separate(vector,-1830,-300)
        curl=op('MULTIPLY',v,v,-1830,-556)
        t=op('ADD',w,op('MULTIPLY',curl,.84,-1660,-581),-1437,-463)
        uv=node('CombineXYZ',-1580,53)
        feed(uv.inputs[0],op('ADD',u,op('MULTIPLY',v,.18,-1830,-779),-1600,-750))
        feed(uv.inputs[1],t)
        vector=uv.outputs[0]
    view=node('CameraData' ,-2040,760)
    # One reference pixel subtends roughly 1/2000 radian at a normal lens.
    a,b,_=levels(s)
    near,mid=2000*period/a,2000*period/b
    if distance is None:
        weights=[ramp(view.outputs['View Distance'],d*.78,d*2.1,-1750+i*230,800)
                 for i,d in enumerate((near,mid))]
        selected=range(3)
    else:
        selected=[int(distance>near*1.35)+int(distance>mid*1.35)]
    def sample(role,x,y):
        result=None
        for i in selected:
            f=path/(role+('_'+str(i) if i else '')+'.png')
            im=bpy.data.images.load(str(f),check_existing=True)
            im.colorspace_settings.name='sRGB' if role=='color' else 'Non-Color'
            if pack and not im.packed_file:
                im.pack()
            tex=node('TexImage',x,y-323*i,role+' L'+str(i))
            tex.image=im
            tex.extension='REPEAT'
            tex.interpolation='Linear'
            if projection=='BOX' and not woodcut:
                tex.projection='BOX'
                tex.projection_blend=.51
            feed(tex.inputs[0],vector)
            result=tex.outputs[0] if result is None else mix(weights[i-1],result,tex.outputs[0],x+222*i+142,y-188*i)
        return result
    rgb=sample('color',-1440,390)
    data=sample('surface',-1440,-675)
    rough,metal,height=separate(data,-633,-884)
    geo=node('NewGeometry',-1340,1380)
    # Cycles supplies approximate curvature on unprepared meshes. For flat
    # polygons, prefer the optional face-corner distances made by apply().
    def wear(name,side,base):
        if side:
            curv=ramp(geo.outputs['Pointiness'],.481,.295,-1050,base)
        else:
            curv=ramp(geo.outputs['Pointiness'],.519,.705,-1050,base)
        attr=node('Attribute',-2060,base+100)
        attr.attribute_name=name
        x,y,z=separate(attr.outputs['Color'],-1820,base+90)
        xy=op('MAXIMUM',x,y,-1610,base+136)
        za=op('MAXIMUM',z,attr.outputs['Alpha'],-1610,base-52)
        closest=op('MAXIMUM',xy,za,-1420,base+129)
        falloff=(.008+.014*s.age)*s.scale
        mask=ramp(closest,1.-.01*falloff,1.,-1230,base+155)
        return op('MAXIMUM',mask,curv,-840,base+125)
    if s.edge_wear>0 or s.dust>0:
        edge=wear('pm_convex',False,1660)
        cavity=wear('pm_cavity',True,2200)
        factor=op('MULTIPLY',height,s.edge_wear*(.17+s.age*.83),-314,1152)
        factor=op('MULTIPLY',edge,factor,-80,1142,True)
        rub=(.64,.44,.24,1) if s.spec.metal else (.67,.58,.44,1)
        rgb=mix(factor,rgb,rub,109,1088)
        rough=op('SUBTRACT',rough,op('MULTIPLY',factor,.29,96,-842),292,-820,True)
        dirt=op('MULTIPLY',cavity,min(.96,s.dust*.83+.21*s.age),-266,1520,True)
        rgb=mix(dirt,rgb,(.194,.128,.069,1),398,1002)
        metal=op('MULTIPLY',metal,op('SUBTRACT',1.,dirt,70,-1083),358,-1053)
    # Break regular repetitions in space, independently of the tile UV.
    stain=node('TexNoise',-699,460,'Object-space weathering')
    stain.inputs['Scale'].default_value=1.64/s.scale
    stain.inputs['Detail'].default_value=2.
    feed(stain.inputs['Vector'],coords.outputs['Object'])
    factor=ramp(stain.outputs['Fac'],.19,.82,-428,566)
    modulation=op('MULTIPLY',factor,.094+.34*s.age,-82,547)
    rgb=mix(modulation,rgb,(.48,.421,.367,1),647,843,'MULTIPLY')
    bump=node('Bump',677,-451,'Relief in metres')
    feed(bump.inputs['Height'],height)
    bump.inputs['Strength'].default_value=.72
    bump.inputs['Distance'].default_value=spec.depth*s.scale*.001
    bs=node('BsdfPrincipled',994,753,s.name)
    for key,val in [('Base Color',rgb),('Roughness',rough),('Metallic',metal),
                    ('IOR',spec.ior),('Normal',bump.outputs[0]),
                    ('Subsurface Weight',spec.scatter),('Coat Weight',spec.coat),
                    ('Transmission Weight',spec.transmit),('Sheen Weight',spec.sheen)]:
        feed(bs.inputs[key],val)
    if spec.scatter:
        bs.inputs['Subsurface Scale'].default_value=.006*s.scale
    if spec.coat:
        bs.inputs['Coat Roughness'].default_value=.103
    out=node('OutputMaterial',1360,725)
    feed(out.inputs[0],bs.outputs[0])
    mat['recipe']=s.key
    mat['tile_metres']=period
    mat['lod']='camera' if distance is None else str(distance)
    return mat
