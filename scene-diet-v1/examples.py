"""Generate complete static sets, with enough detail for close shots too."""
from pathlib import Path
import json,sys,math
import numpy as np
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'sets'))
from assets import *
from glb import Writer,File
ROOT=Path(__file__).resolve().parent
OUT=ROOT/'input'
MATS.update({'Grass':(None,1,.9,0),'Olive leaf':(None,1,.77,0),
             'Rope':(None,1,.71,0),'Sail':('wool',4,.87,0),'Roof':('brick',4,.83,0),
             'Hair':(None,1,.71,0),'Sash':(None,1,.68,0),'Clay':(None,1,.74,0)})
NAMES=['garden','hall','crowd','city','sea']


def gl(x):
    return np.asarray(x)[...,[0,2,1]]*[1,1,-1]


class Set:
    def __init__(self):
        self.writer=Writer()
        self.doc=self.writer.doc
        self.textures={}
        self.materials={}
        self.prototypes={}
        self.clones={}
        self.counts={}

    def material(self,name):
        if name in self.materials:return self.materials[name]
        tex,size,r,m=MATS[name]
        pbr=dict(roughnessFactor=r,metallicFactor=m)
        mat={'name':name,'pbrMetallicRoughness':pbr}
        if name in ('Olive leaf','Grass','Sail'):mat['doubleSided']=True
        if name=='Olive leaf':mat.update(alphaMode='MASK',alphaCutoff=.47)
        if tex:
            if tex not in self.textures:
                i=len(self.textures)
                self.textures[tex]=i
                view=self.writer.block((ROOT/'work/maps'/(tex+'_color.jpg')).read_bytes())
                self.doc['images'].append(dict(name=tex,bufferView=view,mimeType='image/jpeg'))
                self.doc['textures'].append(dict(source=i))
            pbr['baseColorTexture']={'index':self.textures[tex]}
        i=len(self.materials)
        self.materials[name]=i
        self.doc['materials'].append(mat)
        return i

    def model(self,key,make):
        if key in self.prototypes:return self.prototypes[key]
        parts.clear()
        make()
        groups={}
        for chunk in parts.values():
            for name,data in chunk.items():groups.setdefault(name,[]).extend(data)
        prim=[]
        add=self.writer.add
        for name,data in groups.items():
            p,n,uv,c,f=collect(data)
            n=unit(n)
            n[np.linalg.norm(n,axis=1)<.8]=[0,0,1]
            a,b,h=p[f].transpose(1,0,2)
            side=(np.cross(b-a,h-a)*n[f].sum(1)).sum(1)
            f[side<0]=f[side<0,::-1]
            rgba=np.clip(np.c_[c,np.ones(len(p))],0,1)
            if name=='Olive leaf':rgba[:,3]=np.tile([.34,.92,1.,.96,.34,.96],len(p)//6)
            attr=dict(POSITION=add(np.float32(gl(p)),True),NORMAL=add(np.float32(gl(n))),
                      COLOR_0=add(np.uint8(rgba*255+.5),meta={'normalized':True}))
            if MATS[name][0]:attr['TEXCOORD_0']=add(np.float32(uv))
            idx=add(f.astype('u2' if len(p)<65535 else 'u4'),index=True)
            prim.append(dict(attributes=attr,indices=idx,material=self.material(name)))
        self.prototypes[key]=prim
        return prim

    def put(self,key,make,xyz=(0,0,0),angle=0,scale=1,copies=3):
        prim=self.model(key,make)
        count=self.counts[key]=self.counts.get(key,0)+1
        ident=(key,count%copies)
        if ident not in self.clones:
            self.clones[ident]=len(self.doc['meshes'])
            self.doc['meshes'].append(dict(name=key,primitives=prim))
        size=np.broadcast_to(scale,3)[[0,2,1]].tolist()
        node=dict(name=key+' '+str(count),translation=gl(xyz).tolist(),mesh=self.clones[ident],
                  rotation=[0,math.sin(angle*.5),0,math.cos(angle*.5)],scale=size)
        self.doc['scenes'][0]['nodes'].append(len(self.doc['nodes']))
        self.doc['nodes'].append(node)

    def path(self,eye,at,travel,fov,far,sun,shadow,fill=.8):
        frames=[]
        for f in np.linspace(0,1,96):
            t=f*f*(3-2*f)-.5
            delta=V(travel)*t
            frames.append(dict(eye=gl(eye+delta).tolist(),target=gl(at+.24*delta).tolist(),hfov=fov))
        self.track=dict(width=960,height=540,near=.04,far=far,fps=24,
            sun=gl(unit(V(sun))).tolist(),shadow=[*gl(shadow[:3]).tolist(),shadow[3]],fill=fill,frames=frames)


def grass():
    n=363
    origin=np.c_[R(-.46,.46,(n,2)),np.full(n,-.015)]
    a=R(0,6.28,n)
    d=np.c_[np.cos(a),np.sin(a),np.zeros(n)]
    w=np.cross(d,[0,0,1])*R(.006,.019,(n,1))
    h=R(.065,.335,(n,1))
    steps=np.arange(5)[:,None,None]/4
    blade=origin+h*(d*.76*steps**2+[0,0,1]*steps)
    p=np.stack([blade-w*(1-.996*steps),blade+w*(1-.996*steps)],2).transpose(1,0,2,3)
    f=(grid(5,2)+np.arange(n)[:,None,None]*10).reshape(-1,3)
    c=(np.array([.23,.301,.055])*R(.47,1.36,(n,1,1,1))*(.48+.74*steps[None])).reshape(n,5,1,3)
    add('Tufts','Grass',p,f,np.zeros((n*10,2)),np.repeat(c,2,axis=2).reshape(-1,3))


def olive():
    tube('Bark','Timber',[[0,0,0],[-.03,.04,.46],[.13,-.06,1.22],[-.08,.15,1.85]],.193,.51,14)
    centers=[]
    for i in range(13):
        a=.51+i*2.397
        h=R(.94,1.64)
        b=V([math.cos(a),math.sin(a),R(.63,1.49)])
        end=[0,0,h]+b*R(1.02,1.65)
        tube('Branch','Timber',[[0,0,h],[.52*b[0],.52*b[1],h+.31],end],R(.056,.086),.48,10)
        for j in range(6):
            tip=end+R(-.75,.75,3)
            tube('Branch','Timber',[end,(end+tip)*.5+[0,0,.16],tip],R(.013,.025),.63)
            centers.append(tip)
    n=len(centers)*67
    o=np.repeat(centers,67,axis=0)+rng.normal(0,.294,(n,3))
    d=unit(R(-1,1,(n,3)))*R(.081,.191,(n,1))
    v=unit(np.cross(d,R(-1,1,(n,3))))*R(.014,.043,(n,1))
    pts=np.stack([o,o+.32*d+v,o+.67*d+v,o+d,o+.67*d-v,o+.28*d-v],1)
    pts[:,[0,3],2]-=.027
    f=(np.array([[0,1,5],[1,2,5],[2,4,5],[2,3,4]])+np.arange(n)[:,None,None]*6)
    c=R(.49,1.4,(n,1))*np.array([.201,.265,.081])
    c[::9]=[.37,.414,.26]
    add('Foliage','Olive leaf',pts,f,np.zeros((n*6,2)),np.repeat(c,6,0))


def stones():
    for i in range(6):
        oval('Stones','Tuff',(*R(-.37,.37,2),.035),R(.07,.18,3)*[1.5,1,.71],stone(),R(-2,2),13)


def garden(s):
    s.put('Earth',lambda:terrain(0,0,0,85,85,.72))
    for i,x in enumerate(np.arange(-29,30,4.24)):
        for j,y in enumerate(np.arange(-27,30,4.24)):
            if abs(x)<2.74:continue
            s.put('Olive '+str((i+j*2)%5),olive,[x+R(-.62,.62),y+R(-.6,.6),0],R(0,6.28),R(.75,1.37))
    for i in range(550):
        x,y=R(-22,22,2)
        if abs(x)<1:continue
        s.put('Blades '+str(i%5),grass,(x,y,0),R(0,3.14),R(.69,1.67))
    for i in range(74):
        y=R(-24,25)
        s.put('Border stones '+str(i%3),stones,((1.05+R(-.17,.17))*(-1 if i%2 else 1),y,0),R(0,6.28),R(.75,1.29))
    for i in range(4):
        s.put('Stonework',lambda:wall('Retaining',-4,4,0,0,1.01,cap=True),(4,6.1+8*i,0),pi/2)
    for i in [0,1,2,4,6,8,9]:
        s.put('Cypress',lambda:tree((0,0,-.36),6.6,True),(-6.6+1.72*i,17.9+R(-4,4),0),R(0,3.14),R(.71,1.44))
    s.put('Jar',lambda:urn('Jar',(0,0,0),.86),[.93,-3.64,0])
    s.put('Hill',lambda:ridges(0,36,.56))
    s.path([-.55,-7.3,1.35],[.02,6.8,1.27],[.7,.91,.07],66,95,[-.71,.28,.92],[0,4,0,55],.79)

def seat():
    for y in [-.219,.219]:
        for x in [-.217,.217]:
            lathe('Seat','Timber',(x,y,0),[(.012,.001),(.039,.005),(.039,.036),(.03,.041),(.025,.054),(.036,.101),
               (.027,.26),(.033,.306),(.039,.33),(.034,.366),(.039,.43),(.015,.45)],.54,32)
            if y>0:
                pole('Rail','Timber',(x,y,.39),(x,y+.035,.948),.029,.46,22)
                oval('Rail','Timber',(x,y+.034,.966),(.044,.044,.058),.54,k=12)
    for i in range(4):
        slab('Seat',-.207+i*.138,0,.417,.135,.56,.07,'Timber',.56,0,.0075)
    for i in range(3):
        slab('Rail',0,.251,.64+i*.094,.46,.042,.087,'Timber',.65,0,.009)
    for x in [-.212,.212]:
        pole('Brace','Timber',(x,-.22,.19),(x,.22,.19),.019,.532,12)


def aisle():
    column('Arcade',0,0,.316,4.31,fluted=True)
    arch('Vault',0,1.76,4.27,1.47,.616,.317,pi/2,fill=True)
    slab('Coping',0,1.76,6.16,.851,3.52,.22,'Lime',.94)
    for i in range(16):
        slab('Band',0,i*.22,6,.719,.143,.177,'Chalk',1.1)
    for i in range(6):
        for side in [-1,1]:
            p=[.32*side,i*.54+.23,6.29]
            oval('Trim','Clay',p,(.06,.069,.069),[.51,.35,.14],k=10)


def carpet(width,height):
    def tile():
        pave('Paving',-width/2,width/2,-height/2,height/2)
    return tile


def hall(s):
    for x in [-8,0,8]:
        for i in range(9):
            s.put('Floor '+str(i%3),carpet(8,6),(x,6*i-24,0))
    for step in range(4):
        for j in range(6):
            slab_width=1.79-.113*step
            s.put('Dais '+str(step),lambda:slab('Step',0,0,0,slab_width-.007,3.74-step*.54,.152,'Paving',1.03),
                  ((j-2.5)*slab_width,16,.152*step))
    for y in np.arange(-24.64,22.01,3.52):
        for x in [-10.65,-5.46,5.46,10.65]:
            s.put('Marble arcade',aisle,(x,y,0))
        for x in [-8.13,8.13]:
            s.put('Side table',lambda:table('Table',0,0,0,1.61,.731,.852),(x,y,0))
            for i in range(3):
                s.put('Pitcher '+str(i),lambda:urn('Pitcher',(0,0,0),.58-i*.078),
                      (x-.53+i*.527,y,.854),R(0,3),R(.91,1.11))
    for y in np.arange(-23,15,1.24):
        for u in [-1,1]:
            for i in range(4):
                s.put('Chair',seat,((1.55+.816*i)*u+R(-.071,.071),y,0),pi+R(-.11,.11),R(.98,1.02))
    for i in range(-3,4):
        x=i*3.42
        s.put('Screen',lambda:wall('Rear',-1.71,1.71,0,0,6.55,cap=True),(x,19,0))
        s.put('Curtain',lambda:curtain(i%2),(x,18.61,0))
    for i in [-1,1]:
        s.put('Column',lambda:column('Pillar',0,0,.35,5.54,fluted=True),(i*2.23,16,.61))
        s.put('Vessel',lambda:urn('Vase',(0,0,0),1.48),(i*3.57,15.4,.61))
    for j in range(-6,6):
        y=j*4.28
        s.put('Ceiling',lambda:ceiling('Ceiling',-5.59,5.59,-2.14,2.14,7.09,True),(0,y,0))
        s.put('Tie beam',lambda:slab('Beam',0,0,0,11.31,.42,.5,'Timber',.54),(0,y,6.36))
        for side in [-1,1]:
            s.put('Tribune',lambda:slab('Lintel',0,0,0,.57,4.29,.31,'Timber',.82),(side*5.42,y,6.83))
    s.put('Stand',lambda:table('Table',0,0,0,2.1,.86,.93),(0,15.68,.61))
    s.path([-.41,-6,1.62],[.49,15.8,2.34],[1.02,2.34,.12],63,64,[-1.41,-.41,1.031],[-1,6,0,42],.98)


def curtain(j):
    u,v=np.meshgrid(np.linspace(-1,1,56),np.linspace(0,1,12))
    p=np.stack([u*1.03,-.109*np.cos(u*17)+.06*v,5.94-3.14*v+.093*np.cos(3*u)],2)
    shape('Panel','Wool',p[:,::-1],[.574,.068,.046] if j else [.048,.152,.318])
    for i in [-1,1]:
        pole('Gold edge','Clay',(i,-.11,2.74),(i,-.11,5.91),.031,[.83,.47,.1])


def walker(i):
    person(V([0.,0.,0.]),0,False)
    hair=[[.052,.033,.024],[.093,.053,.034],[.164,.132,.12],[.024,.018,.016]]
    robe=[[.187,.284,.37],[.491,.146,.073],[.608,.47,.311],[.53,.48,.39],[.24,.158,.11],[.381,.182,.164],
          [.78,.657,.471],[.116,.18,.152],[.443,.305,.131],[.171,.153,.216],[.536,.285,.193],[.46,.407,.275]]
    for name,items in parts['Figure'].items():
        for k,(p,n,uv,c,f) in enumerate(items):
            if name=='Wool' and c.mean(0)[2]>.24:c=np.broadcast_to(robe[i],p.shape)
            if name=='Hair':c=c*(V(hair[i%4])/[.044,.021,.014])
            if name in ('Face','Skin','Finger'):c=c*(.72+.1*(i%5))
            items[k]=p,n,uv,c,f
    if i%3==0:
        lathe('Cloth','Wool',(0,0,1.58),[(.097,.053),(.146,.124),(.119,.171),(.031,.198)],
              [.87,.77,.606],48,rough=.029,flute=.041)
    lathe('Belt','Sash',(0,0,.8),[(.209,-.042),(.208,.04)],robe[(i+2)%12],48,stretch=(1,.77))


def crowd(s):
    for y in range(-12,14,6):
        for x in (-8,0,8):s.put('Pavement',carpet(8,6),(x,y,0))
    for j in range(-7,10):
        for i in range(-8,9):
            if j<3 and abs(i)<2:continue
            k=int(R(0,12))
            s.put('Group '+str(k),lambda:walker(k),(i*1.03+R(-.19,.19),j*1.061+R(-.22,.22),0),
                  R(-.524,.524)-.086*i,[R(.86,1.12),1,R(.84,1.1)])
    for i in range(-3,4):
        s.put('Arcade',aisle,(3.52*i,11.76,0),-pi/2)
        s.put('Wall',lambda:wall('Gate',-1.76,1.76,0,0,6.7,cap=True),(3.52*i,13,0))
    s.path([.25,-2.56,2.27],[.21,4.31,1.19],[-.72,1.06,-.57],57,47,[.74,-.55,1.05],[0,4,0,29],.96)


def villa(j):
    s=R(4.63,5.57)
    d=R(4.7,5.7)
    h=R(3.81,8.56)
    exterior=R(.57,1.08)
    slab('Base',0,0,-2,s,d,h+2,'Stucco',exterior)
    slab('Roof',0,0,h-.13,s+.29,d+.29,.26,'Paving',.89)
    for k in [-1,1]:
        slab('Ledge',0,k*d*.5,h+.09,s,.18,.44,'Stucco',exterior)
        slab('Ledge',k*s*.5,0,h+.09,.18,d,.44,'Stucco',exterior)
        for level in range(max(1,int((h-1.1)//2.7))):
            for z in [-1,0,1]:
                x=z*s*.317
                slab('Shutter',x,k*(d*.5+.058),h-1.653-2.452*level,.631,.14,1.04,'Timber',.106)
                slab('Sill',x,k*(d*.5+.106),h-1.731-2.452*level,.81,.26,.124,'Lime',1.07)
                for a in range(3):slab('Bars',x+.15*(a-1),k*(d*.5+.13),h-1.635-2.452*level,.031,.04,.963,'Timber',.587)
        for z in [-1,1]:
            slab('Window',k*(s*.5+.047),z*d*.26,h-1.866,.071,.794,1.097,'Timber',.22)
    planks('Door',0,-d*.5-.01,.019,1.057,2.284)
    if j%2:urn('Jar',(-1.61,-d*.5-.31,.02),.882)
    if j%3:
        slab('Loft',-.85,.53,h+.11,2.91,2.51,1.667,'Stucco',.951)
        slab('Roof',-.85,.53,h+1.79,3.147,2.61,.275,'Roof',1.04)
        slab('Loft door',-.85,-.835,h+.17,.77,.21,1.616,'Timber',.38)
    else:
        for i in range(5):
            urn('Jar',(-1.71+i*.73,1.35,h+.14),.702+.12*(i%2))


def gate():
    tower(0,0,13.61,3.52)
    for h in [1.6,6.99,12.29]:
        slab('Stone belt',0,0,h,5.72,5.73,.23,'Paving',.76)
    for dx in [-1.4,0,1.4]:
        for h in [4.82,10.61]:
            slab('Loophole',dx,-2.718,h,.407,.093,1.12,'Timber',.145)
    for i in range(4):
        for j in [-1,1]:
            slab('Pillar',j*2.59,-2.622,i*3.19,.451,.517,3.18,'Lime',.91)


def city(s):
    for i in range(-14,15):
        for j in range(-11,14):
            if not i or not j or (abs(i)<3 and 3<=j<=6):continue
            k=(i*7+j*5)%13
            x=i*6.85-1.211*np.sign(i)
            y=j*6.92-1.21*np.sign(j)
            z=0
            s.put('Dwelling '+str(k),lambda:villa(k),(x+R(-.18,.18),y+R(-.18,.18),z),
                  (pi if R()<.31 else 0)+R(-.05,.05),R(.92,1.031))
    for i in range(-9,10):
        y=i*11.4
        s.put('Street',lambda:pave('Road',-2.62,2.62,-5.7,5.7),(0,y,0),0,1)
    s.put('Land',lambda:terrain(0,0,-.041,330,330,.87))
    s.put('Hills',lambda:ridges(0,109,2.7))
    for side in [-1,1]:
        for j in range(6):
            s.put('Stoa',aisle,(11.31*side,17.6+4.55*j,.09),0,1.3)
        s.put('Gatehouse',lambda:gate(),(5.32*side,39.2,0))
        for i in range(10):s.put('Cypress',lambda:tree([0,0,-.8],8,True),(side*7,19.48+i*1.91,.035),R(-2,2),R(.84,1.09))
    s.put('Center arch',lambda:arch('Portal',0,0,5.15,2.61,4.76,.674,0,fill=True),(0,39.2,0))
    s.put('Gate roof',lambda:slab('Overhang',0,0,0,6.31,5.61,.51,'Paving',.94),(0,39.2,8.49))
    for side in (-1,1):
        s.put('Parade',lambda:pave('Steps',-5.38,5.38,-15,15),(side*8.01,30,.013))
    for i in range(17):
        s.put('Amphora',lambda:urn('Jar',(0,0,0),.8),(R(-2.09,2.09),R(-5,36),0),R(0,6.28))
    s.path([5,-19,15.11],[-1.45,24,3.81],[7,4,1.99],65,198,[-1,-.517,1.02],[0,26,0,128],.84)

def sea_tile():
    u,v=np.meshgrid(np.linspace(0,32,122),np.linspace(0,32,122))
    a,b=u*np.pi/16,v*np.pi/16
    z=.064*np.sin(a*4+b)+.039*np.sin(a+b*13)+.027*np.cos(a*9-b*6)+.017*np.cos(a*16+13*b)
    nx=(.064*4*np.cos(a*4+b)+.039*np.cos(a+b*13)-.027*9*np.sin(a*9-b*6)-.017*16*np.sin(a*16+13*b))*pi/16
    ny=(.064*np.cos(a*4+b)+.039*13*np.cos(a+b*13)+.027*6*np.sin(a*9-b*6)-.017*13*np.sin(a*16+13*b))*pi/16
    n=unit(np.stack((-nx,-ny,np.ones_like(z)),2))
    color=np.stack([.019+.008*np.cos(a+b*3),.14+z*.19,.181+z*.12],2)
    add('Waves','Sea',np.stack([u,v,z],2),grid(*z.shape),np.stack([u,v],2),color.reshape(-1,3),n.reshape(-1,3))


def boat(i):
    for side in [-1,1]:
        u,v=np.meshgrid(np.linspace(-1,1,96),np.linspace(0,1,16))
        x=u*5.8
        y=(.18+1.16*np.sin((v+.08)*1.414))*(1-u*u)**.65
        z=-.54+1.59*v+.586*u**4
        shape('Hull','Timber',np.stack([x,side*y,z],2),.67)
        tube('Guard','Timber',np.stack([x[-1],side*y[-1],z[-1]],1),.085,[1.,.781,.53],9)
    for j in range(23):
        x=(j-11)*.472
        slab('Deck',x,0,.87,.471,2.488*(1-(x/5.84)**2)**.68,.08,'Timber',.861)
    pole('Yard','Timber',(-.671,0,.823),(-.671,0,9.35),.114,.61,20,.081)
    pole('Yard','Timber',(-4.14,0,7.89),(3.08,0,8.62),.093,.63,17)
    for j in [-1,1]:
        tube('Tackle','Rope',
            [[-.671,0,9.35],[j*2.1,.03,4.648],[j*4.806,0,1.175]],.023,[.36,.209,.086])
    u,v=np.meshgrid(np.linspace(-1,1,46),np.linspace(0,1,36))
    x=-.585+u*(3.48-.694*v)
    y=-.184-1.052*np.sin(pi*v)*(1.031-.331*u*u)-.04*np.cos(21*u)
    z=8.19+.34*u-5.56*v+.453*v*u*u
    shape('Canvas','Sail',np.stack([x,y,z],2),[[.959,.852,.629],[.671,.218,.12],[.73,.71,.608]][i%3])
    for j in (8,18,28,38):
        tube('Seam','Rope',np.stack([x[:,j],y[:,j]-.022,z[:,j]],1),.018,[.587,.382,.21])


def coast():
    x,v=np.meshgrid(np.linspace(-260,260,501),np.linspace(0,1,102))
    y=59+v*92+np.sin(x*.046)*10+np.sin(x*.162)*4
    z=-4.1*np.exp(-62*v)+2.8+np.maximum(0,v-.32)*(43+8*np.cos(x*.107+v)-18*np.sin(x*.048+5*v)+5*np.sin(x*.21+v))
    z+=R(-1,1,z.shape)*v*1.87
    shape('Dunes','Mountain',np.stack((x,y,z),2),[.33,.261,.121])


def sea(s):
    for i in range(-9,9):
        for j in range(-8,4):
            s.put('Swell',sea_tile,(32*i,32*j,0))
    s.put('Cliffs',coast)
    for i in range(39):
        k=(i+2)%3
        if i<4:x,y,a,d=[(-8,-4,-.36,1.46),(13,9,.64,1.),(4,28,-.18,.76),(-24,14,-.18,.95)][i]
        else:
            x,y=R(-152,152),R(-135,52)
            if abs(x)<37 and y>-48:continue
            a,d=R(-.851,.84),R(.65,1.45)
        s.put('Sailboat '+str(k),lambda:boat(k),(x,y,0),a,d)
    for x in np.arange(-151,151,5.4):
        y=68+10*np.sin(x*.046)+4*np.sin(x*.162)
        for j in range(3):
            s.put('Seafront '+str(j),lambda:house(0,0,4.11+j*1.32,4.59),
                  (x+R(-.54,.54),y+5.66*j,2.),0,R(.84,1.2))
    for x in [-45,-18,12,54]:s.put('Port',lambda:tower(0,0,13.1,4.26),(x,79+12*np.sin(x*.046),1.96))
    s.path([4,-37.4,8.02],[-1.65,4,3.653],[5.7,2.4,.41],57,228,[-.941,-.371,.772],[0,19,0,136],1.01)
