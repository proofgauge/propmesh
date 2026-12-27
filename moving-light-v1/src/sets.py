"""Procedural test sets. Coordinates in metres with Z up."""
from forms import *
import math

MATS.update({
    'Skin':(None,1,.72,0),'Face':(None,1,.74,0),'Finger':(None,1,.67,0),
    'Parchment':('stucco',.34,.76,0),'Ink':(None,1,.6,0),
    'Sea':(None,1,.132,0),'Mountain':(None,1,.9,0),
    'Fire':(None,1,.6,0),'City':(None,1,.75,0),'Eye':(None,1,.24,0),
    'Foliage':(None,1,.96,0),'Gold':('stucco',.135,.32,.65)})


def oval(name,mat,c,r,col,rot=0,k=16):
    t=np.linspace(-pi/2+.002,pi/2-.002,k)
    lathe(name,mat,c,list(zip(np.cos(t)*r[0],np.sin(t)*r[2])),col,k*2,rot,stretch=(1,r[1]/r[0]))


def shape(name,mat,p,col=1.):
    h,w=p.shape[:2]
    v,u=np.indices((h,w))
    add(name,mat,p,grid(h,w),np.stack([u/(w-1),v/(h-1)],2),col)


def tree(p,h,slender=False):
    name='Cypress' if slender else 'Orchard'
    p=V(p)
    pole(name,'Timber',p,p+[0,0,h*.84],h*.027,.43,10,h*.01)
    for i in range(17 if slender else 9):
        a=i*2.4
        z=.19+.75*i/17 if slender else R(.48,.89)
        r=(.056*(1.18-z)+.013 if slender else R(.13,.265))*h
        b=p+V([r*cos(a),r*sin(a),z*h])
        pole(name,'Timber',p+[0,0,h*(z-.29)],b,h*.009,.42,8,h*.004)
        for j in range(4):
            q=b+R(-.6,.6,3)*r
            col=V([.042,.084,.031] if slender else [.117,.164,.064])*R(.62,1.51)
            dot=.046 if slender else .104
            a1=np.linspace(-pi/2+.002,pi/2-.002,8)[:,None]
            b1=np.linspace(0,2*pi,13)[None,:]
            unit=np.stack(np.broadcast_arrays(np.cos(a1)*np.cos(b1),np.cos(a1)*np.sin(b1),np.sin(a1)),axis=2)
            points=q+unit*h*dot*[1,1,2.1 if slender else .92]*R(.74,1.3,unit.shape[:2]+(1,))
            shape(name,'Foliage',points,col*R(.72,1.21,points.shape).reshape(-1,3))


def archway(x,y,r,h,angle=0):
    for s in [-1,1]:
        q=spin(angle)@[(r+.186)*s,0,0]+[x,y,0]
        column('Arcade',*q[:2],.204,h,fluted=True)
    arch('Arcade',x,y,h,r,.51,.386,angle,fill=True)
    block('Arcade','Lime',(x,y,h+r+.56),(2*r+.84,.69,.15),1,angle)


def court():
    pave('Terrace',-6.2,5.1,-6.5,4)
    wall('Rear',-6.2,5.1,4.2,0,.74,cap=True)
    for j in range(2):
        archway(2.51,.41+2.64*j,1.121,2.49,pi/2)
    for x,y,h in [(-1.45,1.1,1.045),(2.29,3.244,1.115)]:
        standard(x,y,0,0,h,'Oil')
    for x,y,h in [(-1.96,1.34,.61),(-1.74,1.72,.496),(-2.63,1.04,.86),(1.7,3.19,.64)]:
        urn('Jars',(x,y,0),h)
    for i in range(3):
        slab('Seat',-.12,3.46+.11*i,i*.146,2.64-.175*i,.95-.214*i,.146,'Paving',.93)
    wall('Left',-5.8,4,-3.38,0,3.43,side=True)
    for x,y,h in [(-4.57,4.85,5.3),(-3.3,5,5.6),(-2.07,6.32,4.8),(3.83,7,3.85)]:
        tree((x,y,-.5),h,True)
    for j in range(96):
        x,y=R(-31,36),R(10,57)
        h=R(-.4,1.66)+.145*(y-10)+.92*math.sin(.28*x+.1*y)
        w=R(2.32,4.57)
        house(x,y,h,w)
    for x,y,z in [(1.86,18,3.49),(-6.4,28,5.47)]:tower(x,y,z,1.72)
    ridges(-9,90,.59)


def house(x,y,h,w):
    w2=w*R(.79,1.06)
    col=V([.662,.54,.39])*R(.58,1.09)
    slab('Houses',x,y,h-max(w*1.8,h+1.),w,w2,max(w*1.8,h+1.),'City',col)
    slab('Houses',x,y,h,w+.15,w2+.15,.18,'City',col*.75)
    for dx in [-.23,.23]:
        slab('Houses',x+w*dx,y-w2*.5,h-.359*w,w*.112,.06,w*.182,'City',col*.115)


def tower(x,y,h,w):
    slab('Keep',x,y,h-4*w,w*1.54,w*1.54,3.94*w,'Lime',1.02)
    slab('Keep',x,y,h-.22*w,w*1.69,w*1.69,.26*w,'City',[.45,.298,.137])
    for a in range(4):
        for i in range(-1,2):
            q=spin(a*pi*.5)@[i*.565*w,.731*w,0]+[x,y,h]
            slab('Keep',*q,.29*w,.254*w,.302*w,'Lime',.78)


def ridges(x,y,scale=1):
    for i in range(3):
        u=np.linspace(-1,1,550)[None,:]
        v=np.linspace(0,1,43)[:,None]
        z=2.6+2.4*i+2.3*np.sin(u*11+i*2+v*.47)+2.64*np.cos(u*17-1.52*i+v*3)
        for k in range(6):
            z+=(np.sin(u*21*(2**k)+v*k*2+R(0,6))*.756+np.sin(v*17*(2**k)+u*15)*.49)*.727**k
        p=np.stack(np.broadcast_arrays(x+u*135*scale,y+(i+v)*18*scale,z*scale-14*scale*(1-v)**2),2)
        shape('Ridges','Mountain',p,[.174,.17,.118])


def bay():
    # Curved wavelets and a bent headland. Corrugations alter reflected highlights.
    u=np.linspace(-326,345,661)[None,:]
    v=np.linspace(-284,329,514)[:,None]
    z=.039*np.sin(1.39*v+.082*u)+.041*np.cos(.22*u+2.09*v)+.021*np.sin(2.3*u-v)+.018*np.cos(u*2.6+1.17*v)
    shape('Sea','Sea',np.stack(np.broadcast_arrays(u,v,z),2),[.031,.177,.202])
    def shore(x):
        return 57+41*np.sin(x*.021)+18*np.sin(.071*x+.49)+9*np.cos(x*.117)
    def terrain_z(x,y):
        d=np.clip((y-shore(x))/150,0,1)
        return d*(42+21*np.sin(x*.031+y*.013)+8*np.cos(y*.096+.024*x)+6*np.sin(x*.126-.086*y))+1.84
    u=np.linspace(-400,399,620)[None,:]
    v=np.linspace(-.03,1,165)[:,None]
    y=shore(u)+v*198
    h=terrain_z(u,y)-np.clip(-v*190,0,12)+R(-.46,.46,y.shape)
    for i in range(6):
        m=2**i
        h+=np.clip(v*4,0,1)*.625**i*(2.91*np.sin((u*.16+y*.26)*m+1.19)+1.67*np.cos((u*.61-y*.29)*m+.52))
    tint=np.clip(.68+.16*np.cos(u*.14+v*4)+.13*np.sin(u*.05+v*27)+R(-.051,.052,y.shape),.21,1.23)
    hue=V([.178,.232,.076])[None,None,:]+[.267,.083,.044]*np.clip(h[:,:,None]/43,0,1)
    shape('Coast','Mountain',np.stack(np.broadcast_arrays(u,y,h),2),(hue*tint[:,:,None]).reshape(-1,3))
    for i in range(419):
        x=R(-121,141)
        y=shore(x)+R(6,84)
        if R()<.102:
            tree((x,y,terrain_z(x,y)-1.45),R(4.1,9.3),True)
        elif abs(x-6)<74 or 93<x<117:
            house(x,y,terrain_z(x,y)+R(1.6,6.18),R(3.4,6.7))
    for x in [-54,4,37,86]:
        y=shore(x)+14
        tower(x,y,terrain_z(x,y)+15,5)
    for x,y in [(-27,5),(-48,-32),(20,-19),(44,16),(6,-36)]:
        w=R(.53,1.26)
        lathe('Fishing boats','Timber',(x,y,0),[(.1,-.31),(1.,.11),(1.24,.96),(.93,1),(.3,.4)],.48,20,stretch=(3*w,w))
        pole('Fishing boats','Timber',(x,y,.5),(x,y,7*w),.093,.62)
        p=V([[x,y,7*w],[x,y,1.35],[x+2.76*w,y-.39,1.35]])
        add('Fishing boats','Wool',p,[[0,1,2]],[[0,0],[0,1],[1,1]],[.98,.79,.57])
    ridges(0,255,6.41)


def book(x,y,z,scale=1.):
    # Two curved leaves with distinct covers, deckled fore-edges and raised ink.
    w=.247*scale
    d=.326*scale
    slab('Binding',x,y,z,w*2.15,d*1.09,.021,'Wool',[.147,.041,.019],b=.005)
    for side in [-1,1]:
        def pages(t,v):
            h=.019*np.sin(t*3.14)+.013*np.sin(t*5.5+.5)+.002*np.cos(v*3)
            return np.stack(np.broadcast_arrays(x+w*side*t,y+d*v,z+.064+h*scale),2)
        t=np.linspace(.015,1,54)[None,:]
        v=np.linspace(-.5,.5,16)[:,None]
        p=pages(t,v)
        shape('Paper','Parchment',p[:,::side],(1.26,1.21,.935))
        for j in range(13):
            line=p[0]-[0,j*.00018,.003*j]
            tube('Edge','Parchment',line,.00187,[.972,.83,.628] if j%3 else [.66,.561,.43],5)
            line=p[:,-1]+[side*j*.00022,0,-.003*j]
            tube('Edge','Parchment',line,.0019,[.83,.749,.523],5)
        for k in range(18):
            b=.407-k*.047
            u=.114+.047*(k<3)
            while u<.906:
                dx=R(.018,.112)
                ink=[.307,.034,.013] if k==0 or (u<.247 and k<4) else [.053,.025,.012]
                a=np.linspace(u,min(u+dx,.94),9)[None,:]
                at=b+R(-.004,.004,a.shape)
                seg=pages(a,at)[0]+[0,0,.00087]
                tube('Lines','Ink',seg,.00112*scale,ink,4)
                u+=dx+R(.007,.029)
        tube('Inlay','Gold',p[1:-1,51]+[0,0,.0007],.0014,[1.18,.662,.258],6)
    tube('Braid','Wool',[(x,y+d*.52,z+.074),(x,y,z+.08),(x+.05,y-.121,z+.097),
                         (x+.09,y-d*.536,z+.102),(x+.079,y-d*.588,z+.065),(x+.047,y-d*.607,z+.03)],
         .0032,[.53,.045,.026],8)


def leaves():
    pave('Flags',-4,4,-3,1.38)
    wall('House',-3.04,3,1.25,0,.85)
    section('Wall',-3,3,1.25,3,mat='Stucco',col=.92,z0=.84)
    slab('Skirt',0,1.037,.8,6,.093,.074,'Timber',.54)
    table('Table',-.16,.159,.0,1.69,.978,.783)
    book(-.202,-.017,.784,1.32)
    urn('Pitcher',(.394,.307,.783),.404,tint=(.576,.239,.125))
    urn('Ink',(-.709,.401,.784),.127,tint=(.164,.125,.095))
    scroll('Rolls',-.335,.474,.783,.15,.41)
    for x0 in (-.805,-.886):
        pole('Pens','Reed',(x0,-.109,.803),(x0+.048,.195,.803),.006,.945,9,.0048)
    urn('Jar',(.984,.462,.0),.739)


def window():
    pave('Flags',-2.8,2.98,-3.45,2.53)
    wall('Rear',-2.9,2.98,2.62,0,1.034)
    section('Plaster',-2.9,2.98,2.62,3.36,mat='Stucco',z0=1.03)
    section('East',-3.5,2.8,2.91,3.36,side=True,d=.34,col=.887)
    section('West',-3.5,2.8,-2.57,3.36,[(-1.33,-.123,.89,2.36),(.378,1.67,0,2.35)],side=True,d=.32)
    section('Front',-2.9,2.98,-3.53,3.35)
    for y in (-1.33,-.73,-.123):
        slab('Mullion',-2.43,y,.85,.18,.085,1.58,'Timber',.48)
    slab('Crossbar',-2.45,-.726,1.681,.135,1.315,.092,'Timber',.57)
    ceiling('Roof',-2.8,3,-3.6,2.76,3.2)
    wall('Bench',-.74,1.94,2.08,0,.475,cap=True)
    urn('Pot',(-.348,2.061,.61),.65)
    urn('Pot',(.094,2.086,.61),.391,tint=(.484,.274,.114))
    urn('Pitcher',(2.176,1.45,.0),.88)
    urn('Small pot',(1.807,1.095,0),.428,tint=(.691,.462,.328))
    for i in range(4):
        for x,w in pieces(-1.94,.07,.68):
            block('Stairs','Paving',(2.562-.345*i,x,.077*(4-i)),(.347,w-.007,.154*(4-i)),stone(),0,.012,.82)
    for h in (1.23,1.307):
        slab('Stripe',2.733,.125,h,.021,5,.028,'Stucco',[.363,.1,.044])


def person(position,turn=0,seated=False):
    # Local -Y is the front. The head and fingertips are separate sample surfaces.
    tr=spin(turn)
    def at(x,y,z):return tr@[x,y,z]+position
    def oval_at(mat,x,y,z,r,c,k=12):
        oval('Figure',mat,at(x,y,z),r,c,tr,k)
    faceclr=V([.485,.237,.125])
    hair=V([.044,.021,.014])
    robe=V([.213,.287,.315])
    h=1.285 if seated else 1.599
    bottom=.34 if seated else .103
    levels=[(.24,bottom),(.219,bottom+.26),(.168,h-.71),(.183,h-.56),(.19,h-.38),
            (.214,h-.271),(.232,h-.226),(.194,h-.191),(.072,h-.154)]
    lathe('Figure','Wool',position,levels,robe,94,tr,.003,.048,(1,.741))
    pole('Figure','Skin',at(0,.0,h-.208),at(0,0,h-.047),.059,faceclr)
    for i in range(2):
        a=np.linspace(0,2*pi,70)
        tube('Figure','Wool',[at(.112*cos(q),.088*sin(q),h-.171-.055*max(0,-sin(q))-.015*i) for q in a],.021,
             (.517,.304,.133) if i else (.362,.171,.061),9)
    for side in [-1,1]:
        s=side
        a=at(s*.188,0,h-.242)
        b=at(s*.251,-.098,h-.515)
        c=at(s*.139,-.39,h-.372) if seated else at(s*.246,-.1,h-.751)
        pole('Figure','Wool',a,b,.09,robe,22,.071)
        oval('Figure','Wool',a,[.086,.094,.083],robe)
        oval('Figure','Wool',b,[.072,.072,.078],robe)
        pole('Figure','Wool',b,c,.072,robe,22,.046)
        pole('Figure','Wool',b+(c-b)*.73,b+(c-b)*.836,.056,[.57,.291,.082],22,.055)
        if seated:
            palm=c+tr@[-s*.012,-.042,-.008]
            oval('Figure','Finger',palm,[.042,.062,.026],faceclr,tr)
            for i in range(4):
                a=palm+tr@[s*(i-1.5)*.018,-.032,.002]
                length=[.077,.087,.079,.065][i]
                b=a+tr@[-s*.006,-length*.53,-.005]
                d=b+tr@[-s*.002,-length*.47,-.019]
                tube('Figure','Finger',[a,b,d],.0098,faceclr,10)
                oval('Figure','Finger',d,[.0091,.009,.009],faceclr,tr,8)
            tube('Figure','Finger',[palm,palm+tr@[-s*.044,-.018,0],palm+tr@[-s*.056,-.053,-.025]],.013,faceclr,10)
        else:
            oval('Figure','Finger',c+[0,0,-.046],[.029,.052,.075],faceclr,tr)
            oval_at('Ink',.086*s,-.041,.048,[.056,.122,.051],hair)
            pole('Figure','Skin',at(.086*s,0,.064),at(.086*s,0,.183),.048,faceclr)
    profile=[(.005,-.121),(.034,-.115),(.055,-.09),(.068,-.064),(.078,-.025),(.08,.006),(.079,.048),(.073,.076),(.054,.102),(.021,.117),(.002,.119)]
    lathe('Figure','Face',at(0,-.027,h),profile,faceclr,46,tr,stretch=(1,1.24))
    for s in [-1,1]:
        oval_at('Skin',.078*s,-.031,h-.023,[.014,.016,.028],faceclr)
        oval_at('Eye',.032*s,-.117,h-.006,[.019,.006,.006],[.516,.338,.196])
        oval_at('Eye',.031*s,-.123,h-.007,[.006,.003,.005],hair)
        for z,r in [(.012,.0045),(-.003,.0022)]:
            tube('Figure','Skin',[at(x*s,-.128+8*x*x,h+z+.003*sin(x*83-.721)) for x in np.linspace(.012,.052,12)],r,hair,8)
    oval_at('Face',0,-.121,h-.026,[.012,.016,.031],faceclr)
    oval_at('Face',0,-.136,h-.045,[.014,.013,.011],faceclr)
    tube('Figure','Face',[at(x,-.111+9*x*x,h-.071-.001*cos(171*x)) for x in np.linspace(-.026,.026,16)],.0027,[.19,.044,.027],7)
    for a in np.arange(0,2*pi,.233):
        for v in np.arange(.16,1.96-.826*cos(a),.224):
            r=R(.019,.026)
            oval_at('Skin',.072*sin(a)*sin(v),-.016-.096*cos(a)*sin(v),h+.124*cos(v)+.009,
                    [r,r,r],hair*R(.81,1.47),6)


def lamps():
    pave('Floor',-3,3,-3.23,2)
    wall('Chamber',-3.2,3.1,1.51,0,3.4)
    table('Reading',-.031,-.248,0,1.635,.75,.783)
    book(.012,-.207,.783,.818)
    person(V([.012,.296,0]),-.074,True)
    oil('Oil',-.338,-.112,.783,0)
    lathe('Candle','Wool',(.435,-.076,.783),[(.041,0),(.035,.25),(.034,.268),(.022,.265),(.001,.259)],[1.39,1.14,.74],38,rough=.019)
    pole('Wick','Carbon',(.435,-.076,1.04),(.435,-.076,1.071),.003,.12)
    lathe('Fire','Fire',(.435,-.076,1.064),[(.002,.0),(.007,.007),(.006,.017),(.0003,.034)],1,16)
    lathe('Pan','Bronze',(.639,.04,.783),[(.02,0),(.081,0),(.118,.076),(.116,.088),(.104,.088),(.084,.057),(.003,.047)],[.351,.217,.101],41)
    for i in range(33):
        a=R(0,6.28)
        r=R(.009,.086)
        block('Pan','Ember',(.639+r*cos(a),.04+r*sin(a),.864+R(-.009,.014)),R(.024,.041,3),R(.6,1.01),R(-3,3),.005,.8)
    pole('Torch','Timber',(-.812,.502,.0),(-.812,.502,1.281),.037,.46,12,.067)
    for i in range(8):
        a=2.4*i
        x,y=-.812+.039*cos(a),.502+.039*sin(a)
        pole('Torch','Carbon',(x,y,1.087),(x,y,1.31),.023,.26,8,.018)
        # A taper and two lateral oscillations as in fire-v1/src/volume.hpp.
        u=np.linspace(0,1,30)[:,None]
        v=np.linspace(0,2*pi,11)[None,:]
        height=.232*(.74+.33*cos(a))
        neck=.68+.32*np.clip(7*u,0,1)**2
        radius=.024*neck*(1-u)**.613*(1+.20*np.sin(16*u+a)+.14*np.sin(34*u-a))
        X=x+radius*np.cos(v)+u*(.052+.018*np.sin(8.3*u+a))
        Y=y+radius*np.sin(v)+u*.026*np.cos(6*u-a)
        Z=1.294+u*height+.0*v
        col=V([1.25,.47,.03])[None,None,:]+np.clip(1.7-2*u[:,:,None],0,1)*[.95,.44,.13]
        shape('Torch','Fire',np.stack([X,Y,Z],2),np.broadcast_to(col,X.shape+(3,)).reshape(-1,3))
    for z in (1.12,1.149,1.239):
        lathe('Binding','Reed',(-.812,.502,z),[(.065,0),(.071,.004),(.071,.017),(.063,.019)],.61)

    urn('Jar',(.74,.96,0),.976)


def steps():
    pave('Apron',-13,12,-8.4,13.2,sz=1.09)
    for j in range(7):
        for y,d in pieces(-6.71,6.,.89,.23):
            block('Steps','Paving',(1.036+j*.413,y,(j+1)*.076),(.409,d-.005,(j+1)*.152),stone()*1.19,0,.01,.61)
    pave('Landing',3.739,13.7,-6.7,9.31,1.064)
    wall('Left',-11.46,13.6,5.2,0,3.92,cap=True)
    archway(-2.46,2.58,1.296,2.21,pi/2)
    person(V([-.624,.64,0]),-.71)
    for y in [-1.439]:
        block('Post','Timber',(-1.93,y,1.303),(.189,.169,2.606),.69,0,.009,.72,3)
        block('Post','Timber',(-1.84,y,1.941),(.121,1.656,.151),.891,0,.006,.71)
        slab('Foot',-1.93,y,0,.426,.472,.144,'Paving',.79)


def geometry(room):
    parts.clear()
    lights.clear()
    rng.bit_generator.state=np.random.default_rng(767245).bit_generator.state
    globals()[room]()
    return parts
