from chase import *
GOLD=V([.857,.442,.119]);SILVER=V([.67,.627,.561]);COPPER=V([.266,.126,.073])
def effigy(d,cx,cy,r,senior):
    def p(a):return [(cx+x*r,cy+y*r) for x,y in a]
    def stroke(a,w=.054,h=1.):d.pen(p(a),r*w,h)
    def blob(x,y,a,b,h,add=False):d.ellipse(cx+x*r,cy+y*r,a*r,b*r,h,add)
    def arc(x,y,a,b,lo,hi,w,h):d.arc(cx+x*r,cy+y*r,r*a,r*b,lo,hi,w*r,h)
    blob(0,.02,.879,.999,.67)
    blob(0,-.95,.37,.641,.437)
    for j in [-1,1]:
        blob(.78*j,.14,.274,.48,.691)
        blob(.86*j,-.238,.173,.184,.73)
        for i in range(5):
            a=.09*i
            stroke([(.732*j,.37-a),(.91*j,.201-a),(1.03*j,.243-a)],.033,.926)
        stroke([(.096*j,.318),(.293*j,.409),(.487*j,.356),(.657*j,.214)],.069,.875)
        arc(.356*j,.141,.134,.126,0,2*pi,.043,.908)
        blob(.361*j,.162,.061,.072,.884)
        stroke([(.474*j,-.247),(.624*j,-.308),(.756*j,-.487)],.049,.561)
    stroke([(-.912,.421),(-.642,.711),(-.238,.877),(.129,.903),(.592,.759),(.903,.466)],.12,1.088)
    stroke([(-.802,.466),(-.549,.655),(0,.792),(.516,.666),(.815,.411)],.034,1.15)
    stroke([(0,.438),(.003,-.22),(-.024,-.308)],.107,1.227)
    stroke([(-.126,-.297),(.129,-.301)],.049,1.076)
    stroke([(-.17,-.572),(.017,-.537),(.183,-.588)],.039,.856)
    # Crown with three bosses and a cross.
    stroke([(0,.911),(0,1.342)],.047,.961)
    stroke([(-.211,1.121),(.211,1.121)],.048,.937)
    for i in [-.183,0,.183]:blob(i,1.128,.069,.076,1.042)
    if senior:
        for j in [-1,1]:
            for i in range(4):
                stroke([(.067*j,-.333-i*.064),(.326*j,-.412-i*.083),(.706*j,-.543-i*.083),
                        (1.13*j,-.566-i*.053)],.058,1.145-i*.128)
        for j in range(-8,9):
            u=j*.063
            stroke([(u*.814,-.712-.11*abs(u)),(u,-1.14),(u*1.079,-1.67),(u*1.61,-2.619+abs(u)*.79)],
                   .031 if j else .061,1.112-abs(u)*.358)
        blob(.0,-1.523,.449,.943,.693)
    else:
        for j in range(-5,6):
            u=j*.117
            stroke([(u,-.59+.15*abs(j)/5),(u*.761,-.914),(u*.423,-1.078)],.042,.653)
        stroke([(-.818,-1.409),(.426,-1.329),(.93,-.941)],.129,.772)
    for j in [-1,1]:
        for i in range(5):
            stroke([(j*.635,-1.164-.129*i),(j*.909,-1.312-.128*i),(j*1.54,-2.11-.083*i)],.044,.827)
        arc(.797*j,-1.293,.179,.211,0,2*pi,.061,.991)

def solidus(d,back):
    if not back:
        effigy(d,-.283,.193,.361,True)
        effigy(d,.416,.129,.31,False)
        d.pen([(-.025,.512),(-.025,.732)],.024,.844)
        d.pen([(-.102,.623),(.064,.623)],.023,.844)
        # Only the peripheral die beads are preserved on this side.
        for t in lin(-.41,3.72,51):d.ellipse(.888*cos(t),.888*sin(t),.021,.024,.41)
    else:
        for i in range(4):
            w=.159+i*.093
            d.pen([(-w,.088-.121*i),(w,.088-.121*i)],.046,.974)
        for line in [[(0,.086),(0,.654)],[(-.171,.467),(.172,.467)],
                     [(-.084,.663),(.086,.663)],[(-.174,.399),(-.176,.528)],[(.177,.395),(.177,.519)]]:
            d.pen(line,.038,1.12)
        legend(d,'VICTORIA',[0,0],.812,3.69,1.982,.121,.0198)
        legend(d,'AV',[0,0],.813,1.159,.866,.128,.021)
        script(d,'CONOB',[0,-.541],.124,.179,.021,.771)
        d.pen([(-.13,-.405),(.13,-.401)],.009,-.36)
        d.pen([(0,-.469),(0,-.351)],.009,-.32)
def denarius(d,back):
    if back:
        # Oars, deck, raised stern and the forward ram of the galley.
        d.pen([(-.741,.289),(-.606,-.051),(-.461,-.19),(.337,-.186),(.784,-.112)],.049,.762)
        d.pen([(-.661,.092),(.539,.088),(.65,-.114)],.028,.909)
        d.pen([(-.527,-.042),(.502,-.061)],.026,.844)
        for x in lin(-.541,.471,14):
            d.pen([(x,.079),(x-.095,-.363)],.016,1.017)
        d.pen([(-.477,.104),(-.499,.383),(-.374,.354)],.024,.742)
        d.pen([(.387,.116),(.442,.31),(.509,.212)],.021,.731)
        return
    for j in (-1,1):
        x=.541*j
        d.pen([(x,-.554),(x,.607)],.024,.823)
        for y in lin(-.519,-.046,8):d.ellipse(x,y,.037,.033,.932)
        for y in [.121,.302,.486]:
            d.arc(x,y,.098,.077,0,2*pi,.03,1.02)
        d.pen([(x-.096,.62),(x+.091,.619)],.026,.911)
        d.pen([(x-.117,.019),(x,.003),(x+.104,.024)],.033,1.01)
    d.pen([(0,-.609),(0,.09)],.028,.866)
    for y in lin(-.546,-.113,7):d.ellipse(0,y,.034,.041,.916)
    for j in range(6):
        d.pen([(.014,.112),(-.137+j*.052,.394),(-.171+j*.084,.734)],.022,.82)
    for i in range(3):
        d.pen([(-.422,.096+i*.048),(-.073,.023+i*.043),(.247,.086+i*.036),(.321,.042)],.024,.927)
    d.ellipse(.017,.088,.148,.094,1.012)
    d.pen([(.293,.132),(.375,.062),(.351,.025)],.018,.826)
    script(d,'LEG',[-.293,-.53],.242,.162,.029,.948)
    script(d,'III',[.268,-.55],.225,.116,.025,.878)
    for t in lin(0,2*pi,69):d.ellipse(.833*cos(t),.833*sin(t),.021,.021,.642)
def mite(d,back):
    if back:
        d.arc(0,.148,.524,.33,0,pi,.091,.711)
        for x in [-.523,.523]:d.pen([(x,.129),(x*.721,.159)],.066,.759)
        d.pen([(0,.59),(0,-.507)],.071,.981)
        d.pen([(-.33,-.336),(.294,-.336)],.076,.881)
        d.arc(0,-.549,.107,.107,0,2*pi,.037,.721)
    else:
        for a in lin(0,2*pi,8)[:-1]:
            d.pen([(.147*cos(a),.147*sin(a)),(.677*cos(a+.011),.677*sin(a+.011))],.047,.968)
        d.arc(0,0,.702,.702,0,2*pi,.055,.795)
        d.ellipse(0,0,.138,.139,1.13)
        for j in range(5):
            t=j*.787+.41
            d.ellipse(.328*cos(t),.328*sin(t),.059,.066,.489)

def money(s):
    variant=s.idx-3
    tool=[solidus,denarius,mite][variant]
    color=[GOLD,SILVER,COPPER][variant]
    material=EDGE if variant<2 else METAL
    R=s.mm[0]/2;th=s.mm[2]
    n=[425,373,312][variant]
    a,b=np.meshgrid(lin(-1,1,n),lin(-1,1,n))
    u=a*np.sqrt(1-.5*b*b);v=b*np.sqrt(1-.5*a*a)
    t=np.arctan2(v,u);r=np.hypot(u,v)
    # Irregular blank, shared seam. The two dies have different centres.
    warp=1+(sin(5*t+1)*.012+cos(3*t+.1)*.019+.009*cos(11*t)+.004*sin(19*t))*(1+.61*variant)*r**2
    x=u*warp;y=v*warp
    def boundary(p):
        return np.vstack([p[0,:-1],p[:-1,-1],p[-1,:0:-1],p[:0:-1,0],p[0,:1]])
    edges=[]
    for back in (0,1):
        die=Die(-1.2,1.2,-1.2,1.2,1280)
        tool(die,back)
        s.letters+=die.letters
        dx=[-.039,.085,-.099][variant];dy=[.038,-.021,.088][variant]
        i=x*(1-2*back)-dx*(1-.47*back);j=y-dy*(1+.24*back)
        strikes=die(i,j)
        rr=np.hypot(i,j)
        pat=toolmarks(x,y,.012,313+back)
        rough=toolmarks(x,y,.0036,48+back)
        edge=np.exp(-((rr-.925)/.024)**2)
        wear=clip(.916+.241*pat+.133*rough-.108*variant)
        relief=(strikes+.351*edge)*wear
        ze=.041*pat+.016*rough+.023*sin(6*x+2*y)+.011*cos(13*y+2*x)
        z=th*(.5+(1-2*back)*(.413+.332*relief+.55*ze-.143*clip((r-.964)*28)))
        c=color*(.87+.16*pat+.105*rough+.169*strikes)[...,None]
        if variant==2:c=col(c,[.067,.281,.196],clip(.245*rough+.513*pat+.062-.421*strikes))
        p=xyz(R*x,R*y,z)
        edges.append(boundary(p))
        zslice=slice(None,None,-1 if back else 1)
        s.grid(material,p[zslice],R*x[zslice],R*y[zslice],c[zslice])
    span=lin(0,1,8)[:,None,None]
    wall=edges[1]*(1-span)+edges[0]*span
    wall[...,:2]*=1+.008*sin(pi*span)
    s.grid(METAL,wall,lin(0,2*pi*R,len(edges[0])-1)[None,:],th*span[...,0],color*.654)
