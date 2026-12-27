from chase import *
from coins import GOLD,SILVER
GILT=V([.861,.534,.197])

def niche():
    d=Die(-42,42,94,179,660)
    def line(p,w,h):d.pen(p,w,h)
    d.arc(0,142,37,31,0,pi,2.46,1.83,60)
    d.arc(0,142,33,27,0,pi,.91,1.,60)
    for t in lin(.048,pi-.048,42):
        line([(36*cos(t-.018),142+30*sin(t-.018)),(38.6*cos(t+.021),142+32.6*sin(t+.021))],.59,2.43)
    for a in [-1,1]:
        x=a*38.6
        line([(x,101),(x,141)],4.24,1.93)
        for z in np.arange(104,138,3.36):
            line([(x-3.6,z-1.32),(x+3.63,z+1.89)],.856,2.46)
        for z,w in [(138,5),(144,6),(102,5.2)]:
            line([(x-w,z),(x+w,z)],1.06,2.1)
        line([(x-4,142),(x+4,142)],2.17,1.62)
    # Deep parts of the repousse, then the chasing on top.
    d.ellipse(0,152,13,13,.871)
    d.arc(0,152,12.81,12.74,0,2*pi,.84,1.679)
    d.ellipse(0,149,7.42,10,3.33)
    d.arc(0,151,7.6,7.8,-.41,pi+.41,1.26,2.24)
    d.arc(0,151,6.31,5.3,.22,pi-.24,.63,3.09)
    d.ellipse(.36,128,14.92,15.52,2.42)
    line([(-.54,107),(0,128)],11,2.28)
    for i in [-1,1]:
        line([(1.21*i,151),(2.98*i,151.8),(4.91*i,151.32)],.595,3.81)
        d.ellipse(i*3.14,149.79,.94,.761,3.97)
        d.ellipse(i*6.95,148.63,.83,1.997,2.21)
        line([(i*5.3,110),(i*5.47,102)],4.,2.4)
        line([(i*4.11,101),(i*8.6,99.01)],2.47,2.9)
        line([(i*8.811,137),(i*11.42,127),(i*12.94,104)],2.04,1.74)
        for j in range(4):
            x=i*(1.07+2.41*j)
            line([(x*.58,127),(x*.915,117+j*.361),(x*1.194,104.3)],.701,2.815)
    line([(0,151.62),(-.67,147.21),(.415,147.2)],.752,4.04)
    line([(-1.74,145),(1.46,145.21)],.472,3.36)
    line([(-10.44,136),(1.38,130),(10.88,137)],.932,3.32)
    line([(-7,140),(1.91,133.61),(7.82,139)],.776,2.946)
    line([(-11,135),(-16.61,124),(-5.27,132)],3.94,2.91)
    line([(-14.03,125),(-5,133)],1.12,3.49)
    line([(11.23,135),(15.14,122.1),(4.53,124.39)],3.93,2.73)
    line([(4.25,124.39),(-1.08,124.22)],1.93,3.34)
    for j in range(3):
        line([(-5.07+j*1.51,131),(-5.13+j*1.83,136.11-j*.21)],.612,3.76)
        line([(-7.,116+j*3),(.41,112+j*2.68),(9.8,124+j*1.12)],.64,3.01)
    return d
def chalice(s):
    s.pot([(.02,.04),(37,0),(40,.49),(40.5,1.6),(39,3.44),(36.5,4.15),(33,8),(31,9),(27,10),(21,12),
            (17,16),(14,22),(11.5,30),(10.1,39),(9,45),(9.61,50),(10,53),(9,55),(10,69),
            (9,72),(8,78),(8.1,83),(12,87),(21,90),(15,94),(.01,94)],SILVER,EDGE,128,wear=.16)
    s.pot([(8,46),(11,47),(11,49),(12,51),(15.2,55),(16.46,60),(16.1,63),(14.3,67),(11,70),
           (10.32,71),(11,73.1),(10,74),(8,74)],GILT,EDGE,124,wear=.16)
    for z,r,r0 in [(4.41,36.8,1.73),(9,30.04,.92),(42,10.14,.82),(46.11,10.67,1.1),(75.23,8,.933),(88,17,1.29)]:
        s.ring([0,0,z],r,r0,GILT,EDGE,n=136)
    for t in lin(0,2*pi,20)[:-1]:
        q=lin(0,pi,19)
        a=t+.141*sin(q)+.081*cos(q)
        r=11.1+5.02*sin(q)
        s.cord(xyz(r*cos(a),r*sin(a),60-9.5*cos(q)),.87+.586*sin(q),GILT,EDGE,n=9)
    for t in lin(0,2*pi,66)[:-1]:
        a=t+lin(-.046,.046,5)
        r=lin(37.61,32.13,5)
        s.cord(xyz(r*cos(a),r*sin(a),lin(4.64,8.8,5)),.876,GILT,EDGE,7)
    z0=90
    a,z=np.meshgrid(lin(-pi,pi,1422),lin(z0,198.61,267))
    radius=np.sqrt(1-((np.minimum(z,169)-169)/81)**2)*77.29-.056*clip((z-181)/13)*(z-181)
    profile=niche()
    x=((a+pi/6)%(pi/3)-pi/6)*74.3
    marking=profile(x,z)
    # Repeat only the architectural surround on the sides. Individual emblems.
    j=np.rint(a*3/pi).astype(int)
    emblem=Die(-38,38,94,178,560)
    emblem.pen([(0,108),(0,161)],3.61,3.4)
    emblem.pen([(-17,142),(17,142)],3.6,3.3)
    for u,v in [(0,107),(0,161),(-17,142),(17,142)]:
        emblem.ellipse(u,v,4.7,4.7,3.1)
    alt=(abs(j)==3)&(abs(x)<22)&(z<164)
    marking=np.where(alt,emblem(x,z),marking)
    inc=Die(-81,81,175,199,2130)
    script(inc,s.reading,[0.,188.97],9.04,8.22,.578,1)
    s.letters+=inc.letters
    cut=inc(a*77,z)
    warp=toolmarks(a*76,z,.976)
    hammer=toolmarks(a*76,z,.276,71)
    beading=np.exp(-((z-178.71)/2.29)**2)
    r=radius+marking+(.2*warp+.119*hammer+.21*sin(5*a+z*.047)+.215*cos(7*a))
    r+=beading*(1.04+.371*cos(142*a-z*2.377))-.874*cut
    material=clip(marking*1.618+clip((z-176.2)*1.8)-.049*warp)
    tone=col(SILVER,GILT,material)*clip(.756+.161*hammer+.145*warp+.119*marking-.43*cut)[...,None]
    s.grid(EDGE,xyz(r*sin(a),-r*cos(a),z),a*76,z,tone)
    # Return lip and the silver interior.
    s.pot([(76.12,197.78),(77.77,198),(78.45,198.67),(77.84,199),(75.02,199),(74.66,195),
           (75.72,170),(75.06,159),(70.1,139),(62.7,126),(52,114),(40,105.72),(28,100),(18,97),(.05,96.55)],
           SILVER,METAL,192,wear=.028)
    for z,r in [(176.11,77.61),(181.41,77.5),(196.37,76.51)]:
        s.ring([0,0,z],r,.676,GILT,EDGE,n=281)
def sherd(s):
    # Outline by horizontal sections. Wavy edges and chips on each fracture.
    u,v=np.meshgrid(lin(0,1,431),lin(0,1,384))
    y=v*115
    x0=np.interp(y,[0,12,34,59,101,115],[2,-7,-25,-51,-42,-11])
    x1=np.interp(y,[0,12,34,59,79,93,110,115],[17,21,31,44,51,48,6,-8])
    x=x0+(x1-x0)*u
    x+=.696*sin(.526*y)*cos(3*u)+.216*sin(1.94*y+2*u)+.188*cos(y*2.97-4*u)
    y=y+.421*sin(x*.697)+.264*cos(1.16*x)+.112*sin(3.89*x)
    ink=Die(-49,49,0,116,1145)
    script(ink,'ΠΡΟΜΕΝ',[-6.1,85],8.61,9.42,.681,1,angle=-.081,ink=True)
    script(ink,'ΠΑΝΤΩΝ',[-4.,66.82],8.39,9.64,.696,1,angle=-.074,ink=True,seed=491)
    s.letters+=ink.letters
    n=toolmarks(x,y,.289,17);pits=toolmarks(x,y,.086,1986)
    edge=clip(1.-np.minimum.reduce([u,1-u,v,1-v])*18+ .253*n+.184*pits)
    score=clip(ink(x,y)*1.443)*clip(.879+.115*n+.211*pits)
    claybody=V([.423,.177,.084])
    stain=clip(.26+.254*n+.088*pits+.6*clip(.951-y*.029))
    color=col(col(claybody,[.076,.041,.026],stain),[.713,.368,.178],edge*.648)
    color=col(color,[.021,.011,.007],score)
    z=29-.00771*x*x-.013*y+.18*n+.158*pits-1.54*edge
    front=xyz(x,y,z)
    back=xyz(x,y,z-7.47+.518*n+edge*2-.25*pits)
    s.grid(CLAY,front,x,y,color)
    s.grid(BASE,back[::-1],x[::-1],y[::-1],claybody*.742)
    def surround(q):
        return np.vstack([q[0,:-1],q[:-1,-1],q[-1,:0:-1],q[:0:-1,0],q[0,:1]])
    top,bottom=surround(front),surround(back)
    a,t=np.meshgrid(lin(0,331,len(top)-1),lin(0,1,35))
    side=top[None]*t[...,None]+bottom[None]*(1-t[...,None])
    w=toolmarks(a,6*t,.12,117)
    side[...,:2]+=(sin(pi*t)*w)[...,None]*[.42,.46]
    s.grid(BASE,side,a,t*7,col([.763,.318,.114],[.231,.092,.067],clip(.986*sin(pi*t)**2+.234*w)))
