from shapes import *
from handwork import *

def lampstand(s):
    s.pot([(0,66),(23,66),(26,77),(19,86),(17,93),(30,107),(23,118),(14,129),(10,183),(10,1037),(14,1128),(19,1152),
          (25,1163),(21,1178),(28,1192),(33,1206),(29,1221),(22,1239),(42,1258),(74,1276),(78,1291),(76,1295),
          (67,1294),(61,1281),(0,1271)],patina,METAL,n=64,l=19,wear=.081)
    for j in range(3):
        a=2*pi*j/3
        d=V([cos(a),sin(a),0])
        s.cord([81*Z+6*d,92*Z+48*d,75*Z+83*d,41*Z+94*d,21*Z+117*d,15*Z+144*d],[16,15,12,10,10,7],patina,METAL,17,6)
        s.cord([114*d+17*Z,142*d+10*Z],[15,9],brass*.69,METAL,16,6,.396)
    for z,r in [(151,14),(1141,20),(1266,56)]:
        s.ring([0,0,z],r,3.76,brass*.65,METAL,n=46,l=9)

def tongs(s):
    for sign in [-1,1]:
        pts=V([[144,0,0],[198,34*sign,0],[228,34*sign,0],[247,21*sign,0],[591,sign*25,0],[763,21*sign,0],[813,14*sign,0],[830,10*sign,0]])
        s.cord(pts,[9,7,8,7.42,5.6,5,11,6],steel,IRON,14,7,1.35)
        for j in [301,536]:
            s.ball([j,sign*23,0],[19,11,13],steel*.711,IRON,15,6)
    s.cord([[0,0,0],[18,0,0],[64,0,0],[87,0,0],[121,0,0],[148,0,0]],[16,14,9,21,17,14],walnut,POLISH,22,8)
    s.cord([[142,0,-17],[142,0,17]],8,brass,METAL)

def furniture(s):
    stool=s.idx==21
    w,d,h=(415,405,395) if stool else (630,310,450)
    splay=[11,-13,6,18,-5][s.variant]
    rung=[.441,.307,.513,.416,.264][s.variant]*h if stool else 169
    w2=w*.5;d2=d*.5
    for a in [-1,1]:
        for b in [-1,1]:
            x=a*(w2-30);y=b*(d2-28)
            if stool:
                s.cord([[x+a*splay,y+b*splay,0],[x+a*splay,y+b*splay,19],[x,y,h*.56],[x,y,h-14]],[19,18,13,15],wood,WOOD,14,5)
            else:
                s.box([x,y,h/2-16],[44,42,h-32],wood,WOOD)
                s.box([x,y,15],[46,46,27],walnut,WOOD)
                if not s.far:
                    for z in (h-84,h*.371):s.ball([x+a*22,y,z],[4,7,7],walnut,POLISH,n=9)
        for j in [0,1]:
            axis=X if not j else Y
            normal=Y if not j else X
            p=(w2-30 if not j else d2-28)*axis
            o=normal*a*(d2-28 if not j else w2-30)
            if stool or j:
                s.cord([o-p+Z*rung,o+p+Z*rung],12 if stool else 18,oak,WOOD,11,4)
            if stool:
                s.cord([o-p+Z*378,o+Z*(371-7*s.variant),o+p+Z*378],15.,oak,POLISH)
            else:
                s.box(o+Z*(h-64),[2*np.linalg.norm(p),28,61],wood,WOOD,axes=rot(j*pi*.5))
    if not stool:
        s.box([0,0,169],[w-62,31,38],oak,WOOD)
        for j in range(3):
            s.box([0,(j-1)*79,h-18],[w-71,78.73,32.],oak*s.r.uniform(.81,1.12),POLISH)
        for a in [-1,1]:
            s.box([a*(w2-17),0,h-18],[36,d,36],wood,WOOD)
            s.box([0,a*(d2-18),h-18],[w-68,37,36],wood,WOOD)
        if not s.far:
            for j in range(int(9+31*s.age)):
                x,y=s.r.uniform([-245,-107],[222,108])
                e=s.r.uniform(12,55)
                s.cord([[x,y,h-1.89],[x+.79*e,y-4,h-1.87],[x+e,y+1,h-1.88]],[.06,.519,.08],wood*.71,WOOD,4,3)
    else:
        m=s.res(21+s.variant,10)
        for direct in [0,1]:
            for j in range(m):
                a,b=np.meshgrid(lin(-1,1,2*m),[-.49,.49])
                v=2*(j+.5+b)/m-1.
                z=391-(15+4*s.variant)*(2-a*a-v*v)-17*a*a*v*v+4.1*cos(m*.5*pi*(a+1)+pi*(j+direct))
                x=(v if direct else a)*(w2-29);y=(a if direct else v)*(d2-27)
                s.grid(REED,xyz(x,y,z),x,y,fiber*s.r.uniform(.57,1.12))

def saw(s):
    s.cord([[0,-54,0],[13,-45,0],[43,-16,0],[86,2,0],[115,3,0]],[6,13,15,19,12],oak,POLISH,19,7,.53)
    s.cord([[9,-47,0],[27,-27,0],[63,-8,0]],[14.23,15.01,16.75],wood,POLISH,13,5,.543)
    n=s.res(86,22)
    p=lin(0,1,n)
    x=102+278*p
    d=20.5*(1-p**4)
    for z in (1.31,-1.31):
        u,v=np.meshgrid(x,[-1,1])
        y=6+v*(d+.13)
        y[0,1::2]-=3.15
        s.grid(METAL,xyz(u,y,z),u,y,brass*.693)
    for a in (-1,1):
        u,v=np.meshgrid(x,[-1.34,1.34])
        y=6+a*(d+.12)
        if a==-1:y[1::2]-=3.15
        s.grid(METAL,xyz(u,y,v),u,v,patina)
    for x in (93,105):s.cord([[x,3,-10],[x,3,10]],3,brass,METAL,10,4)

def scale(s):
    s.cord([[-86,0,126],[0,0,128],[86,0,126]],[1.41,2.07,1.41],brass,METAL,11,6)
    s.cord([[0,0,2],[0,0,122],[0,0,174]],[3.08,2.68,2.14],patina,METAL)
    s.ball([0,-2,128],[4,3,4],brass,EDGE,14,6)
    s.box([0,0,2],[25,23,3],brass,METAL)
    for x in [-81,81]:
        s.pot([(0,0),(8,.56),(18,2.193),(25,6),(25,7.68),(19,4.96),(12,3.291),(0,2)],brass,METAL,n=51,l=16,o=[x,0,34])
        for j in range(3):
            a=j*2*pi/3
            s.cord([[x+24*cos(a),24*sin(a),41],[x,0,126]],.79,wood,LINEN,6,4)
        s.ring([x,0,126],2.67,.94,brass,METAL,n=17,l=8,axes=V([X,Z,-Y]))
    s.ring([0,0,164],8,1.46,patina,METAL,n=22,l=11,axes=V([X,Z,-Y]))

def staff(s):
    a=lin(0,1,s.res(36,13))
    p=xyz(a*1050,3*sin(5*a+s.phase[1]),2*cos(8*a))
    r=12+1.39*sin(17*a)+3*clip(1-6*a)
    s.cord(p,r,oak,WOOD,18,7)
    s.cord([[0,p[0,1],2],[17,0,1],[87,0,0],[163,0,0]],[14,17,15.,14],wood,POLISH,15,7)
    s.cord([[1007,p[-1,1],0],[1047,p[-1,1],0]],[14,15],steel,IRON)
    for j in range(6):
        s.ring([160+5*j,0,0],14.27,2.67,fiber,REED,n=29,l=9,axes=V([Y,Z,X]))
    if not s.far:
        for j in range(11):
            x=s.r.uniform(260,975)
            s.ball([x,-7,3],[10,6.6,7],wood,WOOD,n=8,noise=.17)

def sandal(s):
    # Profile around a gently curved last, with a plait running along the edge.
    def outline(a):
        x=144*np.sign(cos(a))*abs(cos(a))**.833;y=43*np.sign(sin(a))*abs(sin(a))**.723*(1+.112*cos(a)-.23*np.exp(-((cos(a)+.23)/.317)**2))+.058*x
        return xyz(x,y,1.4+6*cos(a)**8)
    a=lin(0,pi*2,s.res(88,24));o=outline(a)
    ss,u=np.meshgrid([.0001,.21,.61,.94,1.],a)
    p=o[:,None,:]*ss[...,None];p[...,2]+=4.
    s.grid(REED,p,p[...,0],p[...,1],fiber)
    s.grid(HIDE,p-4*Z,p[...,0],p[...,1],leather)
    s.cord(o+Z*1.26,3.81,rust,REED,10,5,cap=False)
    s.cord(o*.939+Z*3.61,2.07,sand,REED,7,4,cap=False)
    s.cord([[79,6,5],[73,5,34]],4.2,oak,HIDE)
    for side in (-1,1):
        t=lin(0,1,s.res(24,7))
        p=xyz(-74+147*t,5*t+side*(32+9.43*sin(pi*t))*cos(1.56*t),6+28*t+23*sin(.946*pi*t)**.79)
        s.cord(p,7.63-2*t,leather,HIDE,12,5,.438)
        q=xyz(-74-52*sin(pi*t),32*side*cos(pi*.5*t),7+24*np.sin(pi*.5*t))
        s.cord(q,5.47,leather,HIDE,9,4,.48)
    if not s.far:
        for a in np.linspace(0,2*pi,87,endpoint=False):
            p=outline(a)
            s.cord([p*1.02,p*1.003+5.161*Z,p*.938+6*Z],1.08,ivory,REED,4,3)
        for x in range(-113,114,9):
            l=39*np.sqrt(1-(x/147)**2)*(1+.23*x/144)
            s.cord([[x,x*.12-.94*l,6],[x+3,x*.12,6],[x,x*.12+.94*l,6]],1.12,earth,REED,5,3)

def horn(s):
    s.pot([(4,0),(13,0),(13,5),(9,13),(8,21),(10,26),(6,26),(4,0)],brass,METAL,n=44,l=13,o=[-23,0,0],axes=V([Y,Z,X]))
    s.ring([-17,0,0],12.2,1.51,brass,EDGE,n=23,l=9,axes=V([Y,Z,X]))
    u=lin(0,1,s.res(92,26));a=lin(0,2*pi,s.res(44,16))
    x=570*(1-(1-u)**1.45);z=9*u+155*u**7
    center=xyz(x,0,z);t=unit(np.gradient(center,axis=0));n=np.cross(t,Y)
    d=np.r_[0,np.linalg.norm(np.diff(center,axis=0),axis=1).cumsum()]
    r=8+15*u**.53+8*u**4+.81*sin(134*u)+.45*cos(372*u)
    for side in (0,1):
        rr=r-side*3.47
        p=center[:,None,:]+rr[:,None,None]*(cos(a)[None,:,None]*Y+sin(a)[None,:,None]*n[:,None,:])
        tint=col(ivory,walnut,clip(.44+.31*sin(u*8)+.11*cos(121*u)+.08*sin(205*u)) if not side else .81)
        s.grid(BONE,p,a[None,:]*29,d[:,None],tint[:,None,:] if not side else tint)
    for j in (0,-1):
        s.ring(center[j],r[j]-1.62,1.9,ivory,BONE,axes=V([Y,n[j],t[j]]))

def incense(s):
    s.box([184,0,4],[139,81,7],patina,METAL)
    for a in [-1,1]:
        s.box([184,39*a,17],[139,4,31],patina,METAL)
        s.cord([[114,a*39,32],[253,a*39,32]],2.48,brass,METAL)
    s.box([117,0,17],[6,81,32],patina,METAL)
    s.cord([[1,0,19],[14,0,19],[28,0,19],[105,0,19],[117,0,19]],[15,16,8,9.1,13],patina,METAL,16,7)
    for x in (14,89,99):
        s.ring([x,0,19],12.18,3.258,brass,METAL,n=27,l=10,axes=V([Y,Z,X]))
    for j in range(s.res(24,6)):
        s.ball([s.r.uniform(139,217),s.r.uniform(-23,23),12],s.r.uniform(3,9,3),earth,CHAR,n=9,l=5,noise=.132)

def sword(s):
    s.cord([[133,0,0],[166,0,0],[409,0,0],[471,0,0],[494,0,0]],[26,25,19,12,3],leather,HIDE,22,7,.392)
    for x,r in ((133,26),(149,26),(421,19),(472,12)):
        s.cord([[x-4,0,0],[x+4,0,0]],r+1.31,brass,METAL,19,6,.421)
    for y in (-1,1):
        s.cord([[127,y*24,0],[168,y*25,0],[402,y*19,0],[468,y*11,0],[493,0,0]],2.262,patina,METAL)
        s.ball([124,y*25,0],[10,8.5,9],brass,METAL,18,6)
    s.cord([[0,0,0],[11,0,0],[25,0,0],[116,0,0],[123,0,0]],[13,22,9.8,10.3,19],patina,METAL,16,8,.561)
    s.cord([[25,0,0],[112,0,0]],[11,10.63],wood,POLISH,16,6)
    s.box([123,0,0],[11,63,19],brass,METAL)
    s.ball([491,0,0],[7,9,7],brass,METAL,12,6)
    a=lin(0,2*pi*10,s.res(155,54))
    s.cord(xyz(24+a*1.439,10.76*cos(a),10.67*sin(a)),1.42,leather,HIDE,8,3,up=X,cap=False)

def spear(s):
    s.cord([[0,0,0],[114,0,0],[606,0,0],[1712,0,0],[1896,0,0]],[15,17,16,16,14],oak,WOOD,16,8)
    s.cord([[531,0,0],[786,0,0]],[16.8,16.6],wood,POLISH,12,6)
    s.cord([[1828,0,0],[1956,0,0]],[19.5,15.41],steel,IRON,15,7)
    s.cord([[0,0,0],[40,0,0],[88,0,0]],[2,17,18.5],steel,IRON,15,6)
    a=lin(0,14*pi,s.res(130,35))
    s.cord(xyz(1734+2.43*a,16*cos(a),16*sin(a)),3,walnut,HIDE,7,4,up=X)
    u,v=np.meshgrid([1923,1988,2065,2132,2251,2330],[-1.,-.16,0,.16,1.])
    for side in (-1,1):
        y=v*[15,47.5,44,34,15,.51]
        z=side*((1-np.abs(v)**.437)*[16,15,11,8,4,.431]+.24)
        s.grid(IRON,xyz(u,y,z),u,v*44,steel+(bright-steel)*clip((abs(v)-.6)*2.3)[...,None])
    s.cord([[1934,0,-19],[1934,0,19]],4.6,brass,METAL)

def helmet(s):
    def pat(a,g,r,z,c):
        d=np.abs(sin(4*a))
        r*=1+.019*d+.011*sin(8*a)
        c*=1-.31*clip((d-.821)*9)[...,None]
        return r,z,c
    def radius(u):return 98*(1-.87*u**1.826)
    u=lin(0,1,s.res(27,10));pr=list(zip(radius(u),u*226))
    s.pot(pr+[(10,232),(0,235)],steel,IRON,n=95,l=24,xy=(1,1.089),fn=pat,wear=.267)
    s.pot([(93,0),(107,0),(107,27),(105,33),(91,31)],brass*.631,METAL,n=73,l=18,xy=(1,1.089),wear=.015)
    for a in lin(0,2*pi,8)[:-1]:
        u=lin(.14,.992,s.res(19,6))
        p=xyz(radius(u)*cos(a),radius(u)*sin(a)*1.089,u*226)
        s.cord(p,3.92,brass*.563,METAL,8,4,up=V([sin(a),-cos(a),0]))
        for j in range(s.res(8,2)):
            k=j/s.res(8,2)*.83+.049
            s.ball([(radius(k)+3.1)*cos(a),(radius(k)+3)*sin(a)*1.089,k*226],[4.12,4.11,4.77],brass,METAL,9,5)
    s.ring([0,0,1.453],106.4,3.58,patina,METAL,(1,1.085),66,16)

def die(s):
    s.box([0,0,0],[17,17,17],ivory,BONE,n=9,bevel=.133)
    basis=[(X,Y,Z),(Y,Z,X),(Z,X,Y),(-Z,X,-Y),(-Y,Z,-X),(-X,Y,-Z)]
    for num,(u,v,n) in enumerate(basis,1):
        pts={1:[(0,0)],2:[(-1,-1),(1,1)],3:[(-1,-1),(0,0),(1,1)],
             4:[(-1,-1),(-1,1),(1,-1),(1,1)],5:[(-1,-1),(-1,1),(1,-1),(1,1),(0,0)],
             6:[(i,j) for i in [-1,1] for j in [-1,0,1]]}
        for i,j in pts[num]:
            o=8.51*n+4.57*(i*u+j*v)
            R=V([u,v,n])
            s.ball(o,[1.19,1.19,.146],walnut,BONE,13,6,.031,R)
            s.ring(o,1.851,.161,earth*.542,BONE,n=20,l=6,axes=R)

def build(s):
    draw={17:lampstand,18:tongs,20:furniture,21:furniture,22:chest,23:spindle,24:chisel,25:mallet,
          26:saw,27:net,29:rope,30:scale,31:counter,33:staff,34:sandal,35:horn,36:incense,
          37:sword,38:spear,39:helmet,40:die}
    draw[s.idx](s)
