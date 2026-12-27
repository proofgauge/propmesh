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
            oval_at('Hair',.072*sin(a)*sin(v),-.016-.096*cos(a)*sin(v),h+.124*cos(v)+.009,
                    [r,r,r],hair*R(.81,1.47),6)
