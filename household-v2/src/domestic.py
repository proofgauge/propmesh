"""Plant produce, small workshops and travelling equipment."""
from shapes import *
from handwork import sack
green=V([.155,.243,.056]);blue=V([.06,.21,.286]);dark=V([.044,.028,.02])
walnut2=V([.246,.091,.052])
def branch(s,path,r,c=wood):
    s.cord(path,r,c,WOOD,16,6)
def loop(s,o,x,y,r,c=leather,k=HIDE,n=41,l=11,w=1.):
    u=lin(0,2*pi,s.res(n,l))
    s.cord(o+cos(u)[:,None]*V(x)+sin(u)[:,None]*V(y),r,c,k,7,4,w,up=unit(np.cross(x,y)),cap=False)
def leaf(s,o,axis,w,c=green):
    t,v=np.meshgrid(lin(0,1,s.res(9,4)),[-1.,0.,1.])
    side=unit(np.cross(Z,axis))
    width=np.maximum(.008,sin(t*pi))
    p=o+t[...,None]*V(axis)+(v*width*w)[...,None]*side
    p[...,2]+=w*width*(.55-.36*abs(v))
    s.grid(FRUIT,p,t*48,v*18,c*(1-.286*v[...,None]**2))
def produce(s):
    if s.idx==42:
        # Streamlined body, paired fins, incised gill and a deeply notched tail.
        a,t=np.meshgrid(lin(0,2*pi,s.res(52,18)),lin(0,1,s.res(43,18)))
        r=.031+sin(t*pi)**.666*(1.34-.65*t)
        q=xyz(61*t,16.1*r*cos(a),6*r*sin(a))
        darkback=clip(.46+.61*cos(a))
        c=col(ivory,blue*.431,darkback)
        c*=1+.126*sin(69*t+.57*cos(11*a))[...,None]
        s.grid(FRUIT,q,a*11,t*61,c)
        for sign in (-1,1):
            s.ball([11,4,5.35*sign],[2.79,2.72,.997],brass,EDGE,16,6)
            s.ball([11,4,6.08*sign],[1.7,1.68,.865],coal,GLAZE,12,5)
            a=lin(-1.27,1.1,s.res(26,8))
            s.cord(xyz(15+3*cos(a),13*sin(a),sign*(5.33*cos(a)+.41)),.421,wood,FRUIT,6,3)
            v,u=np.meshgrid(lin(-1,1,12),[0.,.51,1.])
            s.grid(FRUIT,xyz(17+u*17,v*(2+2*u)-3*u,sign*(5.83+u*.927)),u*14,v*4,earth)
        v,u=np.meshgrid(lin(-1,1,s.res(23,9)),[0.,.51,1.])
        s.grid(FRUIT,xyz(56+u*(13+6*abs(v)),v*(4+12*u),.53*u*sin(27*v)),u*11,v*17,
               col(blue*.632,clay*.428,clip(.5+.47*sin(v*26))))
        for j in [-1,1]:
            s.grid(FRUIT,xyz(34+v*14+u*6,j*(11+u*(7+3.1*cos(v*3))),u*.61*sin(34*v)),
                   v*16,u*8,col(blue,earth,clip(.56+.414*sin(v*31))))
        s.cord([[.25,0,0],[2,-4.5,1.47],[5,-7,2]],.533,dark,HIDE)
        return
    garlic=s.idx==43
    R=53 if garlic else 72
    tone=blue if garlic else earth
    s.pot([(0,0),(21,0),(24,4),(.72*R,10),(R,27),(R,32),(.935*R,32),(.832*R,23),(.51*R,12),(0,7)],
          tone,GLAZE,n=72,l=17)
    if garlic:
        for j in range(3):
            a=j*2*pi/3-.532
            o=V([24*cos(a),24*sin(a),39.])
            for k in range(s.res(9,6)):
                angle=k*2*pi/s.res(9,6)
                s.ball(o+12*V([cos(angle),sin(angle),0]),[10,7.48,16],ivory*s.r.uniform(.82,1.08),BASE,14,5,.071,rot(angle))
            s.ball(o+8*Z,[15,15,16],ivory,BASE,15,6)
            s.cord([o+10*Z,o+24*Z,.41*o+81*Z,109*Z+j*3*X,149*Z+4*j*X],[11,6,4.89,4.1,3],fiber,REED,12,5)
            for k in range(3):
                axis=V([22*cos(a+.17*k),16*sin(a-.7*k),26+4*k])
                leaf(s,[0,0,119],axis,3.88,fiber*.754)
        for j in range(4):s.ring([2,0,106+4*j],9.1,2.6,wood,REED,n=31,l=9)
    else:
        for j in range(35):
            a=j*2.4;r=52*np.sqrt(j/35)
            o=V([r*cos(a),r*sin(a),41-.273*r+s.r.uniform(-2.4,2.4)])
            c=s.r.choice([green*.683,V([.22,.234,.035]),V([.053,.026,.043]),green*.92])
            s.ball(o,[12.67,7.19,7.7],c,FRUIT,15,5,.036,rot(j*1.31))
            if not s.far:s.ball(o+Z*6.86,[1.2,1.14,.79],coal,FRUIT,7,4)
        s.cord([[-46,-26,36],[-39,8,47],[-23,28,41]],1.,wood,WOOD)
        for j in range(4):leaf(s,[-39,8,47],V([(-1)**j*19,8*j,4]),4.86)
def fuel(s):
    for j in range(s.res(15,10)):
        a=j*2.399;r=141*np.sqrt(j/15)
        t=lin(0,1,s.res(17,5))
        length=s.r.uniform(1217,1501)
        p=xyz(t*length-length*.5+s.r.uniform(-51,52),r*cos(a)+11*sin(t*9+a),161+r*sin(a)+22*sin(t*7+a))
        radius=43+9.8*cos(t*6+a)+1.06*sin(33*t)
        s.cord(p,radius,wood*s.r.uniform(.47,1.211),WOOD,11,5)
        if not s.far:
            for l in range(3):
                b=2.1*l+.4*sin(t*7+a)
                s.cord(p+xyz(0,radius*cos(b),radius*sin(b)),3.4,walnut,WOOD,5,3,cap=False)
    for x in (-371,391):
        for k in range(s.res(3,1)):
            loop(s,[x+18*k,0,158],165*Y,169*Z,11.2,fiber,REED,n=42,l=13)
def mat(s):
    n=s.res(106,44)
    for i in range(n):
        x=(i+.5)*1610/n
        tint=rust if i in (3,4,7,n-4,n-5,n-8) else fiber*s.r.uniform(.66,1.167)
        s.cord([[x,-422,0],[x,0,1.4],[x,423,0]],834/n,tint,REED,9,4,.564,cap=False)
    for j in range(s.res(12,9)):
        y=(j/(s.res(12,9)-1)-.5)*815
        x=lin(0,1610,s.res(196,39))
        s.cord(xyz(x,y,1+7*sin(x*pi*n/1610+j*pi)),s.res(2.6,4.3),wood,LINEN,4,3,cap=False)
    for sign in (-1,1):
        s.box([805,sign*419,0],[1610,24,15],leather,HIDE)
        if not s.far:
            for j in range(36):
                y=j*23-393
                x=805+sign*800
                s.cord([[x,y,1],[x+21*sign,y+4,4],[x+44*sign,y+1,1]],3,fiber,LINEN,5,3)
def workshop(s):
    if s.idx==46:
        for x in (-349,349):
            for y in (-142,142):
                s.box([x,y,329],[36,33,658],wood)
                s.box([x,y,27],[45,44,52],walnut)
                s.ball([x,y,655],[19,18,17],oak,POLISH,14,6)
        for j,z in enumerate((59,251,449,639)):
            for i in [-1,0,1]:
                s.box([0,106*i,z],[755,105,23],oak*s.r.uniform(.69,1.185),WOOD)
            s.box([0,-148,z-20],[726,19,31],wood)
            for x in (-349,349):
                s.box([x,0,z-23],[27,262,37],walnut)
            if j<3:s.box([0,148,z+29],[687,17,58],wood)
        return
    if s.idx==47:
        for j in (-1,1):
            s.box([416*j,0,772],[62,54,1544],wood)
            s.box([416*j,0,33],[74,493,65],walnut)
            for sign in (-1,1):s.cord([[416*j,205*sign,62],[416*j,0,337]],22,oak,WOOD,9,4)
        for z in (365,863,1465):
            branch(s,[[-473,0,z],[473,0,z]],28)
        s.box([0,-27,1188],[676,9,551],fiber*.854,LINEN)
        for j in range(3):s.box([0,-32,1315+34*j],[675,1,17],rust,LINEN)
        for t in lin(-334,334,s.res(85,31)):
            s.cord([[t,-12,271],[t,-43,934],[t,-32,1467]],2.41,fiber,LINEN,5,3,cap=False)
        for j,x in enumerate(lin(-323,323,10)):
            s.cord([[x-24,-32,413],[x,-28,256],[x+24,-32,413]],3.3,fiber,LINEN,5,3)
            s.pot([(0,0),(21,0),(25,8),(15,76),(8,93),(0,93)],earth,CLAY,n=19,l=6,o=[x,-27,183+j%2*8])
        return
    if s.idx==48:
        s.box([336,0,30],[672,62,57],oak)
        s.box([336,0,4],[670,63,7],wood)
        s.box([341,0,57],[86,48,6],walnut,WOOD)
        s.box([326,0,44],[47,83,8],steel,IRON,axes=V([Y,[.57,0,.822],[.822,0,-.57]]))
        s.cord([[480,0,55],[501,0,88],[499,0,121],[551,0,112],[542,0,85],[527,0,57]],
               [14,12,11,14,16,19],wood,POLISH,15,6)
        s.cord([[105,0,49],[105,0,79],[105,0,94],[105,0,113]],[22,14,21,18],wood,POLISH,16,6)
        s.ball([105,0,113],[18,18,12],wood,POLISH,14,6)
        s.cord([[362,0,57],[414,0,126]],18,walnut,WOOD,12,5)
        return
    if s.idx==49:
        a=lin(0,3.89,s.res(44,12))
        p=np.vstack((V([[0,-108,0],[32,-108,0],[390,-104,0],[963,-112,0]]),xyz(1419+105*sin(a),-105*cos(a),0)))
        branch(s,p,18+2.33*cos(np.arange(len(p))*.62),oak)
        s.cord([[1082,-112,0],[1267,-108,0]],21.,wood,POLISH)
        for x in (1080,1268):
            s.ring([x,-109,0],21,3.9,brass,METAL,n=22,l=9,axes=V([Y,Z,X]))
        return
    if s.idx==50:
        a,t=np.meshgrid(lin(-1,1,s.res(30,13)),lin(-1,1,s.res(14,5)))
        edge=13+59*np.sqrt(np.maximum(0,1-a*a))
        p=xyz(162*a,t*edge,5+22*t*t+13*a*a)
        s.grid(HIDE,p,162*a,t*edge,leather)
        for j in [-1,1]:
            x=lin(0,1,s.res(68,17))
            for b in (0,1):
                s.cord(xyz(j*(159+731*x),51*sin(4*x+j*.761)-34*j+6*cos(76*x+pi*b),
                           11+5*sin(76*x+pi*b)+7*(1-x)),6,oak if b else fiber,REED,7,4,cap=False)
            s.cord(p[(j+1)//2*(len(p)-1)],4.7,fiber,REED,6,3,cap=False)
        loop(s,[919,-82,8],42*X,32*Y,9,oak,REED)
        s.ball([-895,-6,8],[22,16,14],wood,REED)

def other(s):
    i=s.idx
    if i<=43:produce(s)
    elif i==44:fuel(s)
    elif i==45:mat(s)
    elif i<=50:workshop(s)
    elif i<=65:journey(s)
    elif i<=74:
        from more import today
        today(s)
    else:
        from more import extra
        extra(s)

def journey(s):
    i=s.idx
    if i==51:
        branch(s,[[0,0,9],[77,0,26],[244,0,73],[489,0,128],[626,0,147]],[12,21,17,13,13])
        for j in (-1,1):
            branch(s,[[66,0,34],[97,37*j,86],[147,71*j,314],[113,89*j,368]],[23,19,14,11])
        s.cord([[141,-72,281],[141,72,281]],11,oak,WOOD)
        s.cord([[128,0,281],[240,0,73]],9,oak,WOOD)
        s.cord([[1,0,3],[69,0,15],[119,0,32]],[3,38,21],steel,IRON,18,6,.352)
        for x in (563,582,598):loop(s,[x,0,142],19*Y,19*Z,4,leather)
    elif i==52:
        t,a=np.meshgrid(lin(-.17,pi*.914,s.res(68,17)),[-1.,-.9,-.65,0.,.96,1.])
        r=54-(7+7*t/pi)*a*(1-(np.cos((t+.17)*.511))**5)
        p=xyz(89+61*cos(t)+cos(t)*(r-54),r*sin(t),0)
        for j in (-1,1):
            p[...,2]=j*(.321+(1-abs(a))*3.85)
            for sec,k,c in [(slice(0,4),IRON,steel),(slice(3,5),IRON,steel),(slice(4,None),EDGE,bright)]:
                s.grid(k,p[sec],t[sec]*47,a[sec]*14,c)
        s.cord([[1,-28,0],[12,-24,0],[23,1,0],[35,21,0],[44,29,0]],[7,9,9,9,7],oak,POLISH,14,5,.726)
        s.cord([[25,4,0],[35,21,0]],[10,11],brass,METAL,12,4,.773)
    elif i==53:
        for side in [-1,1]:
            s.box([0,side*196,30],[1545,48,56],oak)
            for x in [-651,651]:s.box([x,side*196,30],[25,50,59],leather,HIDE)
        for j in range(6):
            x=-606+j*241
            branch(s,[[x,-224,30],[x,224,30]],22,wood)
            if not s.far:
                for sign in [-1,1]:
                    for k in (-1,0,1):
                        loop(s,[x+12*k,sign*196,28],38*X,35*Z,5,fiber,REED,n=26)
    elif i==54:
        t=lin(-1,1,s.res(62,16))
        s.cord(xyz(t*757,59*(1-t*t),1),23-8*t*t,oak,WOOD,17,6)
        p=lin(-.216,.216,s.res(22,7))
        s.cord(xyz(p*757,59*(1-p*p),1),24.1,wood,POLISH,15,6)
        for sign in (-1,1):
            for j in (0,1):loop(s,[sign*(679+17*j),12,1],24*Y,23*Z,6,walnut)
            loop(s,[681*sign,-36,2],44*X,56*Y,7,fiber,REED)
            s.cord([[734*sign,2,1],[747*sign,0,1],[758*sign,0,1]],[18,24,17],brass,METAL)
    elif i==55:
        def gather(a,g,r,z,c):
            r*=1+.118*sin(11*a+g)*clip(2*g)
            return r,z,c
        s.pot([(0,0),(99,4),(143,32),(161,91),(132,149),(76,192),(58,214),(68,230),(99,257),(81,269),(45,247),(0,221)],leather,HIDE,n=74,l=20,fn=gather)
        for z in (209,218):
            loop(s,[0,0,z],61*X,62*Y,6.7,fiber,REED)
        loop(s,[75,-58,204],44*X,22*Z,6.1,oak,REED)
        for j in range(3):
            p=V([100-54*j,-143,0])
            s.cord([p,p+Z*6],23,brass,METAL,28,9)
            loop(s,p+6*Z,19*X,19*Y,1.14,brass,EDGE,n=24,l=8)
    elif i==56:
        def fold(p,c,u,v):
            p[...,2]+=.037*p[...,1]*sin(u*13+s.phase[2])
            return p,c
        s.ball([0,0,112],[122,81,114],leather,HIDE,85,21,.041,fn=fold)
        loop(s,[0,-2,116],122*X,113*Z,6,wood,HIDE,n=61)
        s.cord([[-4,0,187],[8,0,218],[20,0,238],[26,0,255]],[46,32,18,21],wood,HIDE,21,8)
        branch(s,[[26,0,251],[31,0,270]],[17,19])
        for k in range(3):loop(s,[20+k,0,235+4*k],20*X,18*Y,2.96,fiber,REED,n=32)
        a=lin(0,pi,s.res(52,13))
        s.cord(xyz(116*cos(a),-12-81*sin(a),124+97*sin(a)),6,leather,HIDE,8,4,.572)
        if not s.far:
            for a in lin(0,2*pi,63):
                q=V([120*cos(a),-19,115+112*sin(a)])
                d=V([cos(a),0,sin(a)])
                s.cord([q-2*d,q+7*d+Y*12,q+7*d+Y*23],1.42,fiber,LINEN,4,3)
    elif i==57:
        for x in [-193,193]:
            t=lin(-1,1,s.res(29,9))
            p=xyz(x,176*t,67+187*(1-t*t))
            branch(s,p,29,oak)
            s.box([x,0,266],[74,85,74],wood)
            for j in [-1,1]:
                s.cord([[x,0,274],[x,65*j,307]],21,wood,WOOD)
                s.box([x,161*j,81],[61,52,99],leather,HIDE)
        for side in [-1,1]:
            s.box([0,157*side,74],[484,67,76],wood)
            s.box([0,157*side,34],[507,84,67],leather,HIDE,.49,n=7)
        a,t=np.meshgrid(lin(-1,1,s.res(21,8)),lin(-1,1,s.res(12,4)))
        p=xyz(a*181,151*t,177+36*a*a-76*t*t+8*cos(9*t))
        s.grid(LINEN,p,p[...,0],p[...,1],rust*.76)
        for j in [-1,1]:s.cord(p[:,10+j*8 if not s.far else 4+j*3],11,fiber,REED)
    elif i==58:
        t,v=np.meshgrid(lin(-1,1,s.res(62,21)),lin(0,1,s.res(12,5)))
        x=t*524
        y=(65+82*v)*(1.041-abs(t)**2.31)
        z=118*v+214*t**6+27*v*v
        for sign in [-1,1]:
            p=xyz(x,sign*y,z)
            s.grid(WOOD,p,x,v*174,oak*(.82+.132*cos(v[...,None]*11)))
            s.grid(WOOD,p-9*sign*Y,x,v*176,wood)
            s.cord(p[-1],12,walnut,WOOD,9,4,cap=False)
            if not s.far:
                for j in (2,4,6,8,10):s.cord(p[j],2,fiber*.48,REED,5,3,cap=False)
        s.grid(WOOD,xyz(x,y[0]*(2*v-1),z[0]),x,v*168,wood)
        for x0 in [-289,-58,173,336]:
            s.box([x0,0,109+142*(x0/532)**6],[74,255*(1-(x0/552)**2),19],oak)
        for j in [-1,1]:branch(s,[[j*497,0,133],[j*526,0,315],[j*529,0,357]],17)
    elif i==59:
        s.cord([[-296,0,0],[-287,0,0],[289,0,0],[304,0,0]],[31,33,33,31],leather,HIDE,38,12)
        s.cord([[233,0,0],[244,0,0],[313,0,0]],[34,36,35],wood,HIDE,32,10)
        for x in (-285,-238,206,239,303):
            loop(s,[x,0,0],35*Y,35*Z,2.84,brass,METAL,n=33)
        s.cord([[-229,0,35],[-211,0,38],[0,0,39],[153,0,40],[205,0,35]],7,oak,HIDE,12,4,.471)
        if not s.far:
            for j in range(50):
                p=V([10*j-274,0,34])
                s.cord([p-3*Y,p+X+3*Y],.76,fiber,LINEN,4,3)
    elif i==60:
        # A median stem and three nested pairs of curved arms.
        s.pot([(0,0),(145,0),(149,18),(133,36),(110,41),(101,77),(56,107),(34,116),
               (24,198),(20,966),(0,966)],brass,METAL,n=46,l=13,wear=.072)
        for j in range(3):
            R=(j+1)*118
            a=lin(-pi/2,pi/2,s.res(37,9))
            s.cord(xyz(R*sin(a),0,902-R*1.39*cos(a)),15.9,brass,METAL,14,4,up=Y)
            loop(s,[0,0,902-R*1.39],28*X,28*Y,9,brass,EDGE,n=25,l=7)
        for j in range(-3,4):
            x=j*118
            s.pot([(0,883),(16,883),(19,934),(27,943),(24,956),(19,965),(25,988),
                   (50,1006),(54,1027),(51,1034),(43,1032),(35,1014),(0,1007)],brass,METAL,n=29,l=8,o=[x,0,0],wear=.063)
            s.cord([[x,0,1007],[x+5,0,1066]],4,coal,LINEN,9,3)
        for z in (188,244,322,414):
            s.ball([0,0,z],[39,39,27],patina,METAL,16,5)
    elif i==61:
        s.pot([(0,0),(51,0),(53,6),(51,14),(67,39),(76,81),(74,108),(65,132),(37,159),
               (32,178),(39,189),(66,193),(64,200),(27,198),(24,182),(23,159),(52,108),(49,67),(0,23)],stone,ROCK,n=92,l=26,wear=.46)
        for j in range(3):s.ring([0,0,8+j*3],51,1.25,stone*.79,ROCK,n=54,l=12)
    elif i==62:
        s.pot([(0,52),(51,52),(121,49),(214,31),(308,0),(313,6),(309,19),(231,42),(144,61),(71,73),(0,76)],leather,HIDE,n=101,l=24,wear=.121)
        for r,h in [(301,22),(121,71),(83,76)]:
            s.ring([0,0,h],r,6.2,brass,METAL,n=87,l=21)
        s.pot([(0,73),(91,71),(82,81),(47,108),(21,118),(0,119)],steel,IRON,n=67,l=16,wear=.133)
        for a in lin(0,2*pi,s.res(29,12))[:-1]:
            s.ball([282*cos(a),282*sin(a),28],[7.75,7.75,6.49],brass,EDGE,11,5)
    elif i==63:
        # Rings at normal viewing size with a woven backing in the gaps.
        n=s.res(19,11);m=s.res(29,17)
        def width(t):return 223+135*clip((t-.69)*15)+35*clip(.23-t)
        t,a=np.meshgrid(lin(0,1,m),lin(-1,1,n))
        half=width(t)
        p=xyz(a*half,1236*t-88*clip(1-a*a*18)*clip((t-.813)*7),31+13*cos(16*a+4*t))
        s.grid(LINEN,p,p[...,0],p[...,1],steel*.61)
        for j in range(m):
            for k in range(n):
                o=p[k,j];r=width(j/m)/n*1.16
                if s.far and (k+j)%3:continue
                a=lin(0,2*pi,s.res(7,5))
                q=o+xyz(r*cos(a),26*sin(a),(-1)**(j+k)*7*cos(a)+7)
                s.cord(q,s.res(3.71,9),steel*2.84 if j else brass,IRON if j else METAL,3,3,cap=False)
        for sign in (-1,1):
            for j in (-1,1):
                s.cord([[218*sign,914,36],[351*sign,914,45],[356*sign,1209,45]],14,brass,METAL,8,4)
    elif i==64:
        branch(s,[[-507,0,0],[507,0,0]],15,oak)
        s.cord([[453,0,0],[507,0,0]],20,brass,METAL)
        a,t=np.meshgrid(lin(0,1,s.res(48,18)),lin(0,1,s.res(43,18)))
        p=xyz(126+349*a+7*sin(t*14),t*592,16+4*cos(24*a+7*t)+7*sin(22*t+a))
        s.grid(LINEN,p,p[...,0],p[...,1],rust)
        for j in (0,-1):s.cord(p[:,j],4.1,fiber,REED,6,3,cap=False)
        for x in [145,309,457]:loop(s,[x,0,0],19*Y,19*Z,4,fiber,REED)
    elif i==65:
        branch(s,[[0,0,21],[31,0,21],[241,0,21],[260,0,21]],[18,21,16,14])
        for j in (21,77,151,205,222,239):
            loop(s,[j,0,21],18*Y,18*Z,4,leather)
        for j in [0,1,2]:
            t=lin(0,1,s.res(56,18))
            p=xyz(248+t*291,cos(6.7*t+j*.431)*71*t,6+14*(1-t)+3*sin(8*t+j*.57))
            s.cord(p,6-4.66*t,leather*s.r.uniform(.776,1.287),HIDE,8,4,.416)
