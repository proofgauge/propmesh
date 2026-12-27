"""All colour, relief, roughness and metallic signals are synthesized here."""
import numpy as np
from numpy import abs, cos, sin, exp, sqrt, maximum
from .fields import sat, smooth, pulse, TAU


def stone(t):
    k,a,x,y=t.k,t.a,t.x,t.y
    grain=t.noise(907)
    bedding=t.noise(6,83)
    p=t.low*.63+t.mid*.43+t.fine*.24+t.grit*.15
    rough=k=='limestone_rock'
    polished=k=='limestone_floor'
    dark=k=='basalt'
    pores=smooth(1.35-.42*a-.23*dark,2.25-.3*a,t.grit+.27*t.mid+.19*grain)
    crust=smooth(.39,1.2,p+.25*bedding)
    drag=t.noise(128,13)
    chisel=pulse(sin(TAU*(x*61+y*9+.12*drag+.031*t.grit)),27)*smooth(.2,.94,t.mid)
    vein=abs(sin(TAU*(x+2*y+.14*t.low+.057*t.mid+.011*t.fine+.007*t.grit)))
    fault=exp(-vein*46)*sat(.4+.71*t.low)
    if k=='sandstone':
        z=12*y+2*x+.66*t.low+.089*t.mid+.03*t.fine
        layers=.58*sin(TAU*z)+.22*sin(TAU*(2*z+.3))+.065*sin(TAU*(7*z+.26))
        t.tone(.079*layers+.035*bedding)
        t.mix(.53*pulse(.77+layers,33))
        t.h+=.096*layers+.045*bedding
    if rough:
        block=abs(t.mid+.34*t.fine+.12*t.grit)
        t.h+=.16*p-.117*block
        t.tone(.052*p-.054*block)
    if dark:
        blisters=smooth(.84,1.44,.85*t.fine+.27*t.grit+.16*t.mid)
        t.mix(.7*blisters)
        t.h-=.214*blisters
        t.tone(.021*grain)
    t.tone((.038 if polished else .058)*p+.024*t.grit+.019*grain)
    t.mix((.21+.29*a)*crust+.07*sat(bedding))
    t.tone(-(.19+.065*a)*pores-.083*fault)
    t.h+=(.053*t.mid+.043*t.fine+.026*t.grit+.014*grain-.21*pores-.072*fault)*(.44 if polished else 1.)
    if k=='limestone':
        t.h+=(.049*drag-.1*chisel)*(1-.45*a)
        t.tone(-.057*chisel+.014*drag)
    t.r+=.073*t.grit+.045*crust+.094*pores


def marble(t):
    x,y=t.x,t.y
    f=.302*t.low+.082*t.mid+.022*t.fine+.0045*t.grit
    u=x+2*y+f
    v=3*x-y+.17*t.noise(4)-.064*t.mid+.022*t.fine-.008*t.grit
    vein=abs(sin(TAU*u))
    fracture=abs(sin(TAU*v))
    lode=.58*exp(-17*vein)+.30*exp(-4*vein)
    lace=.37*exp(-39*fracture)*sat(.44+.37*t.low)
    t.tone(.027*cos(TAU*u)+.037*t.mid+.019*t.fine+.009*t.grit+.024*t.low)
    if t.k=='marble_purple':
        crystals=smooth(.78,1.61,.8*t.fine+.71*t.grit-.28*t.low)
        t.mix(.73*crystals+.41*lode+.55*lace)
        t.h+=.03*crystals
    else:
        t.mix(sat(lode+lace)*(.79 if t.k=='marble_green' else .7))
        t.mix(smooth(.56,1.5,t.dirt)*.28,'89a780' if t.k=='marble_green' else 'c79467')
    t.h+=.015*t.grit+.023*t.fine-.072*lode-.041*lace
    t.r+=.036*t.fine+.042*lode+.033*t.low


def earth(t):
    x,y,k,a=t.x,t.y,t.k,t.a
    grit=t.noise(931)
    fleck=smooth(1.,1.77,t.grit+.28*t.mid+.16*grit)
    pits=smooth(1.11,1.78,-t.grit-.38*t.fine+.11*grit)
    if k in ('plaster','painted_wall'):
        # Sweeping trowel passes stop in interrupted arcs. A chipped rim
        # exposes aggregate below the lime, with a ridge along the break.
        lime=k=='plaster'
        z=sin(TAU*x)*.46+cos(TAU*y)*.21+.08*t.low
        drag=sin(TAU*(18*y+4*x+z*7+.13*t.mid+.034*t.fine))
        sweep=smooth(-.24,.82,t.mid-.26*t.fine)*pulse(drag+.82,42)
        damage=t.low*.49+t.mid*.46+t.fine*.259+t.grit*.14+.058*grit
        depth=damage-(1.54-a*1.22+(.0 if lime else .25))
        loss=smooth(-.026,.047,depth)
        lip=pulse(depth+.035,260)
        t.tone(.028*t.low+.018*t.mid+.025*t.fine+.023*t.grit+.013*grit)
        t.mix(smooth(.51,1.14,damage)*(.17+.28*a),'b1966d' if lime else '53675c')
        t.mix(loss*.94)
        t.tone(loss*(.071*t.fine+.066*t.grit+.052*grit-.14*pits)-.049*lip)
        t.tone(.017*sweep*(1.-loss))
        t.h+=.063*t.low+.042*t.mid+.021*t.fine+.013*t.grit+.013*grit
        t.h+=(.012*drag+.024*sweep if lime else .025*t.noise(628,258))*(1-loss)
        t.h+=loss*(-.296+.068*t.grit+.046*grit-.102*pits)+lip*.065
        t.r+=.041*t.grit+.178*loss
        return
    if k=='sand':
        wave=7*y-2*x+.25*t.low+.041*t.mid
        ripples=sin(TAU*wave)+.26*cos(2*TAU*wave+.7)
        t.tone(.043*ripples+.058*grit+.04*t.grit+.023*t.mid)
        t.mix(fleck*.46)
        t.h+=.131*ripples+.056*grit+.024*t.fine
        return
    if k in ('clay','terracotta'):
        throw=k=='terracotta'
        rhythm=72*y+.16*sin(TAU*(x+4*y))+.19*t.noise(3,27)
        line=sin(TAU*rhythm)
        drag=t.noise(6,213)
        t.tone(.051*t.low+.028*t.mid+.023*t.fine+.022*t.grit+.014*grit)
        t.mix(.48*smooth(.46,1.48,t.dirt-.41*t.low)+.47*pits)
        t.tone(.085*fleck+.017*drag+.008*line)
        t.h+=(.041*line+.054*drag if throw else .089*t.mid+.059*t.low)
        t.h+=.018*t.grit+.028*t.fine-.156*pits+.013*grit
        t.r+=.075*t.low+.046*t.grit+.04*drag
        return
    breaks=abs(sin(TAU*(x-2*y+.39*t.low+.13*t.mid+.039*t.fine+.008*t.grit)))
    split=exp(-breaks*24)*sat(t.mid+.18)
    t.tone(.073*t.low+.044*t.mid+.027*t.fine+.042*t.grit+.037*grit)
    t.mix(.39*smooth(-.05,1.1,t.dirt)+.39*pits)
    if k=='brick':
        t.mix(.31*smooth(.23,1.13,t.low-.44*t.fine),'dc8a47')
        drag=t.noise(12,343)
        t.h+=.037*drag
        t.tone(.024*drag+.068*fleck)
    if k=='adobe':
        straw=smooth(1.15,1.54,t.noise(16,532))
        t.mix(.79*straw,'dec289')
        t.h+=straw*.074
    if k=='road_earth':
        d,_,c=t.cell(55)
        pebble=smooth(.37,.16,d+.055*t.grit+.052*t.fine+(1-c)*.29)*smooth(.19,.79,t.mid+.76*c-.38*t.low)
        t.mix(.67*pebble,'a18e77')
        t.tone(.29*(c-.7)*pebble)
        t.h+=.3*pebble
    t.h+=.109*t.mid+.047*t.fine+.051*t.grit+.026*grit-.146*pits
    t.tone(-.23*split*(.36+a))
    t.h-=.17*split
    t.r+=.064*t.grit


def wood(t):
    k,x,y,a=t.k,t.x,t.y,t.a
    plank=k=='old_planks'
    olive=k=='olive'
    char=k=='charred_wood'
    cedar=k=='cedar'
    # Grain runs along U. Slow drift bends the growth rings around knots.
    w=t.noise(5,25)
    rays=t.noise(12,134)
    long=t.noise(14,536)
    detail=t.noise(53,859)
    course=12*y+.009*t.mid+.003*t.grit
    index=np.floor(course).astype('i')%12
    board=t.rng.uniform(-1,1,12).astype('f')[index] if plank else 0.
    boundary=abs((course+.5)%1-.5)
    offset=.28*w+.22*t.low+.074*rays+.043*long+.019*t.fine
    if olive:offset+=.99*t.low+.13*t.mid
    elif cedar:offset*=.61
    offset+=.52*sin(TAU*(x+3*y+.11*w))+board*2
    knots=np.zeros_like(t.h)
    for _ in range(5 if plank else 3):
        u,v=t.rng.random(2).tolist()
        dx=sin(np.pi*(x-u))
        dy=sin(np.pi*(y-v+.006*w))
        radius=sqrt(14*dx*dx+61*dy*dy)
        offset+=.81*sin(TAU*(y-v))*exp(-radius*radius*.57)*13
        knots+=exp(-radius*radius*5.6)*(.72+.24*sin(38*radius+.15*t.fine))
    count=73 if plank else 28 if olive else 43 if cedar else 35
    phase=TAU*(count*y+offset)
    ring=smooth(.075,1.,sin(phase))**2
    pores=smooth(.8,1.62,-long+.31*detail+.24*rays)
    strength=.24 if k=='sycamore_fig' else .61 if olive else .42
    t.tone(.047*t.low+.035*w+.034*rays+.036*long+.027*detail+.014*t.grit)
    t.tone(.042*cos(phase+.8)+.11*board)
    t.mix(sat(strength*ring+.39*pores+knots))
    t.h+=.047*w+.031*rays+.031*long-.052*ring-.106*pores-.066*knots
    cracks=smooth(1.09,1.75,t.noise(9,172)+.23*t.mid)*smooth(-.14,.64,w)
    t.tone(-.16*cracks*(.28+a))
    t.h-=cracks*(.052+.131*a)
    if plank:
        join=smooth(.039,.003,boundary)
        t.tone(-.24*join+.055*pulse(boundary-.044,4100))
        t.h-=.39*join+.065*exp(-13*boundary)
    if char:
        c=abs(sin(TAU*(y*13+.39*w+.12*t.mid+.048*t.fine)))
        crack=smooth(.27,.026,c)+.8*cracks
        t.mix(.72*sat(crack),'0d0e10')
        t.h-=.21*crack
        t.tone(.074*smooth(.35,1.17,t.dirt))
    t.mix(.59*a*sat(.92+.36*t.dirt),'766d5b' if not char else '443e37')
    t.r+=.065*w+.058*long+.097*ring+.093*pores

FAMILIES=dict(wood=wood,stone=stone,earth=earth,marble=marble)


def cloth(t):
    k,x,y=t.k,t.x,t.y
    nx,ny={'wool_coarse':(120,104),'wool_fine':(164,148),'wool_worn':(166,128),
           'linen':(156,188),'linen_white':(178,196),'silk':(244,228),
           'goat_tent':(122,88),'cotton':(194,208)}[k]
    wool=k.startswith('wool') or k=='goat_tent'
    warp=.038*t.low+.026*t.mid+.012*t.fine
    # Identical ends for each even pair of warp and weft threads.
    u=x*nx+warp+.021*t.noise(5,39)
    v=y*ny+.041*t.noise(7)+.035*t.fine
    ix=np.floor(u).astype('i')
    iy=np.floor(v).astype('i')
    across=sat(cos(np.pi*(u-ix.astype('f')-.5)))
    along=sat(cos(np.pi*(v-iy.astype('f')-.5)))
    if k=='silk':
        over=((ix+iy*3)%4)!=0
    else:
        over=(ix+iy)%2==0
    weft=np.where(over,across,along)
    warp=np.where(over,along,across)
    tube=np.maximum(.12+.35*warp**.46,.87*weft**.51+.12*warp)
    # Fine helical plies are phase-locked to each thread.
    twist=sin(TAU*np.where(over,2*u+v,2*v-u))
    irregular=t.rng.uniform(-1,1,nx).astype('f')[ix%nx]
    irregular=np.where(over,irregular,t.rng.uniform(-1,1,ny).astype('f')[iy%ny])
    yarn=(.18 if wool else .095)*irregular
    t.mix(sat(.19+yarn+.061*t.mid+.065*over))
    t.tone(.029*t.low+.022*t.fine+.017*t.grit+.037*twist+.043*irregular)
    t.tone((tube-.82)*(.33 if wool else .28)-.142*(1.-weft)*(1.-warp))
    t.h+=.67*(tube-.75)+.053*twist+.038*t.fine+.037*irregular
    t.r+=.08*irregular-.074*(tube-.73)
    if k=='goat_tent':
        band=smooth(.6,.64,sin(TAU*(y*4+.005*t.mid)))
        t.mix(.28*band,'9d7345')
    if k=='wool_worn':
        thin=smooth(.12,1.,t.dirt+.16*t.low)
        t.mix(.58*thin,'ac966e')
        t.h-=thin*.24
    if wool:
        nap=smooth(.77,1.51,t.grit+.45*t.fine)
        t.tone(nap*.084)
        t.h+=.07*nap


def hide(t):
    x,y,k=t.x,t.y,t.k
    if k=='papyrus':
        # Two perpendicular beds of pith strips, with a few joins exposed.
        for u,n1,n2 in [(True,18,597),(False,506,10)]:
            reed=t.noise(n1,n2)
            v=(y if u else x)*19+.067*t.low+.022*t.mid
            edge=exp(-42*abs((v+.5)%1-.5))
            shade=t.rng.uniform(-.08,.084,19).astype('f')[np.floor(v).astype('i')%19]
            t.tone(shade+.048*reed-.098*edge)
            t.h+=.064*reed-.098*edge
        t.mix(.45*smooth(.3,.97,t.dirt))
    elif k=='parchment':
        follicles=smooth(.95,1.63,t.grit+.34*t.fine)*smooth(-.18,.42,t.mid)
        scrape=t.noise(71,6)
        t.tone(.034*t.low+.024*t.mid+.021*t.fine+.022*scrape-.089*follicles)
        t.mix(.46*smooth(-.11,1.22,t.dirt))
        t.h+=.036*scrape+.047*t.fine+.058*t.low-.096*follicles
    else:
        d,line,_=t.cell(151,96)
        ridge=smooth(.004,.19,line+.043*t.grit)
        crease=pulse(sin(TAU*(4*x+y+.28*t.low+.041*t.mid+.008*t.fine)),61)
        crease*=smooth(-.4,.62,t.mid+.3*t.low)
        t.tone(.041*t.low+.027*t.mid+.025*t.fine+.022*t.grit-.057*crease)
        t.mix(.3*smooth(.026,.89,t.dirt))
        t.tone((.093 if k=='sandal_leather' else .055)*(ridge-.66))
        t.h+=.036*t.low+.034*t.mid+.21*(ridge-.61)-.17*crease+.031*t.grit-.071*d
        t.r+=.12*(1.-ridge)+.084*t.mid


def metal(t):
    k,a=t.k,t.a
    draw=t.noise(12,806)
    grain=t.noise(968)
    ageing=t.dirt+.16*t.fine+.128*t.grit+.1*grain
    patina=k in ('verdigris','rust')
    t.tone(.022*t.fine+.013*t.grit+.032*t.low+.018*draw)
    t.r+=.058*draw+.046*t.mid+.021*t.grit
    t.h+=.036*t.low+.032*t.mid+.016*t.grit+.025*draw
    if k=='car_paint':
        flake=smooth(1.19,1.92,grain+.1*t.fine)
        t.mix(.46*flake)
        t.h+=.038*t.fine
        t.r+=.13*flake
        t.mix(.42*a*sat(.48+.4*t.low),'ca6446')
        return
    if patina:
        border=ageing+.98*a-.183
        cover=smooth(-.072,.067,border)
        crust=pulse(border-.082,37)
        t.mix(.95*cover)
        t.mix(.54*crust,'312618' if k=='rust' else '383c20')
        t.tone(cover*(.097*t.fine+.068*t.grit+.042*grain-.054*t.low))
        t.mix(cover*.53*smooth(.22,.72,t.dirt),'6a2c15' if k=='rust' else 'a3c2a4')
        t.h+=cover*(.179+.071*t.fine+.089*t.grit+.042*grain)+.064*crust
        t.r+=(.85-t.r)*cover
        t.m*=1-.98*cover
    else:
        mark=smooth(.22,1.12,ageing)*a
        change=.46 if k=='gold' else .94
        t.mix(mark*change)
        t.m*=1-.35*mark*change
        t.r+=.19*mark
        t.h+=.064*mark+.015*grain
        if k in ('iron','lead'):
            pits=smooth(.7,1.47,-t.grit+.32*t.mid)
            t.h-=.15*pits
            t.tone(-.071*pits)
            t.r+=.074*pits


def glass(t):
    k=t.k
    if k=='ancient_glass':
        d,_,tone=t.cell(33,47)
        dot=d-.14*tone
        rim=pulse(dot,670)*smooth(.18,.92,tone)
        bubble=smooth(.017,-.024,dot)
        t.mix(.74*rim+.29*bubble)
        t.tone(.045*t.low+.027*t.mid+.18*bubble)
        t.h+=.143*t.low+.051*t.mid+.094*rim-.167*bubble
        t.r+=.23*rim+.09*bubble+.037*t.mid
    else:
        t.h+=.016*t.low+.008*t.fine
        t.tone(.008*t.mid)
    t.r+=.22*t.a*sat(t.dirt)


def fibre(t):
    x,y=t.x,t.y
    if t.k=='straw':
        t.tone(.1*t.mid+.053*t.fine)
        for i,s in enumerate((1,-1,2,-3,5)):
            u=(22+6*i)*y+s*x+.095*t.low+.014*t.mid
            arc=abs((u+.5)%1-.5)
            line=smooth(.202,.177,arc)*smooth(-.27,.34,t.noise(7,26))
            t.mix(.92*line,'ebc679' if i%2 else 'b38240')
            t.tone(line*(.064*t.mid+.039*t.grit+.082*sin(TAU*5*u)-.129*arc))
            t.h+=(.185-arc*.68)*line
    else:
        # Three strands revolve within each cord; inner fibres countertwist.
        u=8*y+.044*t.low
        lane=abs((u+.5)%1-.5)
        v=17*x+8*y+.17*sin(TAU*u)+.038*t.mid
        strand=abs((v+.5)%1-.5)
        outer=sqrt(sat(1-4*lane**2))
        roll=sqrt(sat(1-4*strand**2))
        thread=sin(TAU*(117*x-182*y+.55*roll+.19*t.mid))
        t.tone(.201*(roll-.69)+.19*(outer-.84)+.058*thread+.043*t.fine)
        t.mix(.51*(1.-roll)+.46*(1.-outer))
        t.h+=.48*(outer-.77)+.29*(roll-.63)+.041*thread+.033*t.grit
    t.r+=.064*t.grit


def organic(t):
    k=t.k
    if k in ('bone','ivory'):
        ray=t.noise(13,229)
        stria=cos(TAU*(118*t.y+4*t.x+1.48*t.low+.21*t.mid))
        t.tone(.021*t.low+.024*ray+.018*stria)
        t.mix(.39*smooth(.29,1.3,t.dirt))
        t.h+=.046*ray+.019*stria+.059*t.low
        if k=='bone':
            pits=smooth(1.,1.93,t.grit+.59*t.fine)
            t.mix(.52*pits)
            t.h-=.28*pits
    elif k in ('oil','ink','wax'):
        flow=sin(TAU*(3*t.y+2*t.x+.244*t.low+.043*t.mid))
        t.mix((.22 if k=='wax' else .096)*sat(t.dirt+.41*flow))
        t.h+=.137*flow+.053*t.low
        if k=='wax':
            t.tone(.026*t.mid+.017*t.grit)
            t.h+=.072*t.fine
        t.r+=.035*t.dirt
    elif k=='bread':
        d,edge,hue=t.cell(7,8,.13)
        split=exp(-abs(edge+.021*t.grit)*34)*sat(.62+.56*t.mid)
        hole=smooth(1.02,1.55,t.fine+.39*t.grit)
        t.h+=.156*(.41-d)+.094*t.mid+.036*t.grit-.218*hole-.197*split
        t.mix(smooth(.06,.84,t.dirt+.32*hue)*.83)
        t.mix(.77*split,'edc785')
        t.tone(.059*t.mid+.04*t.fine+.037*t.grit-.119*hole)
    elif k=='ash':
        cinder=smooth(.42,1.24,t.fine+.46*t.mid+.47*t.grit)
        t.mix(.82*cinder)
        t.tone(.094*t.low+.059*t.mid+.076*t.grit)
        t.h+=.109*t.mid+.064*t.fine+.066*t.grit+.16*cinder
    else:
        d,edge,hue=t.cell(12,24,.098)
        ash=smooth(.38,1.24,t.mid+.61*t.fine)
        split=smooth(.15,.02,edge+.035*t.grit)
        t.mix(.63*ash,'908d83')
        t.tone(.12*(hue-.5)-.087*split+.031*t.grit)
        t.h+=.17*(hue-.5)+.056*t.mid-.254*split+.031*t.grit
        t.r+=.17*hue


def road(t):
    d,_,tone=t.cell(224)
    bits=smooth(.34,.228,d+.066*t.grit)*tone
    fissure=smooth(.28,.62,t.mid+.23*t.fine)*exp(-45*abs(sin(
        TAU*(2*t.x+t.y+.147*t.low+.031*t.mid+.008*t.fine))))
    dust=t.noise(864)
    t.tone(.036*t.low+.042*t.mid+.037*t.fine+.042*t.grit+.061*dust)
    t.mix(.66*bits)
    t.tone(-.18*fissure)
    t.h+=.1*t.mid+.053*t.grit+.047*dust+.166*bits-.31*fissure
    t.r+=.067*dust


FAMILIES.update(cloth=cloth,hide=hide,metal=metal,glass=glass,fibre=fibre,
                organic=organic,road=road)
