from mesh import *
lights=[]

def pieces(a,b,size,jitter=.32):
    n=max(1,int(round((b-a)/size+R(-.42,.42))))
    w=R(1-jitter,1+jitter,n)
    cuts=np.r_[a,a+np.cumsum(w)*(b-a)/sum(w)]
    return zip((cuts[:-1]+cuts[1:])*.5,np.diff(cuts))

def stone():
    x=R(-.075,.075)
    return V([.91+x,.9,.88-x])*R(.67,1.06)

def wall(name,a,b,y,z0,z1,depth=.46,side=False,row=.315,cap=False):
    def place(x,z):
        return (y,x,z) if side else (x,y,z)
    turn=pi/2 if side else 0
    sill=z0-.074 if z0<=0 else z0+.009
    block(name,'Mortar',place((a+b)/2,(z1+sill-.01)/2),(b-a-.084,depth-.082,z1-sill-.01),(.54,.52,.48),turn,.007,0)
    for z,h in pieces(z0,z1,row,.24):
        for x,w in pieces(a,b,.4+1.1*h):
            hue=stone()*min(1,.63+max(0,z-.1)*.56)
            block(name,'Lime',place(x,z),(w-.008,depth+R(-.014,.029),h-.009),hue,turn,R(.014,.034),.91,0)
    if cap:
        for x,w in pieces(a,b,1.12):
            block(name,'Paving',place(x,z1+.066),(w-.008,depth+.09,.134),stone(),turn,.019,.78,2)

def pave(name,a,b,l,r,z=0,sz=.82):
    block(name,'Mortar',((a+b)*.5,(l+r)*.5,z-.145),(b-a,r-l,.25),(.35,.32,.3),0,.003,0)
    for y,d in pieces(l,r,sz*.68,.27):
        for x,w in pieces(a,b,sz,.44):
            color=stone()*R(.64,.97) if z<1 else V([1,.96,.92])*R(.85,1.)
            block(name,'Paving',(x,y,z-.045+R(-.004,.004)),(w-.006,d-.006,.09),color,R(-.009,.009),
                  R(.009,.021),.92 if z<1 else .5,0)

def planks(name,x,y,z,w,h,side=0,shade=1,bolts=True):
    m=spin(side)
    def at(a,b,c):
        return m@V([a,b,c])+[x,y,z]
    for a,s in pieces(-w/2,w/2,.155,.18):
        block(name,'Timber',at(a,0,h/2),(s-.002,.065,h-R(.003,.011)),R(.36,.72)*shade,side,.004,.57,1)
    for t in (.16,.8):
        block(name,'Timber',at(0,-.05,h*t),(w-.015,.048,.1),.74*shade,side,.006,.44,2)
        if bolts:
            for u in [-.41,-.31,.31,.41]:
                pole(name,'Iron',at(w*u,-.073,h*t),at(w*u,-.088,h*t),.015,.23,8,.011)
    if bolts:
        center=at(w*.28,-.093,h*.46)
        pole(name,'Bronze',at(w*.28,-.032,h*.49),at(w*.28,-.096,h*.49),.02,(.63,.49,.26),12)
        tube(name,'Bronze',[center+m@[.054*cos(t),0,.054*sin(t)] for t in np.linspace(0,2*pi,24)],.007,(.53,.37,.16),7)

def oil(part,x,y,z,angle=0,power=1):
    def at(u,v,h):
        return spin(angle)@[u,v,h]+[x,y,z]
    clay=(.68,.38,.216)
    lathe(part,'Terracotta',(x,y,z),[(.001,0),(.033,0),(.056,.018),(.059,.031),(.054,.042),(.033,.05),(.034,.055),(.029,.057),(.026,.056),(.025,.042),(.029,.02)],clay,36,rough=.014)
    lathe(part,'Terracotta',at(0,-.056,0),[(.006,.01),(.023,.029),(.026,.039),(.02,.046),(.01,.043),(.01,.03)],clay,22,spin(angle),.015,stretch=(1,1.46))
    lathe(part,'Water',(x,y,z+.046),[(.026,0),(.0001,0)],(.039,.015,.009))
    base=at(0,-.074,.048)
    pole(part,'Carbon',at(0,-.058,.04),base,.0055,.071)
    lathe(part,'WickLight',base,[(.002,0),(.008,.008),(.0082,.015),(.004,.029),(.00025,.046)],1,12,frame((.126,.01,1)))
    lights.append(dict(part=part,xyz=(base+[0,0,.043]).round(5).tolist(),power=power))

def standard(x,y,z,angle,h,name):
    lathe(name,'Chalk',(x,y,z),[(.001,0),(.177,0),(.179,.07),(.134,.09),(.091,.13),
          (.078,.19),(.059,h-.16),(.068,h-.139),(.085,h-.133),(.087,h-.088),(.153,h-.063),
          (.162,h-.012),(.148,h),(.001,h)],.79,24,rough=.009)
    oil(name,x,y,z+h,angle,1.05)

def urn(name,pos,h,mat='Terracotta',tint=(.77,.335,.175),water=False):
    profile=[(.001,0),(.245,0),(.261,.038),(.261,.084),(.303,.128),(.369,.25),
             (.421,.53),(.425,.638),(.403,.755),(.363,.821),(.289,.892),(.277,.938),
             (.294,.949),(.305,.972),(.302,.994),(.271,1),(.248,.986),(.241,.943),(.266,.861),(.328,.77),(.362,.638),(.001,.111)]
    lathe(name,mat,pos,V(profile)*h,tint,56,rough=.008)
    for a in [0,pi]:
        tube(name,mat,[V(pos)+h*spin(a)@[.37+.102*cos(t),0,.712+.178*sin(t)] for t in np.linspace(-1.48,1.883,16)],.032*h,tint,9)
    for z,r in [(.194,.344),(.228,.363),(.816,.37),(.841,.349)]:
        lathe(name,mat,pos,V([(r-.004,z-.014),(r+.002,z),(r-.006,z+.008)])*h,V(tint)*.69,52,rough=.004)
    if water:
        lathe(name,'Water',V(pos)+[0,0,.92*h],[(.261*h,0),(.00001,0)],(.081,.142,.13),48)


def face(name,mat,origin,u,v,col=1,repeat=(1,1)):
    p=V(origin)+np.array([[0,0],[1,0],[0,1],[1,1]])@V([u,v])
    add(name,mat,p,grid(2,2),V([[0,1],[1,1],[0,0],[1,0]])*repeat,col)

def bedrock(name,x,y,z,a,b,h,col=.87,mat='Tuff',k=.056):
    block(name,mat,(x,y,z),(a,b,h),col,0,k,.98,3)

def slab(name,x,y,z,w,d,h,mat='Stucco',col=.88,angle=0,b=.014):
    block(name,mat,(x,y,z+h/2),(w,d,h),col,angle,b,.46)

def section(name,a,b,c,height,holes=(),side=False,d=.39,mat='Stucco',col=.91,z0=0):
    def panel(x,y,z,w):
        if y-x<.001 or w-z<.001:return
        u,v=(c,(x+y)/2) if side else ((x+y)/2,c)
        slab(name,u,v,z,y-x,d,w-z,mat,col,side*pi/2)
    for l,r,lo,hi in holes:
        panel(a,l,z0,height)
        panel(l,r,z0,lo)
        panel(l,r,hi,height)
        a=r
    panel(a,b,z0,height)

def column(name,x,y,r,h,z=0,tint=.99,fluted=False):
    slab(name,x,y,z,2.73*r,2.73*r,.39*r,'Paving',.99)
    ring=[(.01,.32),(1.24,.37),(1.29,.52),(1.24,.62),(1.07,.67),(.99,.85),(1.1,.91),(1.11,1.04),(1,1.09)]
    top=[(.84,1.3),(.93,1.25),(.96,1.16),(.9,1.05),(.92,.93),(1.07,.66),(1.24,.54),(1.28,.41),(1.22,.36),(.1,.36)]
    for prof,base in [(ring,z),(top,z+h)]:
        lathe(name,'Chalk',(x,y,base),[(a*r,b*r*(-1 if base>z else 1)) for a,b in prof],1,40)
    lathe(name,'Chalk',(x,y,z),[(.975*r,1.05*r),(.996*r,h*.29),(.94*r,h*.59),(.824*r,h-1.28*r)],
          tint,72 if fluted else 36,rough=.002,flute=.043 if fluted else 0)
    slab(name,x,y,z+h-.42*r,2.76*r,2.76*r,.42*r,'Chalk',1)
    if fluted:
        for a in np.arange(14)*pi/7:
            m=spin(a)
            lathe(name,'Chalk',m@[1.003*r,0,h-.786*r]+[x,y,z],V([(.085,-.26),(.206,-.06),(.157,.14),(.012,.25)])*r,.95,8,m)

def arch(name,x,y,h,r,d,t=.29,angle=0,mat='Paving',col=.98,k=19,fill=False):
    # Voussoirs and optional spandrel. Local extruded axis +Y.
    rot=spin(angle)
    for i in range(k):
        a,b=i*pi/k+.001,(i+1)*pi/k-.001
        e=R(-.006,.006)
        prof=[(r*cos(a),r*sin(a)),((r+t)*cos(a),(r+t)*sin(a)),((r+t)*cos(b),(r+t)*sin(b)),(r*cos(b),r*sin(b))]
        def solid(outline,depth,tint):
            p=np.array([[u,j,v] for j in (-depth,depth) for u,v in outline])
            for ids in ([0,1,3,2],[5,4,6,7],[4,0,7,3],[1,5,2,6],[4,5,0,1],[3,2,7,6]):
                q=p[ids]
                uv=q[:,[0,2]] if ids[0] in [0,5] else np.array([[0,0],[2*depth,0],[0,t],[2*depth,t]])
                add(name,mat,q,grid(2,2),uv,tint,rot=rot,pos=[x,y,h])
        solid(prof,d/2+e,V(col)*R(.74,1.02))
        if fill:
            solid([prof[1],(prof[1][0],r+t+.12),(prof[2][0],r+t+.12),prof[2]],d/2-.033,col)

def terrain(x,y,z,w,d,col=1,loose=0):
    slab('Ground',x,y,z-.29,w,d,.29,'Road',col)
    for i in range(loose):
        a,b=R(x-w*.47,x+w*.47),R(y-d*.47,y+d*.47)
        s=R(.028,.104)
        block('Scree','Lime',(a,b,z),(s*1.38,s,s*R(.45,.85)),stone(),R(-3,3),s*.27,.98)


def ceiling(name,x1,x2,y1,y2,z,side=False):
    slab(name,(x1+x2)/2,(y1+y2)/2,z,x2-x1,y2-y1,.26,'Stucco')
    if side:
        for y in np.arange(y1+.32,y2,.68):
            slab(name,(x1+x2)/2,y,z-.176,x2-x1+.097,.139,.19,'Timber',.73)
    else:
        for x in np.arange(x1+.32,x2,.68):
            slab(name,x,(y1+y2)/2,z-.176,y2-y1+.097,.139,.19,'Timber',.73,pi/2)
def table(name,x,y,z,w,d,h):
    for i in (-1,1):
        for j in (-1,1):
            lathe(name,'Timber',(x+i*w*.407,y+j*d*.34,z),[(.042,0),(.054,.031),(.043,.069),(.029,.108),(.041,h*.64),(.056,h*.67),(.049,h*.71),(.048,h-.06)],.65,12)
    slab(name,x,y,z+h-.083,w,d,.083,'Timber',.74)
    for j in (-1,1):slab(name,x,y+j*d*.34,z+h-.151,w*.85,.059,.087,'Timber',.47)
def scroll(name,x,y,z,a=0,w=.37):
    m=spin(a)
    for i in range(2):
        p=m@[-w*.5,0,.035+i*.034]+[x,y,z]
        p2=m@[w*.5,0,.035+i*.034]+[x,y,z]
        pole(name,'Wool',p,p2,.032,[.827,.745,.52],20)
        for j in (-1,1):
            t=[x,y,z+.035+i*.034]
            pole(name,'Timber',m@[j*w*.305,0,0]+t,m@[j*(w*.305+.014),0,0]+t,.033,.42,16)
