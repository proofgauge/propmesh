from chase import *
from coins import GOLD,COPPER
BRONZE=V([.468,.298,.124]);VERD=V([.091,.263,.147]);IVORY=V([.925,.631,.249]);WAX=V([.345,.031,.013])
def flower(x,y,reverse):
    d=Die(-7,7,-10,10,672)
    d.pen([(-.17,-4.73),(.13,-2.211),(-.15,1.27),(.06,3.86)],.238,.63)
    for side in [-1,1]:
        m=.47*side
        d.pen([(0,-1.64),(2.73*side,.47+m),(3.21*side,2.11+m)],.197,.63)
        d.pen([(.02,-2.72),(2.38*side,-2.77),(4.2*side,-1.19+m)],.216,.67)
        d.pen([(side*3.25,.87+m),(side*4.24,1.33+m),(side*4.21,2.53+m)],.176,.523)
        d.pen([(side*2.97,1.16+m),(side*1.984,1.668+m),(side*1.945,2.74+m)],.162,.516)
        d.pen([(0,2.86),(side*.91,3.29),(side*1.04,4.816)],.172,.596)
    d.ellipse(.0,4.54,.281,.943,.683)
    for t in lin(0,2*pi,40)[:-1]:
        d.ellipse(cos(t)*5.36,sin(t)*6.94,.161,.221,.388)
    return d(x*(-1 if reverse else 1),y)
def polar(m,n):
    a,b=np.meshgrid(lin(-1,1,m),lin(-1,1,n))
    return a*np.sqrt(1-.5*b*b),b*np.sqrt(1-.5*a*a)
def matrix(s):
    agate=V([.753,.389,.124])
    # The bore for the cord, running along X through a domed and flattened body.
    a,b=np.meshgrid(lin(0,pi*2,223),lin(0,pi*2,127))
    r=7.22+3.4*cos(b)
    y=r*cos(a);z=np.minimum(r*sin(a)+.42,6.661)
    x=7.38*sin(b)*(1-.081*cos(9*a)*clip(.44+.71*cos(b)))
    x+=.27*cos(13*a)*np.sin(3*b)
    c=agate*(.834+.082*sin(9*a)+.143*cos(.928*x))[...,None]
    s.grid(BONE,xyz(x,y,z),a*7,b*5,c)
    u,v=polar(227,239)
    x=u*6.374;y=v*8.256
    q=flower(x,y,True)
    zz=7.592+.104*(1-u*u-v*v)-q
    s.grid(BONE,xyz(x,y,zz),x,y,col(agate,[.279,.11,.04],clip(q*1.3)))
    s.pot([(6.29,6.11),(6.39,7.42),(6.374,7.592)],agate,BONE,151,xy=(1,1.296),wear=0)
def wax(s):
    u,v=polar(244,272);r=np.hypot(u,v)
    t=np.arctan2(v,u)
    bend=1+(.051*cos(6*t)+.059*sin(3*t)+.018*cos(14*t))*r
    x=14*u*bend;y=16.5*v*bend
    q=flower(x,y,False)
    b=np.hypot(x/6.374,y/8.256)
    z=.82+1.212*clip((b-1)*12)+.702*np.exp(-((b-1.13)/.216)**2)
    z+=(.341*toolmarks(x,y,.173,48)+.228*sin(11*t))*clip(b-1)+q
    z*=1-.619*clip((r-.87)*7.38)**1.6
    z+=.169*sin(2.1*x-1.51*y)*clip(b-1)
    p=xyz(x,y,z)
    s.grid(BONE,p,x,y,WAX*(.673+.431*q+.391*clip((b-.943)*6))[...,None])
    edge=np.vstack([p[0,:-1],p[:-1,-1],p[-1,:0:-1],p[:0:-1,0],p[0,:1]])
    side=np.vstack([edge[None]*[.015,.015,0],edge[None]*[.941,.941,0],edge[None]*[1.,1.,.52],edge[None]])
    s.grid(BONE,side,lin(0,86,len(edge)-1)[None,:],np.array([0.,12.,13.,14.])[:,None],WAX*.716)
def key(s):
    # Open hoop, tapering away from its lower shoulders.
    s.patina=True
    a=lin(-pi/2+.198,1.5*pi-.198,156)
    x=11.22*cos(a);y=12.21*sin(a)
    r=1.16+1.24*clip(.527-.619*sin(a))**2+.36*sin(1.08*a)**6
    c=col(BRONZE,GOLD*.74,clip(.35-.38*sin(a)))
    s.cord(xyz(x,y,0),r,c,METAL,n=27)
    for side in [-1,1]:
        s.ball([side*2.48,-11.98,0],[2.37,2.12,2.38],BRONZE,METAL,21)
    s.cord([[-2.84,-12,0],[2.84,-12,0]],.91,BRONZE,EDGE,19)
    s.ring([0,-12,0],2.32,1.13,BRONZE,METAL,n=46,axes=V([Y,Z,X]))
    s.cord([[0,-14.07,0],[0,-16.,0],[0,-26.7,0],[0,-28.74,0]], [1.21,2.07,2.28,2.01],BRONZE,METAL,n=28)
    for y in [-16.1,-17.1,-26.63,-28.1]:s.ring([0,y,0],2.016,.33,BRONZE,EDGE,n=52,axes=V([X,Z,-Y]))
    for x,y,w,h in [(3.12,-24.23,4.54,6.618),(7.85,-21.62,6.23,1.62),(8.33,-26.98,7.32,1.72),
                    (11.37,-24.418,1.64,6.02),(8.28,-23.9,1.38,3.47),(6.14,-24.17,2.16,1.192)]:
        s.box([x,y,0],[w,h,1.939],BRONZE,METAL,bevel=.262,n=7)
    s.ball([3.1,-25.33,.878],[.53,.61,.153],coal,CHAR,21)
def base(s,x):
    p=V([x,0,0])
    c=BRONZE*.7+VERD*.23
    s.pot([(.02,26),(53,21),(52,25),(46,31),(41,37),(36,43),(32,47),(27,49),(24,51),(20,55),
           (16,62),(14,76),(12,91),(21,109),(20,114),(16,122),(14,133),(10,145),(9,177),
           (11,193),(9,214),(10,226),(14,258),(19,271),(26,276),(55,277),(64,282),(64,287),
           (62,289),(59,286),(17,282),(.1,282)],c,METAL,105,o=p,wear=.129)
    for z,r in [(48,32),(67,15),(75,15),(97,18),(113,20),(147,16),(167,21),(184,17),(208,24),
                (236,20),(260,18),(276,42),(287,63)]:
        s.ring(p+[0,0,z],r,2.38,BRONZE,EDGE,n=82)
        if 120<z<246:
            s.ball(p+[0,0,z],[r,r,6.71],c,METAL,29)
    for a in lin(.52,2*pi+.52,3)[:-1]:
        q=lambda y,z:p+[y*cos(a),y*sin(a),z]
        s.cord([q(38,37),q(56,24),q(58,9),q(64,6)],[10.61,8.63,6.48,5.37],c,METAL,n=21)
        for j in [-1,0,1]:
            s.ball(q(66,5)+[-5*j*sin(a),5*j*cos(a),0],[8.32,3.33,4.94],c,METAL,16,axes=rot(a))
    for a in lin(0,2*pi,17)[:-1]:
        s.cord([[x+51*cos(a),51*sin(a),24],[x+39*cos(a),39*sin(a),39],[x+24*cos(a),24*sin(a),49]],
               [3.2,5.7,1.4],c,METAL,n=12,ratio=.44)
def tapers(s):
    s.patina=True
    for i,x in enumerate([-92.5,92.5]):
        base(s,x)
        h=580-i*37
        a,z=np.meshgrid(lin(0,2*pi,156),np.r_[278,281,lin(284,h-4,133),h-1,h,h+1,h,h-1,h-4,h-5,h-6])
        delta=z-h
        r=29.16+.026*(h-z)+.43*cos(5*a+.126*z)+.81*sin(3*a)+.26*sin(.617*z)+1.16*sin(9*a+delta*.043)*clip((delta+26)/23)
        r[-8:]=[row for row in r[-8:]*V([.998,.97,.931,.877,.769,.657,.42,.001])[:,None]]
        z=z+clip((delta+16)/15)*(2.08*sin(3*a)+1.81*cos(4*a))
        s.grid(BONE,xyz(r*cos(a)+x,r*sin(a),z),a*31,z,col(IVORY,[1,.798,.457],clip((delta+98)/101)))
        for j in range(25):
            t=s.r.uniform(0,2*pi);l=s.r.uniform(19,152)
            v=lin(0,1,31)
            b=t+.021*sin(6*v)+.033*sin(13*v)
            m=28.81+.026*l*v+.94*sin(3*b)
            path=xyz(x+m*cos(b),m*sin(b),h-l*v-1.63)
            w=s.r.uniform(1.04,3.01)
            s.cord(path,w*(1.33-.66*v+.236*sin(11*v)),IVORY*1.016,BONE,n=11)
            s.ball(path[-1],[1.13*w,1.13*w,1.77*w],IVORY,BONE,12)
        for j in range(4):
            s.ring([x,0,284+j*1.88],48-3*j,3.41,IVORY,BONE,xy=(1,.91),n=83)
        s.cord([[x,0,h-7],[x,0,h+3],[x+2,0,h+13],[x+.61,0,h+15]],1.26,coal,CHAR,n=12)
        # Two separate sets of flame vertices, identified by the sign of X.
        a,v=np.meshgrid(lin(0,2*pi,51),lin(0,1,57))
        r=11.16*(.007+np.power(np.maximum(0,sin(pi*v**.686)),.673)*(1-v*.541))
        s.grid(14,xyz(x+r*cos(a)+v*v*5.4,r*sin(a),h+6+65*v),a*9,v*32,[1.,.487,.112])
def cross(s):
    a=V([[-8,168],[-8,246],[-48,246],[-62,239],[-62,267],[-48,260],[-8,260],
         [-8,296],[-17,309],[17,309],[8,296],[8,260],[48,260],[62,267],[62,239],[48,246],[8,246],[8,168]])
    c=BRONZE*.57+VERD*.59
    s.box([0,0,231.5],[16,9,139],c,METAL)
    s.box([0,0,253],[116,9,14],c,METAL)
    for x,z,w,h in [(-57,253,12,28),(57,253,12,28),(0,305,32,10)]:
        s.box([x,0,z],[w,10,h],c,METAL)
    for x,z in [(0,253),(0,298),(-55,253),(55,253),(0,202)]:
        s.ball([x,-5,z],[5,2,5],GOLD,EDGE,16)
    for p,q in zip(a,a[1:]):
        s.cord([[p[0],-4,p[1]],[q[0],-4,q[1]]],1.3,BRONZE,EDGE,n=8)
def lamp(s):
    s.patina=True
    c=VERD*.69+BRONZE*.36
    s.pot([(.01,0),(12,3),(21,6),(23,12),(24,24),(45,41),(51,55),(44,65),(34,71),(26,76),(14,119),
        (18,140),(17,147),(7,151),(.01,153)],c,METAL,n=95)
    for z,r in [(9,23),(47,48),(66,42),(84,23),(141,18)]:s.ring([0,0,z],r,2.57,BRONZE,EDGE,n=55)
    cross(s)
    # Upright hand and four curled fingers.
    s.ball([0,1,148],[19,14,27],c,METAL,29)
    for j in range(4):
        x=(j-1.5)*8.27
        s.cord([[x,-8,144],[x,-11,164],[x,-4,177],[x,4,172]],[4.92,4.81,4.01,3.66],c,METAL,n=12)
    s.cord([[17,-1,138],[21,-15,144],[12,-17,153],[4,-14,159]],5.17,c,METAL,n=16)
    for j,t in enumerate(lin(0,2*pi,6)[:-1]):
        def q(r,h):return V([r*cos(t),r*sin(t),h])
        s.cord([q(r,z) for r,z in [(25,47),(54,61),(86,58),(114,87),(148,89),(162,113),(181,118)]],
               [8,7,6.1,5.8,4.81,5.72,4.91],c,METAL,n=14)
        s.pot([(.01,0),(7,1),(12,9),(10,18),(12,32),(20,51),(24,54),(24,58),(21,59),(18,52),(9,26),(1,24)],
              c,METAL,n=46,o=q(181,117),wear=.127)
        for z,r in [(130,11),(153,14),(174,23.89)]:
            s.ring(q(181,z),r,1.64,BRONZE,EDGE,n=40)
        for k in range(19):
            u=k/18;b=V([[cos(t),sin(t),0],[0,0,1],[sin(t),-cos(t),0]])
            if k%2:b=V([b[0],b[2],-b[1]])
            s.ring(q(41+128*u,49+65*u-43*sin(pi*u)),5.22,1.52,c,METAL,xy=(1.22,1),n=17,axes=b)
        if j%2==0:
            a=q(111,91);end=q(8,341)
            b=unit(end-a);x=unit(np.cross(Z,b))
            for k in range(31):
                s.ring(a+(end-a)*k/30,5.01,1.17,c,METAL,xy=(1.47,.881),n=17,
                       axes=V([b,x,np.cross(b,x)]) if k%2 else V([b,np.cross(b,x),-x]))
    s.ring([0,0,339],10,2.52,BRONZE,METAL,n=55,axes=V([X,Z,-Y]))
