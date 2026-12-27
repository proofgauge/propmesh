"""Four procedural Cycles exercises. Run in a clean Blender process."""
import bpy
import math
from math import pi,sin,cos,radians
import random
import sys
from pathlib import Path
from mathutils import Vector

B=bpy
rng=random.Random(172)
S=B.context.scene
mats={}


def reset():
    global S
    B.ops.wm.read_factory_settings(use_empty=True)
    S=B.context.scene
    S.render.engine='CYCLES'
    S.render.resolution_x=1920
    S.render.resolution_y=1080
    S.render.resolution_percentage=100
    S.render.fps=24
    S.frame_start=1
    S.frame_end=96
    S.render.use_motion_blur=False
    S.cycles.max_bounces=2
    S.cycles.diffuse_bounces=2
    S.cycles.use_denoising=False
    S.cycles.sample_clamp_indirect=4.
    S.view_settings.view_transform='Standard'
    S.world=B.data.worlds.new('Ambient')
    S.world.color=(.018,.021,.033)
    mats.clear()
    rng.seed(172)


def surface(name,c,grain=None,power=0):
    if name in mats:
        return mats[name]
    m=B.data.materials.new(name)
    mats[name]=m
    m.diffuse_color=(*c,1)
    m.use_nodes=True
    tree=m.node_tree
    tree.nodes.clear()
    node=tree.nodes.new
    link=tree.links.new
    out=node('ShaderNodeOutputMaterial')
    shader=node('ShaderNodeEmission' if power else 'ShaderNodeBsdfDiffuse')
    shader.inputs[0].default_value=(*c,1)
    if power:
        shader.inputs[1].default_value=power
    link(shader.outputs[0],out.inputs['Surface'])
    if grain:
        stretch,amount=grain
        loc=node('ShaderNodeTexCoord')
        field=node('ShaderNodeVectorMath')
        field.operation='MULTIPLY'
        field.inputs[1].default_value=stretch
        link(loc.outputs['Object'],field.inputs[0])
        n=node('ShaderNodeTexNoise')
        n.inputs['Scale'].default_value=1
        n.inputs['Detail'].default_value=4
        n.inputs['Roughness'].default_value=.68
        link(field.outputs[0],n.inputs['Vector'])
        band=node('ShaderNodeValToRGB')
        for i,el in enumerate(band.color_ramp.elements):
            el.position=.23+.54*i
            el.color=(*(v*(1+amount*(2*i-1)) for v in c),1)
        link(n.outputs['Fac'],band.inputs[0])
        link(band.outputs[0],shader.inputs[0])
    return m


def obj(name,mesh,point=(0,0,0),material=None,parent=None):
    o=B.data.objects.new(name,mesh)
    S.collection.objects.link(o)
    o.parent=parent
    o.location=point
    if material:
        mesh.materials.append(material)
    return o


def geometry(name,verts,faces,material=None,p=(0,0,0),parent=None):
    m=B.data.meshes.new(name)
    m.from_pydata(verts,[],faces)
    m.update()
    return obj(name,m,p,material,parent)


def box(p,size,mat,edge=0,parent=None):
    x,y,z=(v*.5 for v in size)
    v=[(a*x,b*y,c*z) for c in (-1,1) for a,b in [(-1,-1),(1,-1),(1,1),(-1,1)]]
    f=[(3,2,1,0),(4,5,6,7)]+[(i,(i+1)%4,4+(i+1)%4,4+i) for i in range(4)]
    o=geometry(mat.name,v,f,mat,p,parent)
    if edge:
        b=o.modifiers.new('Worn edge','BEVEL')
        b.width=edge
        b.segments=2
        b.harden_normals=True
    return o


def turn(p,profile,m,parent=None,sides=24,ripple=0):
    v=[]
    f=[]
    for j,(z,rad) in enumerate(profile):
        for i in range(sides):
            a=2*pi*i/sides
            radius=rad*(1+ripple*(.7*sin(a*11+z*2)+.3*cos(a*19-z)))
            v.append((radius*cos(a),radius*sin(a),z))
            if j:
                k=j*sides+i
                l=j*sides+(i+1)%sides
                f.append((k-sides,l-sides,l,k))
    f.extend([tuple(reversed(range(sides))),tuple(range(len(v)-sides,len(v)))])
    o=geometry(m.name,v,f,m,p,parent)
    for face in o.data.polygons:
        face.use_smooth=True
    return o


def oval(p,size,m,parent=None):
    prof=[(size[2]*sin(a),max(.00005,size[0]*cos(a))) for a in
          (pi*(i/12-.5) for i in range(13))]
    o=turn(p,prof,m,parent)
    o.scale.y=size[1]/size[0]
    return o


def pole(a,b,r,m,parent=None):
    d=Vector(b)-Vector(a)
    o=turn(a,[(0,r),(d.length,r*.80)],m,parent,12)
    o.rotation_euler=d.to_track_quat('Z','Y').to_euler()
    return o


def look(o,p):
    o.rotation_euler=(Vector(p)-o.location).to_track_quat('-Z','Y').to_euler()
    return o


def camera(eye,focus,lens):
    cam=B.data.cameras.new('Lens')
    cam.lens=lens
    S.camera=look(obj('Camera',cam,eye),focus)
    return S.camera


def light(p,target,power,tint,size,kind='AREA'):
    l=B.data.lights.new('Key',kind)
    l.energy=power
    l.color=tint
    if kind=='AREA':
        l.shape='DISK'
        l.size=size
    elif kind=='POINT':
        l.shadow_soft_size=size
    else:
        l.angle=size
    return look(obj('Key',l,p),target)


def walk():
    skin=surface('clay',(.32,.132,.069))
    hair=surface('umber',(.058,.023,.013))
    cloth=surface('russet',(.237,.075,.034),((260,260,164),.27))
    mantle=surface('slate',(.114,.152,.174),((180,180,214),.35))
    boots=surface('leather',(.068,.03,.013))
    rig=obj('Walker',None)
    turn((0,0,0),[(.26,.321),(.32,.312),(.71,.231),(.96,.174),(1.13,.21),
        (1.36,.231),(1.48,.131)],cloth,rig,60,.095)
    turn((0,0,0),[(.96,.195),(.995,.197)],boots,rig)
    turn((0,0,0),[(1.18,.275),(1.36,.266),(1.435,.231),(1.53,.114)],mantle,rig,60,.07).scale.y=1.21
    oval((.046,0,1.627),(.119,.115,.151),skin,rig)
    oval((.014,.003,1.699),(.128,.114,.107),hair,rig)
    oval((.086,-.01,1.543),(.084,.10,.111),hair,rig)
    oval((.162,-.004,1.623),(.030,.025,.042),skin,rig)
    oval((.021,-.108,1.611),(.023,.019,.037),skin,rig)
    oval((.133,-.061,1.65),(.014,.009,.006),hair,rig)
    arms=[]
    feet=[]
    for sig in (-1,1):
        arm=obj('Sleeve',None,(0,.217*sig,1.358),None,rig)
        oval((0,0,-.161),(.093,.085,.214),cloth,arm)
        oval((.059,0,-.419),(.072,.068,.178),cloth,arm).rotation_euler.y=-.46
        oval((.139,0,-.593),(.05,.05,.081),skin,arm)
        arms.append((arm,sig))
        foot=obj('Ankle',None,(0,.083*sig,.0),None,rig)
        oval((.04,0,.058),(.145,.062,.06),boots,foot)
        pole((-.015,0,.073),(-.018,0,.38),.062,boots,foot)
        feet.append((foot,sig))
    for i in range(-1,100):
        t=(i-1)/95
        phase=2*pi*t*3
        height=.013*(1-cos(2*phase))
        rig.location=(-1.51+3.02*t,-.39+.14*t,height)
        rig.keyframe_insert('location',frame=i)
        for o,sgn in arms:
            o.rotation_euler.y=sgn*.39*cos(phase)
            o.keyframe_insert('rotation_euler',frame=i)
        for o,sgn in feet:
            cyc=(t*3+(.5 if sgn<0 else 0))%1
            u=max(0,cyc*2-1)
            o.location.x=3.02/3*(.25-cyc+u*u*(3-2*u))
            o.location.z=.014-height+.116*sin(pi*u)
            o.keyframe_insert('location',frame=i)


def chamber():
    reset()
    S.world.color=(.026,.036,.063)
    camera((2.65,-6.4,1.55),(.0,-.22,1.06),55)
    stone=[surface(f'Lime{i}',(.4*k,.317*k,.246*k),((14,14,14),.445)) for i,k in enumerate([.76,.91,1,1.07])]
    joint=surface('Mortar',(.231,.18,.152))
    box((0,1.11,1.8),(7,.2,4),joint)
    box((0,.0,-.11),(8,9,.18),joint)
    for j in range(11):
        x=-3.7+.37*(j%2)
        while x<3.2:
            w=rng.uniform(.46,.94)
            box((x+w/2,.974+rng.uniform(-.012,.012),.152+j*.307),
                (w-.007,.16,.301),rng.choice(stone),.011)
            x+=w
    for j in range(10):
        for i in range(-6,6):
            box(((i+(j%2)*.43)*.72,.81-j*.57,-.053),(.711,.562,.105),rng.choice(stone),.006)
    for side in [-1,1]:
        box((3.*side,-1,1.7),(.4,5,3.5),rng.choice(stone))
        turn((side*2.22,.69,0),[(0,.231),(.09,.23),(.13,.203),(.15,.185),(.19,.18),(.22,.143),
             (2.30,.131),(2.35,.144),(2.37,.18),(2.41,.18),(2.43,.211),(3.2,.211)],stone[1],sides=32)
    box((0,.84,2.62),(5,.4,.112),stone[1],.013)
    metal=surface('Bronze',(.127,.066,.029))
    terra=surface('Terracotta',(.353,.125,.043),((34,34,88),.267))
    for p,k in [((1.59,.55,0),1.),((1.314,.335,0),.63),((-2.18,-1.12,0),1.22)]:
        o=turn(p,[(0,.105),(.024,.109),(.106,.159),(.229,.196),(.32,.195),(.391,.153),
             (.432,.073),(.515,.068),(.533,.095),(.558,.089),(.562,.074),(.449,.055)],terra)
        o.scale=(k,k,k)
    x=-1.61
    pole((x,.93,1.33),(x,.398,1.58),.031,metal)
    turn((x,.398,1.56),[(0,.08),(.04,.101),(.071,.127),(.102,.141),(.11,.123)],metal)
    flame=surface('Glow',(1.,.449,.09),power=12.)
    o=turn((x,.398,1.66),[(0,.024),(.05,.044),(.078,.029),(.201,.001)],flame)
    o.visible_shadow=False
    o.visible_diffuse=False
    light((x,.305,1.78),(0,0,0),87,(1.,.542,.269),.109,'POINT')
    walk()


def writing(text,point,size,m,parent=None,align='LEFT'):
    curve=B.data.curves.new('Type','FONT')
    curve.body=text
    curve.size=size
    curve.align_x=align
    curve.resolution_u=3
    obj('Type',curve,point,m,parent)


def planks():
    for i in range(-5,6):
        n=1+rng.uniform(-.15,.13)
        m=surface('Wood'+str(i),(.226*n,.106*n,.048*n),((2.6,87,33),.68))
        box((0,i*.315,-.027),(4,.312,.051),m,.004)


def pen(point,rotation):
    body=surface('reeds',(.327,.126,.041),((42,42,3),.39))
    dark=surface('Black ink',(.017,.013,.012))
    bone=surface('Bone',(.655,.463,.192))
    g=obj('Nib',None,point)
    g.rotation_euler.z=rotation
    pole((0,0,0),(.419,0,0),.009,body,g)
    pole((.018,0,0),(.04,0,0),.0095,bone,g)
    pole((-.014,0,0),(.01,0,0),.006,dark,g)


def leaves(parent,locations,sz,palette,seed=247):
    r=random.Random(seed)
    v=[]
    faces=[]
    idx=[]
    for x,y,z in locations:
        length=sz*r.uniform(.65,1.37)
        width=length*r.uniform(.32,.6)
        a=r.uniform(-pi,pi)
        d=Vector((cos(a),sin(a),r.uniform(-.75,.69)))*length
        u=Vector((-sin(a),cos(a),r.uniform(-.93,.8)))*width
        base=Vector((x,y,z))
        mid=base+d*.52
        k=len(v)
        v.extend([base,mid-u*.5,base+d,mid+u*.5,mid+Vector((0,0,.13*length))])
        ii=r.randrange(len(palette))
        for j in range(4):
            faces.append((k+j,k+(j+1)%4,k+4))
            idx.append(ii)
    o=geometry('Foliage',v,faces,parent=parent)
    for m in palette:
        o.data.materials.append(m)
    for f,i in zip(o.data.polygons,idx):
        f.material_index=i
    return o


def folio():
    reset()
    camera((.195,-1.005,1.732),(.028,.02,.063),46)
    S.world.color=(.167,.194,.226)
    planks()
    leather=surface('Hide',(.129,.038,.014),((142,142,9),.42))
    pages=surface('Edges',(.431,.279,.158),((5,7,820),.54))
    vellum=surface('Vellum',(.829,.687,.465),((119,119,9),.19))
    ochre=surface('Rubric',(.362,.049,.026))
    ink=surface('Carbon',(.041,.021,.013))
    shape=obj('Open book',None,(-.028,.041,0))
    shape.rotation_euler.z=.158
    box((0,0,.016),(.962,.637,.029),leather,.012,shape)
    box((0,0,.052),(.931,.606,.043),pages,.01,shape)
    for side in [-1,1]:
        g=obj('Page',None,(side*.232,0,.088),None,shape)
        g.rotation_euler.y=-side*.034
        box((0,0,-.006),(.461,.597,.012),vellum,.003,g)
        for j in (0,1):
            box((0,.244-j*.479,.0008),(.373,.001,.00031),ochre,parent=g)
        writing('L  V  X' if side==-1 else 'V  M  B  R  A',(-.179,.195,.0013),.042,ochre,g)
        body=['Lumen per frondes cadit','et super limen manet.',
              'Orta luce, silva silet.','Folia lenta moventur.',
              'Aureus inter ramos','radius terram tangit.',
              'Mane serenum adest.','Ventus surgit in horto.',
              'Arbor longa sub sole','opacat viam quietam.',
              'Clara dies iam venit.']
        for i in range(11):
            line=body[(i+(5 if side==1 else 0))%len(body)]
            writing(line,(-.178,.14-i*.034,.0011),.0285,ink,g)
        writing('VII' if side==-1 else 'VIII',(.171,-.263,.001),.018,ink,g,'RIGHT')
    box((.007,-.234,.094),(.012,.22,.002),ochre,parent=shape)
    pen((.568,-.207,.012),1.68)
    turn((-.61,.206,0),[(0,.064),(.019,.068),(.06,.055),(.077,.04),(.084,.048),
        (.099,.048),(.102,.04),(.086,.033)],ink)
    light((-1.74,-.5,2.35),(0,0,0),153,(1,.842,.573),.169)
    leaf=surface('Olive',(.089,.164,.056))
    for j in range(3):
        rig=obj('Branch',None,(-.7+j*.365,.452,.628+.024*j))
        for k in range(3):
            loc=[]
            for i in range(11):
                x=-i*.027+.093*k
                y=-i*.054+.026*k
                loc.extend([(x+rng.uniform(-.042,.042),y,0),(x+.051,y-.023,.018)])
            o=leaves(rig,loc,.117,[leaf],j*99+k)
            o.visible_camera=False
        for frame in range(-1,100,3):
            a=frame*pi/48
            rig.rotation_euler.y=.21*sin(a*1.1+j)
            rig.rotation_euler.z=.29*cos(a+j*1.68)+.085*sin(a*2.5+.78*j)
            rig.keyframe_insert('rotation_euler',frame=frame)


def letter():
    reset()
    S.world.color=(.052,.062,.103)
    planks()
    light((-1.2,.44,1.8),(0,0,0),75,(1.,.866,.65),.91)
    black=surface('Ink',(.027,.015,.011))
    red=surface('Red earth',(.378,.06,.021))
    paper=surface('Page',(.785,.678,.484),((184,184,1),.243))
    note=obj('Note',None)
    note.rotation_euler.z=.061
    box((0,.042,.004),(1.134,.802,.007),paper,.002,note)
    for sig in (-1,1):
        box((.514*sig,.043,.0086),(.0018,.70,.0003),red,parent=note)
        for j in range(2):
            box((0,.043+sig*(.348+j*.005),.0086),(1.03,.0015,.0003),red,parent=note)
    writing('TABVLA    /    XII',(-.445,.26,.009),.026,black,note)
    writing('LIGHT & SHADOW',(-.449,.127,.009),.093,red,note)
    writing('The branches bend in a quiet wind.',(-.441,.019,.009),.047,black,note)
    writing('Small leaves cast a moving shade.',(-.441,-.055,.009),.047,black,note)
    writing('A thin line remains on the page.',(-.441,-.129,.009),.047,black,note)
    writing('A B C D E F G   /   1 2 3 4 5 6 7 8 9',(-.44,-.219,.009),.028,red,note)
    pen((.377,-.243,.021),.982)
    ochre=surface('Seal',(.292,.027,.011))
    turn((.383,.257,.008),[(0,.057),(.004,.057),(.007,.051),(.009,.045),(.006,.042)],ochre,sides=56,ripple=.07)
    for step in range(8):
        o=oval((.383+.021*cos(step*pi/4),.257+.021*sin(step*pi/4),.014),(.014,.005,.002),ochre)
        o.rotation_euler.z=step*pi/4
    eye=Vector((.109,-.776,2.025))
    c=camera(eye,(0,.017,.01),54)
    for i in range(-2,100):
        t=(i-1)/95
        c.location=eye.lerp(Vector((0,.017,.01)),.269*t)
        c.keyframe_insert('location',frame=i)


def grove():
    reset()
    S.world.use_nodes=True
    world=S.world.node_tree
    node=world.nodes.new
    n=node('ShaderNodeTexCoord')
    sep=node('ShaderNodeSeparateXYZ')
    ramp=node('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position=.01
    ramp.color_ramp.elements[0].color=(.58,.71,.88,1)
    ramp.color_ramp.elements[1].position=.48
    ramp.color_ramp.elements[1].color=(.089,.25,.547,1)
    world.links.new(n.outputs['Normal'],sep.inputs[0])
    world.links.new(sep.outputs['Z'],ramp.inputs[0])
    world.links.new(ramp.outputs[0],world.nodes.get('Background').inputs[0])
    world.nodes.get('Background').inputs[1].default_value=.66
    camera((.4,-7.34,1.55),(-.35,5.4,2.22),39)
    light((-6,1.5,9),(1,2,.0),3.47,(1.,.828,.579),.075,'SUN')
    ground=surface('Sward',(.18,.17,.061),((1.2,1.2,2),.64))
    terra=surface('Path',(.337,.221,.099),((8,9,2),.53))
    box((0,8,-.103),(140,140,.2),ground)
    v=[]
    f=[]
    for i in range(72):
        y=-6+i*.42
        for sign in (-1,1):
            v.append((.58*sin(y*.48)+(1.1+rng.uniform(-.18,.18))*sign,y,.0001))
        if i:
            f.append((2*i-2,2*i-1,2*i+1,2*i))
    geometry('Track',v,f,terra)
    for k in range(11):
        distance=31+k%3*5
        p=(-28+k*5,distance,-.56)
        oval(p,(9,7,rng.uniform(2,6)),surface(f'Haze{k}',(.215+.03*(k%3),.314,.316)))
    greens=[surface(f'Green{i}',color) for i,color in enumerate([
        (.117,.215,.043),(.248,.312,.065),(.059,.147,.035),
        (.299,.342,.099),(.105,.179,.036),(.208,.266,.08)])]
    bark=surface('Bark',(.139,.072,.036),((12,12,1.5),.58))
    for i in range(30):
        side=1 if i%2 else -1
        row=(i//2)%8
        x=side*(2.62 if i<16 else 6.84)+rng.uniform(-.48,.48)
        y=row*3.44+rng.uniform(-1.5,1.5)
        base=obj('Tree',None,(x,y,-.09))
        k=rng.uniform(.8,1.21)
        base.scale=(k,k,k)
        base.rotation_euler.z=rng.uniform(0,2*pi)
        trunk=turn((0,0,0),[(0,.265),(.26,.162),(.66,.13),(1.42,.109),(1.96,.096),
                          (2.69,.045),(3.1,.03)],bark,base,12,.12)
        trunk.rotation_euler.y=.062
        for group in range(2):
            parent=obj('Bough',None,(.06,0,1.42),None,base)
            pos=[]
            for j in range(7):
                a=group*pi+j*pi/6+rng.uniform(-.31,.31)
                length=rng.uniform(.84,1.49)
                anchor=Vector((length*cos(a),length*sin(a),rng.uniform(.87,1.89)))
                pole((0,0,.15),anchor*.88,.049,bark,parent)
                for branch in range(3):
                    center=anchor+Vector((rng.uniform(-.44,.44),rng.uniform(-.44,.44),rng.uniform(0,.6)))
                    pole(anchor*.875,center,.016,bark,parent)
                    for k in range(66 if i<8 else 38):
                        v=Vector((rng.gauss(0,.215),rng.gauss(0,.215),rng.gauss(0,.149)))
                        pos.append(tuple(center+v))
            leaves(parent,pos,.187 if i<8 else .239,greens,12*i+group)
            for frame in range(-1,100,3):
                u=frame*pi/48-.52*y-.81*x+group*.671
                parent.rotation_euler.y=.057*sin(u)+.021*sin(u*3.4)
                parent.rotation_euler.x=.026*cos(u*.81)
                parent.keyframe_insert('rotation_euler',frame=frame)
    straw=greens+[surface('Straw',(.515,.373,.112))]
    for i in range(16):
        places=[]
        for j in range(58):
            x,y=rng.uniform(-7,7),rng.uniform(-3.,10)
            if abs(x-.58*sin(y*.48))<1.19:continue
            for n in range(7):
                places.append((x+rng.uniform(-.09,.09),y+rng.uniform(-.09,.09),.024))
        leaves(None,places,.14,straw,i*312)
