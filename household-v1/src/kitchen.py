from shapes import *

def cachet(s,offset,scale,angle,c=earth):
    a=lin(-pi*.81,pi*.81,s.res(24,8))
    p=xyz(.87*scale*cos(a),0,.55*scale*sin(a))
    s.cord(p@rot(angle)+offset,scale*.097,c,CLAY,6,4)

def vessels(s):
    i=s.idx;t=s.phase;age=s.age
    def slip(a,g,r,z,c):
        soot=clip(.31+.21*sin(5*a+g*6)+.22*cos(9*a-t[2])+sin(2*a+t[1])*.21-g*.45)
        band=(abs(g-.724)<.035)|(abs(g-.648)<.017)
        c*=1-age*.726*soot[...,None]
        if i==1:
            c*=1-age*1.19*clip((.77+.18*cos(6*a+t[2]))*(r<167)*(g>.221))[...,None]
            c[g<.335]*=[1.,1.42,1.58]
        if i==3:
            c=col(c,sand,.221+.18*sin(z*.46))
            c=col(c,walnut,.88*clip((.31-g)*7))
            c*=1-.43*band[...,None]
        if i==4:
            stripe=((g>.594)&(g<.615))|((g>.806)&(g<.876))|((g>.286)&(g<.342))|(g<.049)
            c=col(c,walnut,stripe*.936)
            c=col(c,earth,.74*((abs(g-.70-.035*cos(14*a+t[1]))<.015)&(r>50)))
        return r,z,c
    if i==1:
        s.pot([(0,0),(131,0),(141,7),(142,13),(133,18),(118,56),(140,66),(158,69),(182,82),(199,103),(216,129),
               (214,137),(197,152),(181,148),(174,124),(140,95),(76,81),(0,82)],earth,fn=slip)
        s.ring([0,0,127],211,4.8,walnut,CLAY)
        for j in range(s.res(37,24)):
            a=j*2.4;r=np.sqrt(s.r.random())*129
            s.ball([r*cos(a),r*sin(a),104+r*.123],[s.r.uniform(16,37),18,16],coal*s.r.uniform(.6,2.6),CHAR,9,5,.196)
        if not s.far:
            for j in range(91):
                a=2*pi*j/91
                s.ball([195*cos(a),195*sin(a),149],[5.6,5.,3.9],earth*.76,CLAY,7,4,.21)
    if i==3:
        s.pot([(0,0),(64,0),(91,35),(129,88),(149,122),(153,137),(158,148),(159,169),(161,186),(165,199),(163,207),
               (159,210),(151,208),(148,199),(147,155),(139,128),(112,81),(73,32),(46,20),(0,18)],earth,fn=slip)
        for h in (130,183):s.ring([0,0,h],153 if h==130 else 159,3,earth,CLAY)
    if i==4:
        q=[(0,0),(71,0),(74,7),(70,14),(49,18),(42,26),(46,36),(71,56),(91,94),(112,146),(129,217),
           (137,269),(140,290),(140,310),(134,325),(113,339),(90,348),(61,353),(52,367),(51,390),(49,423),
           (54,441),(71,449),(72,458),(62,464),(51,463),(45,452),(39,424),(41,379),(46,357),(62,343),
           (113,321),(126,298),(124,222),(84,101),(48,55),(0,42)]
        def neck(a,g,r,z,c):
            # Revolved rings and burnished dark bands.
            r,z,c=slip(a,g,r,z,c)
            r*=1+.045*cos(4*g+t[5])+.022*cos(7*g-t[3])
            return r,z,c
        s.pot(q,sand,n=110,l=22,fn=neck)
        for a in (0,pi):
            sign=cos(a)
            b=lin(-pi*.593,pi*.594,s.res(25,7))
            s.cord(xyz(sign*(122+28*cos(b)),34*sin(b),313+12*cos(b)),9.75,sand*.873,CLAY,12,5)
        a=lin(0,pi,s.res(24,7))
        s.cord(xyz(0,47+62*sin(a),380+59*cos(a)),11.68,sand,CLAY,12,5,up=X)
        if not s.far:
            for h,r in [(124,102),(232,129),(327,132),(384,49),(426,49)]:
                s.ring([0,0,h],r,4.621,earth,CLAY)
            for j in range(13):
                b=2*pi*j/13
                cachet(s,V([0,-136,274])@rot(b),19,b,walnut)
            for j in range(3):
                x=-81.-j*3;z=239.-j*12
                s.cord([[x-4,-106,z+3],[x,-113,z],[x+7,-108,z-1]],1.31,patina,METAL)
    if i==5:
        def pressed(a,g,r,z,c):
            d=np.exp(-((np.abs(cos(a))-.691)/.251)**2)*np.exp(-((g-.528)/.339)**4)
            r*=1-d*(.117+.094*cos(8*pi*g))-.115*np.exp(-((abs(cos(a))-.12)/.17)**2)*sin(g*pi)
            c*=1-d[...,None]*.147
            return r,z,c
        q=[(0,0),(37,0),(49,6)]+[(56.5-16*(h/131-.41)**2, h) for h in lin(13,117,s.res(54,17))]
        q+=[(47,130),(38,145),(20,152),(18,159),(13,160),(12,151),(33,136),(44,113),(45,23),(0,13)]
        s.pot(q,clay,GLAZE,n=103,l=22,xy=(1,.823),fn=pressed)
    if i==6:
        s.pot([(0,6),(38,6),(39,0),(45,0),(49,4),(49,10),(44,14),(51,19),(72,22),(81,25),(86,37),(86,46),(83,49),
              (79,48),(77,39),(69,32),(51,29),(47,27),(25,26),(0,26)],clay*.72,GLAZE,fn=slip)
        s.ring([0,0,31],83,2.09,earth,GLAZE)
        s.ring([0,0,25],74,1.71,clay,CLAY)
        if not s.far:
            for a in np.arange(5)*1.257:s.ball([84*cos(a),84*sin(a),35],[4.17,4.6,6],clay*.781,CLAY)
    if i==7:
        s.pot([(0,0),(29,0),(33,4),(30,8),(36,12),(43,22),(51,38),(55,52),(53,66),(45,84),(38,96),(37,103),
               (42,105),(44,109),(41,110),(36,108),(34,98),(41,83),(48,63),(49,44),(39,24),(19,10),(0,9)],
               patina*1.27,GLAZE,fn=slip)
        b=lin(-1.87,1.93,s.res(26,7))
        s.cord(xyz(53+32*cos(b),0,68+29*sin(b)+6*cos(b)),5.45,patina*1.24,GLAZE,12,5,up=Y)
        for z in (42,94):s.ball([46,0,z],[9,9,7],brass*.47,GLAZE,13,6)
        s.ring([0,0,106],41,3.39,brass,GLAZE)

def worn_stone(s):
    def edge(p,c,u,v):
        z=p[...,2];flat=np.quantile(z,.7)
        z[:]=np.minimum(z,flat+.064*(z-flat))
        if s.idx==28:
            p[...,1:]*=(1-.29*np.exp(-((p[...,0]+4)/4.6)**2))[...,None]
            c*=1-.43*np.exp(-((p[...,0]+4)/4.6)**2)[...,None]
        else:
            c=col(c,ivory,.36*clip((z-flat+3)/3))
            c*=1-.47*np.exp(-((p[...,1]-p[...,0]*.25-12)/1.4)**2)[...,None]
        return p,c
    s.ball([0,0,0],[56,37,18],stone,ROCK,76,26,.087,fn=edge)

def woven(s):
    i=s.idx;big=i==19;screen=i==10
    R={8:42.,10:114.,19:284.}[i];H={8:46.,10:54.,19:446.}[i]
    n=s.res(40 if big else 32,16);m=s.res(21 if big else 16,8)
    def rad(h):
        return R*((.821+.179*sin(pi*(h*.92+.117))) if big else (.837+.163*np.sin(2.26*h)))
    def path(t,h,offset=0):
        r=rad(h)*(1+.034*sin(3*t+s.phase[0])+s.age*.037*sin(t*2+s.phase[2])*h)+offset
        return xyz(r*cos(t),r*sin(t)*(.862 if screen else .951),H*h*(1+.036*cos(3*t+s.phase[1])))
    for j in range(m):
        a,u=np.meshgrid(lin(0,2*pi,n*2),[.026,.974])
        h=(u+j)/m
        p=path(a,h,R*.018*sin(n*.5*a+j*pi))
        s.grid(REED,p,a*R,h*H,fiber*s.r.uniform(.62,1.12)*(1-.233*s.age*h[...,None]))
    for j in range(n):
        h,u=np.meshgrid(lin(.0,1,2*m),[.023,.977])
        a=(u+j)*2*pi/n
        p=path(a,h,-R*.024*sin(h*m*pi+pi*j))
        s.grid(REED,p,a*R,h*H,oak*s.r.uniform(.93,1.49))
    for h in [0,1]:
        a=lin(0,2*pi,s.res(74,19))
        s.cord(path(a,h),R*(.064 if screen else .04),rust if i==8 else fiber*.861,REED,8,4,cap=False)
    if not screen:
        s.pot([(0,0),(R*.88,0),(R*.881,2),(0,2.1)],oak,REED,n=44,l=14,xy=(1,.928))
    else:
        for d in [X,Y]:
            b=np.cross(Z,d)
            for j in np.linspace(-.98,.98,s.res(39 if d is X else 11,11 if d is X else 4)):
                p=R*(j*b+lin(-.868,.868,s.res(9,2))[:,None]*(1.008-j*j)**.5*d)
                p[:,1]*=.877;p[:,2]=3.21+(d is X)*2.61+.53*sin(p[:,0]*.18)
                s.cord(p,1.15 if d is X else 1.96,fiber,REED,5,3,cap=False)
    if i==8 and not s.far:
        a=lin(0,2*pi,470)
        s.cord(path(a,1+cos(58*a)*.052,R*.053*sin(58*a)),.55,sand,REED,5,3)
        for j in range(3):
            a=lin(0,pi,18);b=j*2.094
            s.cord(path(b+.139*cos(a),.989+.147*sin(a)),.81,clay,REED,6,4)
    if big:
        for j in range(s.res(48,27)):
            a=j*2.4;r=151*np.sqrt(s.r.random())
            p=[r*cos(a),r*sin(a),385+21*s.r.random()]
            s.ball(p,[66,54,48],coal*s.r.uniform(.56,2.3),CHAR,10,5,.193,rot(a))

def spoon(s):
    a,b=np.meshgrid(lin(0,2*pi,s.res(46,14)),lin(-pi/2+.005,.0,s.res(12,5)))
    p=xyz(38*cos(b)*cos(a),21.5*cos(b)*sin(a)*(1-.23*cos(a)),10*sin(b)+2.9*cos(a))
    s.grid(POLISH,p,a*29,b*14,oak)
    s.grid(WOOD,p-[0,0,2.3],a*29,b*14,wood)
    s.cord(p[-1]-Z*1.14,1.29,oak,POLISH,7,4,cap=False)
    s.cord([[21,0,-4],[34,0,0],[44,0,1.2],[89,0,2.4],[131,0,2.77],[142,0,3],[152,0,2.3]],
            [13,9,6.13,4.71,5.1,10,1.83],oak,WOOD,17,6,.31)
    s.cord([[62,0,1.84],[89,0,2.48],[123,0,2.77]],[5.77,5.01,5.49],oak*(1+.25*s.age),POLISH,14,5,.36)
    s.ring([141,0,6.13],3.37,.68,walnut,WOOD,n=16,l=8)

def sack(s):
    small=s.idx==11
    r=56 if small else 190;h=190 if small else 370
    def gather(a,g,r,z,c):
        neck=clip(g*3-1.7)
        r=r*(1+(.05+neck*.21)*sin(9*a+.7*g+s.phase[0])+.043*sin(17*a-g*3+s.phase[2]))
        z+=neck*(9*sin(3*a)+5*sin(6*a))
        c*=1-.31*clip(s.age*(sin(3*a+2*s.phase[0])+.88-g))[...,None]
        return r,z,c
    params=[(0,0)]+[(r*v,h*x) for x,v in zip([.01,.045,.12,.21,.29,.43,.56,.66,.71,.75,.79,.82,.85,.89,.94,1],[.71,.85,.98,1.,1.,.99,.88,.69,.47,.376,.38,.47,.56,.634,.69,.75])]
    params+=[(r*.624,h*.98),(r*.315,h*.779),(0.,h*.729)]
    s.pot(params,ivory if small else fiber,LINEN,n=88,l=25,xy=(1,.642),fn=gather)
    a=lin(0,pi*5,s.res(90,18))
    s.cord(xyz(r*.477*cos(a),r*.342*sin(a),h*(.73+.0051*a)),r*.061,oak,REED,8,4)
    for sign in (-1,1):
        t=lin(0,1,s.res(21,6))
        s.cord(xyz(sign*r*(.75*t+.083*sin(9*t)),r*(-.29-.396*sin(pi*t*.83)),h*(.766-.35*t+.022*sin(7*t))),.046*r,fiber,REED,9,4)
    if not s.far:
        for j in range(12):
            a=-2.2+.059*cos(j)
            p=V([r*.933*cos(a),r*.634*sin(a),h*(.172+j*.031)])
            s.cord([p-6*X,p-5*Y,p+7*X],1.67 if small else 3.31,walnut,REED,5,3)

def food(s):
    if s.idx==12:
        # Blisters and expansion around the vent in a raised round loaf.
        a,b=np.meshgrid(lin(0,2*pi,s.res(111,43)),lin(0,pi,s.res(74,23)))
        phi=s.phase
        w=.52*sin(4*a+phi[0]+b)+.363*sin(7*a-2*b+phi[1])+.17*sin(19*a+phi[2]+3*b)
        r=11+94*sin(b)**.821
        r+=5.62*w+.831*cos(17*a-3*b)
        r*=1-.073*clip(sin(7*a+phi[0]+.3*sin(6*b))*.95+.05)**13
        z=4+24*(1-cos(b))+10*(sin(b)**1.3)+1.79*w+2.17*cos(a*5+7*b)*sin(b)
        x=r*cos(a);y=r*sin(a)
        for i in range(37):
            x0,y0=s.r.uniform(-82,82,2)
            z+=np.exp(-((x-x0)**2+(y-y0)**2)/s.r.uniform(18,152))*s.r.uniform(-2,5)*clip(b-1.1)
        crust=clip(.116+.361*w+.47*sin(b*2)**2+.28*cos(7*a+phi[4]))
        c=col(V([.911,.477,.143]),V([.287,.075,.011]),crust)
        c=col(c,ivory,.54*clip((r-80)/21)*clip(.616*w+.35))
        c=col(c,walnut,.7*clip((23-r)/13))
        c=col(c,walnut,.37*clip((z-46)*.17)+.139*clip(cos(11*a+sin(7*b))))
        s.grid(BREAD,xyz(x,y,z),x+.12*z,y+.083*z,c)
        s.cord([[0,0,2],[0,0,49]],14,earth*.51,BREAD,32,11,cap=False)
        if not s.far:
            for j in range(99):
                i=s.r.integers(44,69);k=s.r.integers(0,110)
                s.ball([x[i,k],y[i,k],z[i,k]],[1.22,1.97,.917],sand*s.r.uniform(.33,1.17),BREAD,7,4,.16,rot(j))
        return
    def burn(a,g,r,z,c):
        c*=1-.24*(.63+.41*cos(3*a+g*2.41))[:,:,None]
        return r,z,c
    s.pot([(0,0),(25,0),(42,6),(52,16),(59,25),(64,41),(64,47),(61,48),(59,44),(57,32),(43,14),(22,9),(0,9)],
          clay,CLAY,n=62,l=16,fn=burn)
    def fig(p,c,u,v):
        p[...,0:2]*=(1-.35*sin(v)-.23*sin(v)**3+.061*cos(11*u))[...,None]
        p[...,0]+=2.6*sin(v)**3
        c=col(c,V([.543,.544,.227]),.78*clip(sin(v)))
        c*=1-.26*clip(cos(11*u+.43*sin(v)))[...,None]
        return p,c
    def fruit(o,j,sz):
        c=[V([.167,.071,.096]),V([.253,.21,.104]),V([.291,.109,.119])][j%3]
        s.ball(o,V([15,15,22])*sz,c,FRUIT,25,8,.039,rot(j),fig)
        s.cord([o+Z*18*sz,o+Z*24*sz+X*3],1.66,wood,WOOD,7,4)
    if s.idx==13:
        for j in range(6):
            fruit(V([33*cos(1.0472*j),33*sin(1.0472*j),37+s.r.uniform(-1.5,1.5)]),j,1)
        fruit(V([0,0,43]),5,1.05)
    else:
        fruit(V([-34.,-9,36]),2,.911);fruit(V([-29,21,34]),3,.911)
        s.cord([[-18,39,48],[0,28,47],[15,0,39],[9,-36,36]],1.81,oak,REED,7,4)
        for j in range(27):
            a=j*2.4
            rad=32*np.sqrt((j+.5)/27.)
            p=V([14+.93*rad*cos(a),1.26*rad*sin(a),54-.73*rad+s.r.uniform(-3.6,3.6)])
            c=V([.089,.029,.081])*s.r.uniform(.39,1.61,3)
            s.ball(p,V([8.14,8.53,9.21])*s.r.uniform(.831,1.134,3),c,FRUIT,15,6,.037,rot(a),
                lambda p,c,u,v:(p,col(c,V([.21,.194,.248]),.227*clip(.65+sin(v)+.15*sin(6*u)))))
        if not s.far:
            for j in range(9):
                p=V([17+23*cos(j*2.4),22*sin(j*2.4),26])
                s.ball(p,[8.2,8.2,8.7],V([.104,.041,.101]),FRUIT,14,6)

def lamps(s):
    late=s.idx==16
    k=CLAY
    tone=sand*.873 if late else earth
    def shade(a,g,r,z,c):
        if late:
            r*=1+.62*clip(cos(a))**3
            c*=1+.18*np.cos(a*28+2*g)[...,None]
        c*=1-.86*clip(cos(a)*1.6-.632)[...,None]*s.age
        return r,z,c
    if late:
        profile=[(0,0),(18,0),(24,3),(29,10),(30,16),(29,21),(26,26),(20,31),(14,34),(12,36),(10,34),(10,29),(21,17),(20,10),(0,7)]
        start=41;end=62;size=7
        s.cord([[-25,0,13],[-36,0,19],[-42,0,29]],[9,7,6],clay,k,10,5)
    else:
        profile=[(0,0),(25,0),(29,2),(29,6),(42,16),(45,25),(43,31),(37,34),(31,34),(27,32),(26,30),(18,27),(6,27),(5,24),(6,21),(26,22),(35,22),(28,12),(13,8),(0,8)]
        start=30;end=78;size=9
        a=lin(-pi*.75,pi*.951,s.res(23,6))
        s.cord(xyz(-41-16*cos(a),0,26+17*sin(a)),4,earth,CLAY,9,5,up=Y)
    s.pot(profile,tone,k,n=91,l=23,fn=shade)
    s.pot([(0,0),(size,0),(size*1.33,5),(size*1.29,12),(size,14),(size*.77,13),(size*.691,6),(0,5)],
          tone*(1-.81*s.age),k,n=30,l=10,o=[end,0,13])
    s.cord([[start-9,0,18],[(start+end)/2,0,17],[end,0,17]],[18,15,size],tone*.57,CLAY,20,6,.818)
    s.cord([[end-2,0,18],[end+2,0,24],[end+7,0,28]],3.41,coal,LINEN,10,4)
    if not late:
        for d in [-1,1]:
            s.cord([[33,23*d,21],[46,15*d,24],[73,8*d,22]],[8,7,4],earth,k,10,4)
            s.ring([46,14*d,28],3.5,1.67,earth,k,n=18,l=7)
    for r,z in ([(13,35),(21,30)] if late else [(28,32),(32,34),(25,31)]):
        s.ring([0,0,z-.62],r,1.37,tone,k,n=63,l=12)
    if not s.far:
        for j in range(37 if late else 53):
            a=j*2*pi/(37 if late else 53)
            if cos(a)>(.43 if late else .79):continue
            p=V([cos(a),sin(a),0])
            a1,a2=(15,26) if late else (33,42)
            z1,z2=(33,25) if late else (34,31)
            s.cord([p*a1+(z1-.3)*Z,p*a2+(z2-.3)*Z],1.12,tone*1.13,CLAY,6,3)
        s.ball([0,0,18],[21,21,2],walnut*.21,GLAZE,26,6)

def kitchen(s):
    if s.idx in (1,3,4,5,6,7):vessels(s)
    elif s.idx in (2,28):worn_stone(s)
    elif s.idx in (8,10,19):woven(s)
    elif s.idx==9:spoon(s)
    elif s.idx in (11,32):sack(s)
    elif s.idx in (12,13,14):food(s)
    elif s.idx in (15,16):lamps(s)
    else:return False
    return True
