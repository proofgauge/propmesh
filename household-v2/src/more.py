"""Additional utensils, instruments and contemporary props."""
from domestic import *
glass=V([.259,.531,.564]);paper=V([.899,.776,.619])
def today(s):
    i=s.idx
    if i==66:
        for j in [-1,1]:
            o=V([25*j,0,11])
            loop(s,o,22*X,10*Z,1.14,brass,EDGE,n=61,l=19)
            s.cord([[45*j,0,13],[52*j,-1,14],[53*j,2,13],[54*j,97,13],[53*j,108,11],[50*j,121,2],[49*j,130,1]],
                   [1.77,1.48,1.33,1.6,1.57,2.1,2.1],leather,POLISH,10,4)
            s.ball([51*j,0,14],[3,2,2],brass,METAL,12,6)
            s.ball([6*j,2,7],[1.61,2.6,3.54],ivory,BASE,12,6)
            t=lin(.25,1.31,s.res(18,6))
            s.cord(o+xyz(21*cos(t),-.6,9.8*sin(t)),.36,glass,EDGE,6,3)
        s.cord([[-4,0,12],[-2,0,16],[2,0,16],[4,0,12]],1.22,brass,EDGE)
    elif i==67:
        s.box([0,0,11],[192,100,22],dark,BASE,.224,n=9)
        s.box([0,0,19],[194,102,15],ivory,GLAZE,.184,n=8)
        s.box([43,-19,27],[84,53,3],dark,BASE)
        for j in range(4):
            for k in range(3):
                s.box([19+k*24,-37+12*j,29],[22,10,6],rust if (k==2 and j==0) else ivory,BASE,.26)
        s.box([-36,-18,27],[65,31,3],dark,GLAZE)
        s.box([-36,-18,28.43],[59,23,1],green*.44,GLAZE)
        for j in (-1,1):
            s.box([67*j,24,33],[45,39,19],walnut2,GLAZE,.459,n=8)
            s.ball([64*j,24,42],[24,22,14],walnut2,GLAZE,24,8)
        s.box([0,25,47],[151,27,19],walnut2,GLAZE,.498,n=9)
        t=lin(0,2*pi*14,s.res(226,48))
        s.cord(xyz(-91+4*cos(t),29-.682*t,21+4*sin(t)),1.36,coal,HIDE,6,3,up=Y)
        s.cord([[-91,29,21],[-92,31,37],[-80,29,41]],1.68,coal,HIDE)
    elif i==68:
        s.pot([(0,1),(23,1),(24,0),(31,0),(34,4),(40,73),(39,75),(37,74),(31,9),(0,9)],glass,GLASS,n=78,l=25,wear=.157)
        for z in [3,6,69]:s.ring([0,0,z],34 if z<9 else 39.4,.92,glass*.844,GLAZE,n=57,l=16)
        for a in lin(0,2*pi,14)[:-1]:
            d=V([cos(a),sin(a),0])
            s.cord([34*d+8*Z,37*d+34*Z,38*d+51*Z],1.3,glass*1.16,GLAZE,6,3)
    elif i==69:
        s.pot([(0,0),(72,0),(90,7),(99,27),(105,59),(101,78),(83,95),(62,104),(0,105)],patina,METAL,n=66,l=19,wear=.126)
        s.pot([(0,101),(71,101),(74,104),(73,108),(35,117),(0,117)],brass,METAL,n=71,l=16,wear=.126)
        s.ball([0,0,122],[15,15,10],walnut,POLISH,18,6)
        a=lin(0,pi,s.res(43,11))
        s.cord(xyz(91*cos(a),0,78+94*sin(a)),5.6,steel,IRON,13,5,up=Y)
        a=lin(.94,2.2,s.res(21,7))
        s.cord(xyz(91*cos(a),0,78+94*sin(a)),9.45,wood,POLISH,16,5,up=Y)
        p=V([[-74,0,41],[-111,0,54],[-133,0,79],[-140,0,106],[-153,0,119]])
        s.cord(p,[32,22,16,14,17],brass,METAL,22,7,up=Y,cap=False)
        loop(s,p[-1],17*Y,11*V([1.,0.,1.]),2.36,brass,EDGE)
    elif i==70:
        loop(s,[14,0,0],11*X,9.86*Y,3.81,brass,EDGE,n=55,l=14,w=.52)
        s.box([33,0,0],[22,15,5],brass,METAL)
        s.box([61,3,0],[49,6,4],brass,METAL)
        s.box([60,3,1.91],[46,1.34,1],bright,EDGE)
        for j,h in enumerate([8,5,8,4,7,3]):
            s.box([47+6*j,-h*.43,0],[5.71,h+2,3.33],brass,METAL)
    elif i==71:
        a,u=np.meshgrid(lin(0,2*pi,s.res(96,32)),lin(.001,1,s.res(26,9)))
        r=411*u
        p=xyz(r*cos(a),r*sin(a),26+209*u*u+19*cos(8*a)*u)
        s.grid(LINEN,p,r,a*315,col(blue,ivory,clip(17*(u-.918))))
        for j in range(8):
            m=j*s.res(12,4)
            s.cord(p[:,m]+2*Z,2.55,steel,IRON,6,3,cap=False)
            s.cord([[0,0,204],p[len(p)//2,m]],2.71,steel,IRON,5,3)
        branch(s,[[0,0,1],[0,0,571]],7,wood)
        a=lin(0,pi*1.146,s.res(31,8))
        s.cord(xyz(43-43*cos(a),0,571+43*sin(a)),12,leather,HIDE,10,5,up=Y)
    elif i==72:
        for j in (-1,1):
            a,t=np.meshgrid(lin(-1,1,s.res(28,8)),lin(0,1,s.res(25,7)))
            p=xyz(139*a,j*(62+5*cos(3*a+5*t)*t),266*t+t**4*(4*sin(11*a)+.6*cos(51*a)))
            s.grid(BASE,p,139*a,266*t,sand*.798)
            p=xyz(j*(139-24*(1-abs(a))*t),61*a,266*t)
            s.grid(BASE,p,64*a,266*t,sand*.625)
            t=lin(-1,1,s.res(33,9))
            s.cord(xyz(58*t,j*(62+4*cos(1.25*t+5)),246+81*np.maximum(0,1-t*t)**.464),4.31,oak,REED,8,4)
        s.box([0,0,.51],[277,125,1],fiber,BASE)
    elif i==73:
        s.box([0,0,92],[200,12,182],wood)
        s.box([0,-7,92],[179,2,161],paper,BASE)
        s.box([0,-8,92],[151,1.3,127],blue*1.331,BASE)
        s.ball([38,-10,127],[16,1,16],ivory,BASE,18,6)
        for j in (-1,1):
            s.box([95*j,-8,92],[12,11,182],walnut,POLISH)
            s.box([0,-8,92+j*86],[201,13,12],walnut,POLISH)
            s.box([87*j,-13,92],[3,2,158],brass,METAL)
            s.box([0,-13,92+j*79],[174,2,3],brass,METAL)
        for j in range(3):
            x,t=np.meshgrid(lin(-74,74,31),[0.,1.])
            s.grid(BASE,xyz(x,-11.-j,30+t*(62-16*j+16*sin(x*.052+2*j))),x,t*63,green*(1.35-j*.33))
        s.box([0,42,54],[29,7,136],wood,WOOD,axes=V([X,[0,.82,.572],[0,-.572,.82]]))
    elif i==74:
        s.pot([(0,0),(59,0),(62,10),(53,24),(80,128),(95,144),(100,176),(96,184),(89,183),(85,153),(42,32),(0,21)],earth,CLAY,n=61,l=17)
        s.pot([(0,154),(81,154),(84,169),(75,173),(0,176)],dark,ROCK,n=36,l=9)
        for j in range(11):
            a=j*2.4;z=258+141*s.r.random();r=s.r.uniform(21,63)
            p=V([r*cos(a),r*sin(a),z])
            start=.26*p+[0,0,83]
            s.cord([start,.61*p+63*Z,p],2.59,green,REED,6,3,cap=False)
            for n in range(4):
                u=a+n*2.39
                leaf(s,p-Z*(n*19)-.105*p*n,[43*cos(u),41*sin(u),22],14,green*s.r.uniform(.46,1.16))
            if j%3==0:
                for k in range(s.res(5,3)):
                    a=k*2*pi/5
                    s.ball(p+V([8*cos(a),8*sin(a),2]),[8,6,7],rust*1.6,FRUIT,9,4,.02,rot(a))
                s.ball(p+6*Z,[7,7,6],sand,FRUIT,9,4)

def extra(s):
    i=s.idx
    if i==75:
        s.pot([(0,0),(55,0),(60,7),(80,21),(95,68),(94,98),(83,130),(58,154),(34,168),
               (36,205),(49,217),(49,225),(41,225),(29,209),(23,171),(61,135),(76,73),(0,12)],sand,CLAY,n=71,l=17)
        s.cord([[78,0,123],[121,0,133],[132,0,164],[119,0,204],[91,0,210],[40,0,205]],
               [15,11,10,9,9,13],earth,CLAY,14,6,up=Y)
        for z in (54,114):s.ring([0,0,z],92 if z==54 else 90,3.,earth,CLAY,n=57,l=13)
        s.cord([[-31,0,187],[-57,0,203],[-78,0,213]],[19,15,13],sand,CLAY,19,7,cap=False)
    elif i==76:
        s.pot([(0,0),(26,0),(37,7),(47,32),(46,57),(36,78),(15,87),(12,94),(12,128),(22,130),
               (22,138),(9,137),(9,95),(24,84),(39,67),(41,47),(34,19),(0,10)],glass*.851,GLASS,n=91,l=28)
        s.ring([0,0,128],14,3.8,glass*.731,GLAZE)
    elif i==77:
        s.box([29,0,0],[61,13,9],wood,POLISH,.43,n=7)
        for x in (9,32,53):s.cord([[x,0,-5],[x,0,5]],2.11,brass,EDGE)
        for j in (-1,1):
            t,v=np.meshgrid(lin(0,1,s.res(32,9)),[0,.19,.831,1.])
            x=55+91*t
            y=8+4*t-26*(1-t**3.9)*(1-v)
            z=((.08+.997*v)*2.27)*j
            for p,k,c in [(slice(0,2),EDGE,bright),(slice(1,None),IRON,steel)]:
                s.grid(k,xyz(x[p],y[p],z[p]),x[p],v[p]*16,c)
        s.cord([[57,0,-2],[57,0,3]],6.5,brass,METAL)
    elif i==78:
        s.cord([[0,0,0],[7,0,0],[16,0,0],[68,0,0],[81,0,0]],[2,5,4,2,4],brass,METAL,13,5,.654)
        s.box([80,0,0],[13,21,4],brass,METAL)
        for j in range(4):
            y=j*6-9
            s.cord([[84,y,0],[99,y,-2],[116,y,0],[121,y,2]],[2,1.6,1.1,.31],brass,EDGE,10,4)
    elif i==79:
        s.pot([(16,0),(23,0),(21,87),(48,99),(166,203),(165,218),(168,222),(145,218),
               (52,124),(13,93),(13,0),(16,0)],clay,CLAY,n=89,l=28)
        s.ring([0,0,198],159,5,earth,CLAY)
        s.ring([0,0,40],22,2.86,clay,CLAY)
    elif i==80:
        s.pot([(0,0),(56,0),(61,4),(64,54),(0,54)],steel*2.361,IRON,n=59,l=21)
        s.pot([(0,53),(66,53),(63,57),(58,61),(29,66),(0,67)],bright,METAL,n=52,l=15)
        s.ball([0,0,74],[12,12,7],dark,POLISH,17,7)
        s.cord([[59,0,34],[94,0,46],[173,0,60],[194,0,65]],[14,8,9,7],bright,METAL,12,6)
        s.cord([[89,0,44],[132,0,51],[185,0,64],[195,0,65]],[12,12,15,9],walnut,POLISH,15,7,.663)
    elif i==81:
        s.pot([(0,0),(13,0),(21,6),(27,22),(26,24),(24,23),(17,9),(9,3),(0,3)],brass,METAL,n=55,l=16)
        s.cord([[19,0,13],[33,0,18],[70,0,22],[87,0,25],[90,0,29]],[4,3.4,3.,4.,4],brass,EDGE,14,6,.612)
        loop(s,[90,0,27],6*X,6*Y,1.54,brass,METAL)
    elif i==82:
        s.pot([(0,0),(77,0),(104,19),(121,58),(134,123),(132,134),(124,141),(101,141),(90,126),
               (76,75),(65,56),(36,38),(0,35)],stone*.864,ROCK,n=111,l=27,wear=1.743)
        s.ring([0,0,26],106,4.33,stone*.73,ROCK,n=66,l=19)
        if not s.far:
            for j in range(27):
                a=j*2.4
                s.ball([114*cos(a),114*sin(a),140],[4.61,2,1],stone*.625,ROCK,6,4,.14,rot(a))
    elif i==83:
        s.pot([(0,0),(13,1),(21,8),(21,18),(15,45),(13,113),(10,137),(16,182),(15,196),(13,201),(0,203)],
               stone*.641,ROCK,n=65,l=22,axes=V([Y,Z,X]),wear=.672)
    elif i==84:
        # Pierced ceramic bowl. The radial web leaves actual holes between ribs.
        s.pot([(57,59),(68,80),(72,89),(71,93),(64,93),(60,81),(52,61),(57,59)],earth,CLAY,n=64,l=17,xy=(1,.682))
        s.pot([(0,0),(24,0),(25,6),(21,9),(0,9)],earth,CLAY,n=41,l=13,xy=(1,.682))
        for z,r in ((11,28),(23,37),(38,46),(51,52),(61,56)):
            loop(s,[0,0,z],r*X,r*.682*Y,3.63,clay,CLAY,n=57,l=14)
        for a in lin(0,2*pi,s.res(17,11))[:-1]:
            d=V([cos(a),.682*sin(a),0])
            s.cord([16*d+Z*5,33*d+Z*18,51*d+Z*49,57*d+Z*63],3.4,earth,CLAY,10,3)
        for j in (-1,1):
            loop(s,[67*j,0,82],12*X,11*Y,3.7,clay,CLAY)
    elif i==85:
        s.box([0,0,0],[79,16,6],ivory,BONE)
        for sign,n in ((-1,26),(1,15)):
            for x in lin(-37,37,n):
                s.cord([[x,6*sign,0],[x,11*sign,0],[x,(24 if sign<0 else 31)*sign,0]],
                       [31/n,25/n,7/n],ivory,BONE,9,4)
        for j in [-1,1]:s.box([0,j*5,3],[78,1,.63],earth,BASE)
    elif i==86:
        s.pot([(0,0),(40,0),(43,3),(42,8),(39,10),(35,8),(0,7)],brass,METAL,n=83,l=17,wear=.075)
        s.cord([[0,0,6],[0,0,8]],35,bright,EDGE,91,22)
        loop(s,[0,0,8],36*X,36*Y,1.4,brass,EDGE)
        for j in range(s.res(43,12)):
            a=j*2*pi/s.res(43,12)
            s.ball([39*cos(a),39*sin(a),9.8],[1.6,1.61,1.37],brass,METAL,9,4)
    elif i==87:
        for j in (-1,1):
            loop(s,[25,19*j,j*4],24*X,15*Y,4,brass,METAL,n=42,l=11)
            s.cord([[41,20*j,4*j],[69,14*j,4*j],[98,0,4*j]],7,patina,METAL,14,5,.442)
            x,u=np.meshgrid([84.,102.,124.,201.,236.],[0.,.195,1.])
            y=-j*((x-98)*.212+u*[14,17,19,11,.074])
            z=j*(.44+3*u)
            s.grid(IRON,xyz(x,y,z),x,u*14,steel)
            s.cord(xyz(x[0],y[0],z[0]),1.16,bright,EDGE,6,3)
        s.cord([[98,0,-7],[98,0,8]],6,brass,EDGE,15,5)
    elif i==88:
        s.box([0,0,0],[46,21,7],brass,METAL,.248,n=6)
        a=lin(.0,pi,s.res(28,8))
        s.cord(xyz(18*cos(a),10+18*sin(a),0),2.25,steel,IRON,14,6)
        s.ball([0,2,4.19],[3.47,3.4,.7],coal,IRON,14,6)
        s.box([0,-3,4.34],[3.1,7,1],coal,IRON)
        for j in [-1,1]:s.ball([j*19,0,4.1],[2.,2.,.81],brass,EDGE,11,5)
    elif i==89:
        branch_color=ivory
        s.cord([[12,0,0],[27,0,0],[95,0,0],[126,0,0]],[2.41,2.19,1.4,.081],branch_color,BONE,13,5)
        loop(s,[7,0,0],7*X,2.96*Y,1.1,ivory,BONE,n=33,l=11)
    elif i==90:
        s.cord([[0,0,0],[3,0,0],[18,0,0],[51,0,0],[66,0,0]],[4,7.5,9,5.6,5.93],wood,POLISH,16,6)
        s.cord([[56,0,0],[68,0,0]],[6.6,5.1],brass,METAL)
        s.cord([[66,0,0],[97,0,0],[127,0,0]],[3.17,2.11,.109],bright,EDGE,15,6)
    elif i==91:
        t=lin(-1,1,s.res(22,7))
        for j in (-1,1):
            branch(s,xyz(99*t,(5+19*(1-t*t))*j,2*t*t),11-5.81*t*t,oak)
            s.box([69*j,0,0],[24,35,19],wood)
        s.cord([[-70,0,0],[70,0,0]],4,wood,WOOD)
        a=lin(0,pi*29,s.res(314,63))
        s.cord(xyz(-43+86*a/(pi*29),13*cos(a),13*sin(a)),3.1,ivory,LINEN,7,3,up=X,cap=False)
    elif 92<=i<=96:fields(s)
    elif i==97:
        s.pot([(24,0),(25,4),(21,9),(16,42),(14,47),(7,54),(0,55),(0,50),(12,41),(18,8),(22,1),(24,0)],
               patina,METAL,n=56,l=17)
        loop(s,[0,0,61],9*X,9*Z,2,brass,EDGE)
        s.cord([[0,0,51],[0,0,8]],1.42,steel,IRON)
        s.ball([0,0,6],[6,6,6],steel,IRON,12,5)
        for z,r in [(5,24),(38,16.8)]:s.ring([0,0,z],r,1.29,brass,EDGE)
    elif i==98:
        t=lin(0,pi*1.457,s.res(42,12))
        p=xyz(8-7.83*sin(t),8*cos(t),0)
        s.cord(np.vstack([[27,8,0],p]),np.r_[1.16,1.72-1.651*(t/t[-1])**6],steel,IRON,12,4)
        s.cord([p[-5],[10,-3,0]],[.86,.057],bright,EDGE)
        loop(s,[27,8,0],2*X,2.3*Y,.823,bright,EDGE,n=21,l=7)
    elif i==99:
        s.pot([(0,0),(35,0),(37,3),(21,23),(41,31),(61,52),(70,117),(66,121),(63,119),(57,57),(36,38),(0,36)],bright,METAL,n=69,l=18,wear=.246)
        a=lin(0,pi,s.res(39,10))
        s.cord(xyz(68*cos(a),0,114+67*sin(a)),3.661,bright,EDGE,12,5,up=Y)
        for z,r in [(116,69),(104,68),(53,61)]:s.ring([0,0,z],r,2.27,brass,EDGE,n=49,l=12)
        for a in lin(0,2*pi,12)[:-1]:
            p=V([cos(a),sin(a),0])
            s.cord([61*p+53*Z,69*p+103*Z],1.35,bright,EDGE,7,3)
    elif i==100:
        # Plan view of a perforated stone. The narrow end carries a short tether.
        a,v=np.meshgrid(lin(0,2*pi,s.res(76,23)),[0,.01,.04,.091,.21,.46,.78,.89,.96,.99,1.])
        t=clip((v-.008)*1.01)
        r=23+(131+65*cos(a)+24*cos(3*a))*t
        x=-73+r*cos(a);y=(23+91*t)*sin(a)*(1+.39*t*cos(a))
        for j in (-1,1):
            z=j*(26+18*clip(14*v)*clip(13*(1-v))+2*sin(5*a))
            s.grid(ROCK,xyz(x,y,z),a*103,v*154,stone*.73)
        for m in [0,-1]:
            s.grid(ROCK,xyz(x[m],y[m],V([[-26],[26]])),a[m]*103,V([[-26],[26]]),stone*.68)
        for j in (-1,1):
            q=V([[-75,4*j,0],[-77,5*j,43],[-125,6*j,42],[-155,8*j,9],[-156,8*j,-21],
                 [-124,7*j,-42],[-71,6*j,-46],[-75,4*j,0]])
            s.cord(q,7.5,fiber,REED,9,4,up=Y)
        loop(s,[-167,0,-12],36*X,22*Y,7.,wood,REED)
        for x in (-131,-117):loop(s,[x,0,44],16*Y,13*Z,5,wood,REED)

def fields(s):
    i=s.idx
    if i in (92,93):
        axe=i==92
        branch(s,[[0,0,0],[17,2,0],[221,6,0],[411,0,0],[449,0,0]],[16,21,14,15,16],oak)
        s.cord([[17,2,0],[97,4.1,0],[164,4,0]],[21,19,18],walnut,POLISH)
        s.cord([[424,44,0],[424,31,0],[424,15,0],[424,-19,0],[424,-33,0]],
               [21,18,17,20,17],steel,IRON,17,7)
        if axe:
            t,a=np.meshgrid(lin(-1,1,s.res(31,12)),[.0,.45,.917,1.])
            x=423+t*(17+46*a)-16*a
            y=-17-a*(97-26*t*t)
            z=16*(1-.976*a)
            for j in (-1,1):
                s.grid(IRON,xyz(x,y,j*z)[:3],x[:3],y[:3],steel)
                s.grid(EDGE,xyz(x,y,j*z)[2:],x[2:],y[2:],bright)
                sl=0 if j==-1 else -1
                q=xyz(x[:,sl],y[:,sl],z[:,sl])
                s.grid(IRON,V([q,q*[1,1,-1]]),q[:,1],V([[-1.],[1.]]),steel)
        else:
            s.box([427,-53,0],[34,53,38],steel,IRON,.231)
            s.box([427,-81,0],[36,6,39],bright,EDGE)
            s.cord([[425,36,0],[412,52,0],[368,73,0]],[18,15,.95],steel,IRON,12,5,.561)
        for j in (10,32,89,138):
            s.ring([j,3,0],21,2,fiber,REED,n=18,l=9,axes=V([Y,Z,X]))
    elif i==94:
        s.cord([[0,0,0],[75,0,0],[353,0,0],[461,0,0],[563,0,0],[606,0,0]],
               [9,18,31,34,17,.66],wood,WOOD,17,7,.517)
        s.cord([[32,0,0],[125,0,0],[171,0,0]],[15,24,26.76],oak,POLISH,15,7,.53)
        for x in (368,404):loop(s,[x,0,0],33*Y,15.1*Z,2.14,leather)
    elif i==95:
        branch(s,[[0,0,0],[45,0,0],[408,0,0],[540,0,0]],[21,26,21,23],oak)
        s.cord([[42,0,0],[211,231,0],[272,336,0],[332,391,0]],[21,23,32,41],wood,WOOD,13,6,.592,up=Y)
        s.cord([[361,-8,0],[361,21,0],[212,235,0]],8,fiber,REED)
        for x in range(340,382,12):loop(s,[x,0,0],26*Y,24*Z,6,fiber,REED)
    elif i==96:
        s.cord([[0,0,0],[22,0,0],[109,0,0],[151,0,0]],[9.4,7.,5.,6.5],patina,METAL,16,7)
        s.cord([[0,0,0],[5,0,0]],6.,steel,IRON,14,6)
        s.cord([[132,-24,1],[132,24,1]],5.1,brass,METAL)
        for j in (-2,-1,0,1,2):
            s.cord([[132,j*12,0],[145,j*13,3],[157,j*14,9],[164,j*14,12]],[4.25,3.25,2.7,.63],patina,METAL,12,5)
