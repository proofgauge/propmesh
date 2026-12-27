"""Close-range assemblies made with physical strips, threads and cut faces."""
from shapes import *

def charcoal(s,center,d,a):
    n=s.res(7,5);angle=lin(0,2*pi,n)
    r=s.r.uniform(.681,1.,n);r=np.r_[r,r[:1]]
    h=s.r.uniform(.679,1.,n);h=np.r_[h,h[:1]]
    spin=rot(a)
    tilt=s.r.uniform(-.7,.71)
    mat=V([[cos(tilt),0,sin(tilt)],Y,[-sin(tilt),0,cos(tilt)]])@spin
    bottom=xyz(cos(angle)*r,sin(angle)*r,-.87*h)
    top=xyz(cos(angle)*r,sin(angle)*r,h)
    crown=top*[.896,.897,1.07]
    c=V([.024,.022,.021])*s.r.uniform(.764,2.18)
    ash=V([.564,.532,.491])*s.r.uniform(.273,1.)
    for j in range(n):
        p=V([bottom[j:j+2],top[j:j+2]])
        s.grid(CHAR,(p*d)@mat+center,V([0.,d[0]*.91]),np.array([[0.],[d[2]*2]]),c*s.r.uniform(.512,1.42))
    uv=angle*9.
    if not s.far:
        band=V([top,crown]);f=clip(1.41*sin(3*angle+a)+.19)
        s.grid(CHAR,(band*d)@mat+center,uv,V([[0.],[3.]]),col(c,ash,f))
    else:crown=top
    tip=crown*[.004,.004,1.];tip[:,2]=.96
    lid=V([crown,tip])
    s.grid(ASH,(lid*d)@mat+center,lid[...,0]*.48,lid[...,1]*.48,
           col(c,ash,V([clip(.38*cos(angle*2+4)-.033),np.zeros_like(angle)])))
    bot=V([bottom,bottom*[.005,.005,.94]])
    s.grid(CHAR,(bot*d)@mat+center,bot[...,0]*d[0],bot[...,1]*d[1],c)
    if not s.far:
        for j in [1,4]:
            v=crown[j]
            p=V([v,v*[.76,.73,1.],v*[.43,.42,1.],v*[.17,.18,1.]])
            p[:,2]=lin(v[2],.967,3)+.013
            s.cord((p*d)@mat+center,[.024*d[0],.021*d[0],.02*d[0],.009*d[0]],coal*.29,CHAR,4,3,cap=False)

def woven(s):
    big=s.idx==19;screen=s.idx==10
    R,H={8:(42,46),10:(114,54),19:(284,446)}[s.idx]
    n=s.res(28 if not screen else 34,12);m=s.res(15 if not screen else 6,6 if not screen else 3)
    v=s.variant
    wobble=[.067,.102,.035,.121,.045][v]
    def path(a,h,add=0):
        base=.78+.19*sin(2.12*h+.149) if not screen else .954+.024*h
        bulge=1+(.039*v-.071)*cos(pi*h) if not screen else 1.
        r=R*base*bulge*(1+wobble*sin(3*a+s.phase[0])*(.17+h*.57)+.027*cos(2*a+s.phase[2]))+add
        return xyz(r*cos(a),r*sin(a)*(.852 if screen else .93),H*h*(1+wobble*.617*cos(a*4+s.phase[6])))
    # Odd/even crossing displacements have opposite signs on warp and weft.
    delta=min(R*.034,H/m*.426)
    for j in range(m):
        a=lin(0,2*pi,2*n)
        h=(j+.5)/m
        width=s.r.uniform(.786,.97)
        prof=lin(-width/2,width/2,s.res(3,1))
        aa,q=np.meshgrid(a,prof)
        p=path(aa,h+q/m,delta*(cos(n*.5*aa+j*pi)+.269-.61*q*q))
        c=fiber*s.r.uniform(.67,1.158)*(1-.26*s.age*h)
        s.grid(REED,p,aa*R,H*q/m,c*(1-.64*q[...,None]**2))
    for j in range(n):
        w=s.r.uniform(.55,.846)
        q,h=np.meshgrid(lin(-.5*w,.5*w,s.res(3,1)),lin(0,1,2*m))
        a=(j+q)*pi*2/n
        p=path(a,h,-delta*(sin(m*pi*h+pi*j)-.233+.68*q*q))
        s.grid(REED,p,H*h,q*R*pi*2/n,oak*s.r.uniform(.95,1.73)*(1-.5*q[...,None]**2))
        if not s.far and j%4==v%4:
            z=lin(.978,1.042+s.r.uniform(.01,.044),4)
            s.cord(path(2*pi*j/n+.04*(z-1)*8,z,delta*.631),lin(delta*.813,.15*delta,4),fiber,REED,5,3,.522)
    for h in (0,1):
        a=lin(0,2*pi,s.res(72,16))
        s.cord(path(a,h),R*(.047 if screen else .04),rust if s.idx==8 else fiber*.836,REED,7,4,cap=False)
    if not screen:
        s.pot([(0,0),(R*.861,0),(R*.864,.042*H),(0,.043*H)],oak,REED,n=42,l=13,xy=(1,.925))
    else:
        cnt=s.res(23,9)
        for axis in (X,Y):
            idx=int(axis is X)
            for j in range(-cnt//2+1,cnt//2):
                f=j/(cnt*.5)
                a=lin(-.956,.956,s.res(30,5))*np.sqrt(1-f*f)
                p=R*(axis*a[:,None]+f*(Y if idx else X))
                p[:,1]*=.852
                p[:,2]=3+1.01*cos(a*cnt*.5*pi+j*pi+idx*pi)-1.1*(1-f*f-a*a)
                s.cord(p,s.r.uniform(.8,1.212),fiber*(.669+.263*idx),REED,5,3,cap=False)
    if not s.far:
        a=lin(0,2*pi,s.res(398,56))
        s.cord(path(a,1+cos(52*a)*R*.046/H,R*.051*sin(52*a)),.014*R,sand,REED,5,3,cap=False)
        if s.idx==8:
            for j in range(3):
                a=lin(0,pi,18);b=j*2.094
                s.cord(path(b+.165*cos(a),.989+.147*sin(a)),.937,clay,REED,6,4)
    if big:
        for j in range(s.res(32,13)):
            a=j*2.4;r=186*np.sqrt((j+.11)/s.res(32,13))
            charcoal(s,[r*cos(a),r*sin(a),H*(1.053-.21*r/186)+s.r.uniform(-12,12)],
                     [s.r.uniform(47,73),57,59],a)

def grinder(s):
    s.box([0,0,6],[104,67,12],stone*.68,ROCK,.327,n=10)
    def grit(a,g,r,z,c):
        c=col(c,ivory,.57*clip(g*4-3.1))
        return r,z,c
    s.pot([(0,11),(13,11),(15,13),(15,17),(13,32),(11,41),(8,45),(3,46),(0,46)],
          stone*.54,ROCK,n=61,l=18,o=[-20,0,0],fn=grit)
    def mound(a,g,r,z,c):
        r=r*(1+.296*cos(3*a)+.164*cos(7*a)+.081*sin(19*a))
        return r,z+.44*sin(a*9)*clip(r/4),c
    s.pot([(0,11.7),(15,12),(12,13),(7,14),(4,15.1),(0,15.3)],ivory,BASE,n=61,l=15,o=[14,-6,0],fn=mound)
    for j in range(s.res(98,16)):
        a=j*2.39;r=22*s.r.random()
        p=[18+r*cos(a),-9+r*sin(a),12.1]
        s.ball(p,[1.6,.86,.78],ivory*s.r.uniform(.7,1.11),BASE,7,4,.15,rot(a))
    for j in range(s.res(34,7)):
        p=[s.r.uniform(23,43),s.r.uniform(3,21),12.47]
        s.ball(p,[2.38,1.2,.86],sand*s.r.uniform(.61,1.146),BREAD,8,4,.069,rot(j))

def sinker(s):
    # Through-hole and bearing groove of a stone lashed to the net edge.
    def grind(a,g,r,z,c):
        r*=1-.12*np.exp(-((g-.487)*10)**2)
        return r,z,c
    s.pot([(6,0),(14,0),(24,2.6),(33,5),(37,9),(36,12),(29,16),(17,19),(7,18),(5.2,16),(5.2,1),(6,0)],
          stone*.69,ROCK,n=66,l=18,xy=(1.,.59),fn=grind)
    for j in [-1,1]:
        p=V([[0,j*.918,1],[-3,j*.81,19],[-14,j*1.27,27],[-33,j,23],[-36,j,14],
             [-38,j*.62,5],[-24,j*.81,1],[-6,j*.76,1],[0,j*.918,1]])
        s.cord(p,1.48,oak,REED,8,4,up=Y)
    a=lin(0,pi,s.res(22,8))
    s.cord(xyz(-14+7*cos(a),0,25+9*sin(a)),2.06,fiber,REED)
    for j in range(3):s.ring([-13,0,24+j*1.54],3.,.98,walnut,REED,n=20,l=9)

def spoon(s):
    a,b=np.meshgrid(lin(0,2*pi,s.res(58,14)),lin(-pi/2+.005,.0,s.res(18,6)))
    p=xyz(31*cos(b)*cos(a),21.5*cos(b)*sin(a)*(1-.12*cos(a)),11*sin(b)+1.2*cos(a))
    s.grid(POLISH,p,p[...,0],p[...,1],oak)
    s.grid(WOOD,p-1.91*Z,p[...,0],p[...,1],wood)
    s.cord(p[-1]-Z*.84,1.066,oak,POLISH,7,4,cap=False)
    s.cord([[20,0,-7],[28,0,-3],[35,0,-1],[44,0,-.5],[89,0,1.4],[137,0,1.56],[148,0,1.6],[159,0,1.11]],
           [7,6,5,4.6,4.4,5.5,8,2],oak,WOOD,18,6,.386)
    s.cord([[82,0,1.21],[107,0,1.44],[134,0,1.53]],[4.74,4.94,5.49],oak*1.17,POLISH,15,6,.41)
    s.ring([147,0,4.23],2.97,.48,walnut,WOOD,n=22,l=9)

def sack(s):
    small=s.idx in (11,52)
    R,H=(56,190) if small else (190,370)
    i=s.variant
    flat=[.724,.829,.716,.614,.69][i]
    base=V([0,.018,.063,.18,.32,.49,.61,.69,.731,.74,.753,.772,.79,.805,.83,.884,.931,.988])
    rr=V([.49,.736,.911,.996,1,.941,.815,.568,.33,.274,.242,.244,.259,.34,.417,.481,.516,.538])
    def surf(a,u):
        shape=np.interp(u,base,rr)
        crease=sin((9+i)*a+u*2+s.phase[0])+.5*sin(17*a+u*4)
        folds=clip((u-.31)*3)*(.31-.25*np.exp(-((u-.764)/.055)**2))
        radius=R*shape*(1+(.074+folds)*crease+.051*sin(3*a-u*3+s.phase[1]))
        x=radius*cos(a)+u*u*R*.081*(i-2)
        y=radius*sin(a)*flat
        z=H*(u+clip((u-.798)*5)*(.052*sin(3*a)+.034*cos(5*a+i)+.041*crease))
        return xyz(x,y,z)
    n=s.res(109,33)
    a,u=np.meshgrid(lin(0,2*pi,n),base)
    p=surf(a,u)
    p[0,:]=xyz(.015*cos(a[0]),.015*sin(a[0]),0.)
    c=(ivory if small else fiber)*(1-.23*clip(1+sin(a*3+s.phase[3])-u*2)-.291*clip(sin((9+i)*a+u*2+s.phase[0])))[...,None]
    s.grid(LINEN,p,R*a,H*u,c)
    p2=p[11:][::-1].copy()
    p2[...,0]-=.013*R*cos(a[11:])
    p2[...,1]-=.013*R*sin(a[11:])
    s.grid(LINEN,p2,R*a[11:],H*u[11:],c[11:][::-1]*.623)
    s.cord(p[-1],R*.0166,fiber,LINEN,5,3,cap=False)
    a=lin(0,4.97*pi,s.res(113,31))
    u=.752+.032*a/(5*pi)
    s.cord(surf(a,u),R*.039,wood,REED,9,4)
    # A tucked end and two short knots stay against the fabric.
    for j in (-1,1):
        t=lin(0,1,s.res(33,7))
        q=surf(-1.56+j*(.113+.467*t),.773-.176*t)
        q[:,1]-=.024*R
        s.cord(q,R*(.029-.008*t),oak,REED,8,4)
    s.ball(surf(-1.56,.76),V([.12,.083,.059])*R,wood,REED,13,5,.163)
    for a in (-2.27,.87):
        t=lin(.028,.745,s.res(36,7))
        s.cord(surf(a,t),.028*R,fiber*.711,LINEN,8,4)
        if not s.far:
            for h in lin(.061,.712,29):
                d=.064/np.interp(h,base,rr)
                p=surf(V([a-d,a,a+d]),V([h,h+.006,h+.009]))
                p[1]+=V([cos(a),sin(a),0])*.046*R
                s.cord(p,.012*R,walnut,LINEN,5,3)
def chest(s):
    for j in range(5):
        s.box([(j-2)*29,0,2],[28.85,71,4],oak)
        s.box([(j-2)*29,0,50],[28.79,71,5],oak*1.2)
    for j in (-1,1):
        for z in (12,30):
            s.box([0,32*j,z],[146,6,17.81],wood)
            s.box([69.7*j,0,z],[6.,60.,17.81],oak)
        s.box([0,33*j,43.75],[149,6,8.56],oak)
        s.box([71*j,0,43.75],[7,60,8.56],oak)
        for a in (-1,1):s.box([70*j,33*a,21],[8,7,39],wood*.75)
        x=44*j
        s.box([x,0,52.93],[8,72,1.21],patina,METAL)
        s.box([x,35,35],[8,3,26],patina,METAL)
        s.box([x,-35,24],[8,2,42],patina,METAL)
        s.cord([[x-6,36,41],[x+6,36,41]],2.14,brass,EDGE)
        s.cord([[x-5,-36,44],[x+5,-36,44]],2.1,brass,METAL)
        for z in (7,36,46):
            s.ball([x,-36,z],[1.52,.904,1.52],brass,EDGE,10,4)
        for y in (-28,21):
            s.ball([x,y,53.63],[1.44,1.54,.667],brass,EDGE,9,4)
    s.box([0,-36,27],[21,3,21],brass,METAL)
    s.box([0,-36,42],[9,3,13],brass,METAL)
    s.ball([0,-37.7,29],[3.5,.76,3.5],coal,IRON,15,6)
    s.box([0,-37.78,24],[3.9,.71,7],coal,IRON)
    for j in (-1,1):s.ball([8*j,-37.6,32],[1.2,.803,1.2],brass,EDGE,9,4)

def spindle(s):
    s.cord([[3,0,0],[18,0,0],[31,0,0],[84,0,0],[96,0,0]],[2,4,3,2.2,1.37],oak,POLISH,14,7)
    s.pot([(0,0),(13,0),(15,2),(15,9),(12,11),(0,11)],stone,ROCK,n=44,l=14,o=[9,0,0],axes=V([Y,Z,X]))
    s.cord([[20,0,0],[31,0,0],[56,0,0],[69,0,0]],[6,11,9,2.9],ivory,LINEN,17,7)
    for j in range(s.res(5,3)):
        t=lin(0,1,s.res(231,57))
        a=(-1)**j*2*pi*t*(11+j*.5)+j
        d=21+46*t
        r=np.interp(d,[20,31,56,69],[6,11,9,2.9])+s.r.uniform(.02,.34)+.28*cos(5*a)
        s.cord(xyz(d,r*cos(a),r*sin(a)),.608,ivory*(1-j*.057),LINEN,7,3,up=X,cap=False)
    s.cord([[8,0,0],[0,0,0],[-1,0,3],[3,0,4]],.94,steel,IRON)
    s.cord([[65,-4,0],[72,-7,-10],[75,-12,-14],[88,-11,-14]],.57,fiber,LINEN,7,3)

def mallet(s):
    s.cord([[0,0,0],[0,0,26],[0,0,49],[0,0,61],[0,0,166],[0,0,236],[0,0,259]],
           [19,21,18,14,13,17,16],wood,WOOD,26,8)
    s.cord([[0,0,5],[0,0,31],[0,0,77]],[20,20.3,15.1],oak,POLISH,23,7)
    s.box([0,0,207],[140,85,81],oak,WOOD,.184,n=9)
    for j in (-1,1):
        s.box([j*69,0,207],[10,87,82],wood,WOOD,.093,n=6)
        u,v=np.meshgrid(lin(-1,1,6),lin(-1,1,6))
        s.grid(END,xyz(j*74.15,u*37,207+v*36),u*.476,v*.476,oak)
        s.box([j*53,0,207],[8,86.5,82.5],walnut,HIDE)
        if not s.far:
            for x in range(19):
                u,z=s.r.uniform(-31,31,2)
                s.ball([74.34*j,u,207+z],[.42,3,2],wood*.91,BASE,9,4,.18)
    s.box([0,0,255],[26,6,10],walnut,WOOD)
    for parts in s.groups.values():
        for v,f in parts:
            for k in (0,3):v[:,k:k+3]=v[:,k:k+3]@V([Y,Z,X])
def chisel(s):
    s.cord([[0,0,0],[9,0,0],[14,0,0],[41,0,0],[68,0,0],[86,0,0],[91,0,0]],
           [11,13,13,11,12.5,10,8],oak,POLISH,18,8)
    s.cord([[1,0,0],[7,0,0]],13.3,steel,IRON)
    s.cord([[83,0,0],[96,0,0]],[10.,9.1],brass,METAL)
    s.box([135,0,0],[81,13,12],steel,IRON)
    for j in (-1,1):
        u,v=np.meshgrid([163,179,196,204,212],[-1,-.88,0,.88,1.])
        y=v*[6.,7.,11.,12.8,13.]
        z=j*(1-.127*abs(v))*[6,5,4,3,.31]
        for q,k,c in [(slice(0,4),IRON,steel),(slice(3,5),EDGE,bright)]:
            s.grid(k,xyz(u,y,z)[:,q],u[:,q],y[:,q],c)
        u,t=np.meshgrid([163,179,196,204,212],[-1.,1.])
        s.grid(IRON,xyz(u,j*V([6,7,11,12.8,13]),t*[5.23,4.36,3.49,2.62,.27]),u,t*5,steel)
    s.cord([[212,-13,0],[212,13,0]],.372,bright,EDGE)

def net(s):
    # Four flattened layers, each bent differently. Diamond crossings alternate.
    n,m,l=s.res(18,8),s.res(9,4),s.res(4,3)
    for layer in range(l):
        def point(x,y,off):
            z=(6+layer*12.7+9.4*cos(3*x+layer*1.279)+4.5*sin(7*x+3*y+s.phase[1]))
            z+=4.43*sin(6*y+layer)*cos(4*x)
            return xyz((124-layer*6.31)*x+9.7*sin(y*6.2+layer+2*x),
                       59*y+11.1*sin(4*x+layer*1.72)+2.6*cos(8*y),np.maximum(z,2.5+8*layer)+off)
        for orient in [1,-1]:
            for j in range(n+m+1):
                i=max(0,j-m);e=min(j,n)
                if i==e:continue
                a=lin(i,e,(e-i)*2)
                x=2*a/n-1;y=orient*(2*(j-a)/m-1)
                p=point(x,y,orient*1.16*cos(2*pi*a+j*pi))
                s.cord(p,s.res(.982,1.43),fiber*s.r.uniform(.426,.958),LINEN,4,3,cap=False)
        for side in [-1,1]:
            x=lin(-1,1,s.res(28,10))
            s.cord(point(x,side,0),1.86,oak,REED,5,3,cap=False)
            y=lin(-1,1,s.res(14,6))
            s.cord(point(side,y,0),1.74,oak,REED,5,3,cap=False)
    for j in range(s.res(6,3)):
        o=point(-.86+.32*j,-1,1)
        s.ball(o,[5.92,3.48,3.26],stone*.726,ROCK,10,4,.07)
def rope(s):
    for j in range(3):
        t=lin(0,1,s.res(241,79))
        b=21*pi*t+2*pi*j/3
        base=xyz(590*t,68*sin(t*2.25*pi+s.phase[3])-.095*590*sin(t*pi),17.7)
        offset=xyz(-3*cos(t*2.25*pi+s.phase[3])*sin(b),10*sin(b),9*cos(b))
        p=base+offset
        s.cord(p,9.13,oak*s.r.uniform(.788,1.066),REED,7,4,up=Z)
        if not s.far:
            for d in (-1,1):
                q=p+xyz(0,8.62*sin(b+.684*d),8.62*cos(b+.684*d))
                s.cord(q,1.64,fiber*.873,REED,4,3,up=X,cap=False)
        for i,k in [(0,-1),(-1,1)]:
            for _ in range(s.res(9,2)):
                q=lin(0,1,s.res(10,4))
                length=s.r.uniform(11,39)
                point=xyz(p[i,0]+q*k*length,p[i,1]+s.r.uniform(-24,24)*q+2*sin(q*8+j),
                          1.9+(p[i,2]-1.9)*(1-q)**2)
                s.cord(point,2.61-2.11*q,fiber*s.r.uniform(.54,1.061),REED,5,3,cap=False)
def counter(s):
    s.box([0,0,2.4],[23,23,4.8],patina,METAL,n=9,bevel=.19)
    s.ring([0,0,4.81],9.517,.493,brass,EDGE,n=48,l=13)
    for j in range(4):
        u=V([cos(j*pi*.5),sin(j*pi*.5),0])
        v=np.cross(Z,u)
        s.cord([Z*4.81,u*6.12+4.81*Z],.488,brass,EDGE,8,4)
        s.cord([u*6.12-v*1.43+4.81*Z,u*6.12+v*1.43+4.81*Z],.423,brass,EDGE,8,4)
        if not s.far:
            for i in range(7):
                p=u*11.5+v*(i-3)*2.717+Z*2.43
                s.cord([p-Z*1.43,p+Z*1.43],.131,walnut,METAL,6,3)
    s.pot([(0,4.8),(6,4.8),(6,5.6),(4,6.3),(3,9.9),(3,10.2),(5.2,10.7),(5.43,12.7),(5.1,14),(4,14.5),(0,14.5)],brass,METAL,n=47,l=15,wear=.038)
    s.ring([0,0,14.55],3.8,.28,brass,EDGE,n=27,l=9)
    for sign in [-1,1]:s.cord([[-2,sign*1.1,14.57],[2,sign*1.1,14.57]],.279,bright,EDGE,7,3)
