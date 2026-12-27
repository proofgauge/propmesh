from board import *

def quote(cfg):
    p=Board(cfg,386,224);x,y=p.x,p.y
    light=cfg['bg'] in ('paper','earth')
    bg,ink,edge=(CREAM,INK,RUST) if light else (INK,CREAM,GOLD)
    p.framed(x+1,y+3,386,224,'#563d36',edge)
    p.framed(x,y,386,224,bg,edge)
    for k in [-1,1]:
        draw_olive(p,x+k*169,y-49,68,-.33 if k<0 else pi+.33,edge)
    p.rule(x,y+83,112,edge)
    a,b,d=[round(t*FPS) for t in cfg['times']]
    l,r=cfg['lines']
    p.label(cfg['reference'],x,y-65,23,edge,width=194,start=a,end=d)
    p.label(l,x,y-6,35,ink,'text',354,a,d,b)
    p.label(r,x,y+44,35,ink,'text',354,b,d)
    if cfg.get('keep'):
        word=cfg['keep']
        if word.lower() not in re.findall('[a-z]+',(l+' '+r).lower()):raise ValueError('keep one word from the lines')
        p.label(word,x,y,62,ink,'text',350,d)
    else:p.label(l+' '+r,x,y,37,ink,'text',354,d)
    return p

def parallel(cfg):
    p=Board(cfg,566,292);x,y=p.x,p.y
    p.framed(x,y,566,292,INK,GOLD)
    p.rule(x-173,y-105,120,GOLD);p.rule(x+173,y-105,120,GOLD)
    p.label(cfg['caption'],x,y-105,24,CREAM,width=190)
    rtl=cfg['lang']=='he'
    traces=[]
    for i,(a,b) in enumerate(zip(cfg['source'],cfg['target'],strict=True)):
        s=x+(-115 if i==0 else 115)*(-1 if rtl else 1);e=x+(-115 if i==0 else 115)
        col=(GOLD,SKY)[i]
        p.label(a,s,y-43,51 if rtl else 39,col,'he' if rtl else 'text',230)
        p.label(b,e,y+93,36,col,'text',230)
        pts=cubic((s,y+2),(s,y+35),(e,y+25),(e,y+58))
        traces.append((pts,col))
        p.line(pts,INK,10);p.line(pts,col,2.5)
        for a,b in [pts[0],pts[-1]]:
            if i==0:p.jewel(a,b,5,col)
            else:p.oval(a,b,4,4,col)
    def trace(q,t):
        v=t/72
        pts,col=traces[int(v)]
        i=round((len(pts)-1)*(.5-.5*cos(pi*(v%1))))
        q.oval(*pts[i],6,6,col,INK,1)
        q.loop(*pts[i],8,col,1)
    p.animate=trace
    return p

def timeline(cfg):
    p=Board(cfg,584,288);x,y=p.x,p.y
    p.framed(x,y,584,288,INK,GOLD)
    a,b=cfg['range']
    p.label(cfg['caption'],x,y-111,24,CREAM,width=320)
    for k,l in [(-1,a),(1,b)]:p.label(str(l),x+226*k,y-111,23,SKY,width=80)
    p.line([(x-238,y),(x+238,y)],SKY,1.5)
    for i in range(51):
        u=x-238+476*i/50;h=9 if not i%5 else 3
        p.line([(u,y-h),(u,y+h)],SKY,1)
    stops=[]
    for i,(date,event) in enumerate(cfg['events']):
        if not a<=date<=b:raise ValueError('year outside range')
        k=(-1)**(i+1)
        u=x-238+476*(date-a)/(b-a);v=max(x-204,min(x+204,u))
        stops.append(u)
        p.line([(u,y+13*k),(u,y+24*k),(v,y+34*k)],GOLD,1.5)
        p.oval(u,y,7,7,INK,GOLD,1.7)
        p.jewel(u,y,3,GOLD)
        p.label(str(date),v,y+51*k,28,GOLD,width=152)
        p.label(event,v,y+81*k,23,CREAM,width=160)
    if not stops or len(stops)>6 or sorted(stops)!=stops:raise ValueError('1..6 dates in order')
    p.rule(x,y+119,146,GOLD)
    def highlight(q,t):
        v=t*len(stops)/N
        u=stops[int(v)]
        r=14+2*sin(v*pi)**2
        q.oval(u,y,r,r,RUST,GOLD,2)
        q.ray(u,y,r+2,GOLD,16)
        q.jewel(u,y,8,CREAM)
    p.animate=highlight
    return p

def tree(cfg):
    p=Board(cfg,570,310);x,y=p.x,p.y
    p.framed(x,y,570,310,CREAM,RUST)
    p.label(cfg['caption'],x,y-121,24,RUST,width=340)
    for k in [-1,1]:p.rule(x+k*213,y-121,85,RUST)
    def fork(a,b,c,d):
        y0=(b+d)/2
        p.line([(a,b),(a,y0),(c,y0),(c,d)],TEAL,2)
        p.jewel(a,y0,4,RUST)
    points=[(x,y-64,265),(x-102,y+21,165),(x+133,y+21,165),
            (x-188,y+106,148),(x-16,y+106,161)]
    for i,j in [(0,1),(0,2),(1,3),(1,4)]:fork(*points[i][:2],*points[j][:2])
    for i,(node,(xx,yy,w)) in enumerate(zip(cfg['nodes'],points,strict=True)):
        p.framed(xx,yy,w,48,INK if i==0 else TEAL,GOLD)
        p.label(node,xx,yy,23,CREAM,width=w-19)
    draw_olive(p,x+113,y+122,107,-.45,RUST)
    return p

def icon(p,x,y,name):
    def l(ps,c=INK,w=2):p.line([(x+a,y+b) for a,b in ps],c,w)
    def fill(ps,c=TEAL):p.poly([(x+a,y+b) for a,b in ps],c)
    def box(a,b,r,d,c=INK):p.rect(x+a,y+b,x+r,y+d,c)
    p.oval(x,y,57,57,'#f2d499')
    p.loop(x,y,62,RUST)
    if name=='quill':
        fill([(-17,30),(-13,-2),(-1,-32),(33,-58),(36,-32),(26,-10),(17,-8),(22,-5),(9,11)])
        for j in range(5):l([(19-j*5,-33+j*10),(29-j*5,-32+j*10)],CREAM,1)
        l([(-28,48),(10,-17),(30,-50)],INK,2.6)
        fill([(-42,21),(-21,21),(-14,29),(-15,43),(-48,43),(-48,29)],INK)
        box(-44,14,-19,21,RUST)
    elif name=='press':
        for g in [-34,28]:
            box(g,-44,g+9,46)
            box(g,-43,g+2,41,RUST)
        for h in (-39,-14,-2,-1,27,40):box(-44,h,45,h+6)
        box(-6,-53,7,12,RUST)
        for h in range(-32,-22,4):l([(-6,h),(7,h+3)],GOLD,1)
        box(-21,9,22,15);box(-21,22,22,26,CREAM)
        l([(0,-25),(52,-34)],INK,4);p.oval(x+52,y-34,5,5,RUST)
    elif name=='cart':
        fill([(-52,-28),(36,-28),(26,4),(-37,4)])
        for h in range(-24,2,7):l([(-39,h),(27,h)],GOLD,1)
        l([(-43,5),(31,5),(58,-9)],INK,4)
        for a in (-24,21):
            p.oval(x+a,y+23,20,20,CREAM,INK,3)
            for j in range(10):l([(a,23),(a+18*cos(.2*pi*j),23+18*sin(.2*pi*j))],RUST)
            p.oval(x+a,y+23,4,4,INK)
    elif name=='boat':
        fill([(-56,16),(37,16),(54,7),(39,30),(-39,32)],INK)
        l([(0,-50),(0,24)],INK,3)
        fill([(5,-48),(43,8),(5,9)],RUST)
        fill([(-5,-36),(-7,9),(-40,9)])
        for j in (0,7):l([(-46+8*i,36+j+2*sin(i*1.6)) for i in range(12)],TEAL,2)
    else:raise ValueError('unknown icon')

def compare(cfg):
    p=Board(cfg,554,312);x,y=p.x,p.y
    p.framed(x,y,554,312,CREAM,RUST)
    p.label(cfg['caption'],x,y-121,24,RUST,width=406)
    for k in [-1,1]:p.rule(x+k*209,y-121,82,RUST)
    p.line([(x,y-86),(x,y+119)],RUST,1)
    p.jewel(x,y+13,6,RUST)
    for k,(key,title,body) in zip([-1,1],cfg['sides'],strict=True):
        u=x+k*134
        icon(p,u,y-19,key)
        p.label(title,u,y+69,23,RUST,width=230)
        p.label(body,u,y+111,32,INK,'text',238)
    return p

def shield(cfg):
    p=Board(cfg,585,330);x,y=p.x,p.y
    p.framed(x,y,585,330,INK,GOLD)
    a,b,c,d,e=cfg['nodes']
    pts=[(x-188,y-109),(x+188,y-109),(x,y+111)]
    for i,(xx,yy) in enumerate(pts):
        p.line([(xx,yy),pts[(i+1)%3]],RUST,9)
        p.line([(xx,yy),pts[(i+1)%3]],GOLD,1)
        p.line([(xx,yy),(x,y-10)],SKY,4)
    p.ray(x,y-10,52,GOLD,32)
    for i,(xx,yy) in enumerate(pts):
        w=153 if i!=2 else 176
        h=56 if i!=2 else 72
        p.framed(xx,yy,w,h,CREAM,RUST)
        if i<2:p.label([a,b][i],xx,yy,25,INK,width=w-22)
    p.label(c,x,y+97,24,INK,width=150)
    p.label(d,x,y+125,24,INK,width=150)
    p.oval(x,y-10,59,41,GOLD,CREAM,2)
    p.label(e,x,y-10,27,INK,width=96)
    for j,i in [(0,-109),(-94,1),(94,1)]:
        # Offset the two outer plaques along their sloping paths.
        xx=x+j;yy=y+i
        if j:xx+=math.copysign(43,j);yy-=2
        p.framed(xx,yy,132,37,'#81321f',GOLD)
        p.label(cfg['no'],xx,yy,23,CREAM,width=111)
    for j,i in [(-91,-57),(91,-57),(0,51)]:
        p.framed(x+j,y+i,72,32,TEAL,GOLD)
        p.label(cfg['yes'],x+j,y+i,23,CREAM,width=51)
    for k in [-1,1]:draw_olive(p,x+152*k,y+124,110,-.92 if k>0 else pi+.92,SKY)
    return p

def count(cfg):
    p=Board(cfg,530,290);x,y=p.x,p.y
    p.framed(x,y,530,290,INK,GOLD)
    n=cfg['count'];m=cfg['value']
    if not 1<=n<=24 or type(n)!=int or type(m)!=int or m<1:raise ValueError('integer count 1..24 and positive value')
    p.label(str(n*m),x-154,y-96,48,GOLD,'text',151)
    p.label(cfg['unit'],x+60,y-94,31,CREAM,width=244)
    p.rule(x,y-59,432,GOLD)
    rows=math.ceil(n/8)
    cols=math.ceil(n/rows)
    pos=[]
    for i in range(n):
        r,j=divmod(i,cols)
        a=x+(j-(min(cols,n-r*cols)-1)/2)*min(60,438/cols)
        b=y+16+(r-(rows-1)*.5)*46
        pos.append((a,b))
    def unit(q,a,b,col):
        if cfg['icon']=='person':
            q.oval(a,b-13,5,5,col)
            q.poly([(a-9,b+9),(a-6,b-5),(a,b-7),(a+6,b-5),(a+9,b+9)],col)
            for k in [-1,1]:q.line([(a+k*3,b+9),(a+k*3,b+18)],col,4)
        elif cfg['icon']=='jar':
            for k in [-1,1]:q.oval(a+k*9,b-5,5,6,None,col,2)
            q.poly([(a-6,b-16),(a+6,b-16),(a+5,b-9),(a+10,b-4),(a+9,b+7),(a+4,b+14),(a+5,b+17),
                    (a-5,b+17),(a-4,b+14),(a-9,b+7),(a-10,b-4),(a-5,b-9)],col)
            q.line([(a-7,b),(a+7,b)],INK,2)
        else:raise ValueError('unknown unit')
    p.label(f'{n} GROUPS OF {m}',x,y+110,24,SKY,width=386)
    def reveal(q,t):
        for i,(a,b) in enumerate(pos):
            unit(q,a,b,GOLD if i<=(t-10)*n/108 else '#79a29b')
    p.animate=reveal
    return p

def route(cfg):
    p=Board(cfg,572,300);x,y=p.x,p.y
    p.framed(x,y,572,300,'#f6dfaf',RUST)
    water=cubic((x+21,y-143),(x+132,y-57),(x-151,y+10),(x-23,y+143),80)
    for w,c in [(23,TEAL),(21,'#79aaa5'),(3,'#d6e2bc')]:p.line(water,c,w)
    for k in (-1,1):
        for i in range(3):
            a=x+k*(145+i*39);b=y-k*81+8*sin(i*3.7)
            p.poly([(a-26,b),(a,b-37),(a+31,b)],TEAL)
            p.poly([(a-26,b),(a,b-37),(a+5,b)],'#89996e')
            p.poly([(a-7,b-27),(a,b-37),(a+9,b-26),(a,b-30)],CREAM)
    for j in range(7):
        for k in [-1,1]:
            a=x+k*(121+j*15);b=y-k*81+12+sin(j*2.1)*7
            p.oval(a,b,4,7,TEAL);p.line([(a,b+4),(a,b+11)],INK,1.5)
            p.line([(a-5,b+11),(a+7,b+11)],RUST,1)
    rev=cfg.get('reverse',False)
    for k in [-1,1]:
        a=x+k*189;b=y+k*91
        p.label(cfg['from' if (k<0)!=rev else 'to'],a,b,25,INK,width=149)
    p.framed(x,y-103,159,44,INK,GOLD);p.label(cfg['via'],x,y-103,23,CREAM,width=130)
    p.framed(x,y+101,156,44,INK,GOLD);p.label(str(cfg['distance'])+' KM',x,y+101,24,CREAM,width=130)
    path=cubic((x-189,y-52),(x-153,y+115),(x+77,y-106),(x+189,y+52),404)
    if rev:path=path[::-1]
    for i in range(0,len(path),12):p.line(path[i:i+7],RUST,2.3)
    def travel(q,t):
        i=round((len(path)-2)*(.5-.5*cos(pi*t/(N-1))))
        if i>0:q.line(path[:i+1],RUST,4)
        for a,b in (path[0],path[-1]):
            q.oval(a,b,10,10,CREAM,INK,2);q.oval(a,b,4,4,RUST)
        a,b=path[i];c,d=path[i+1];th=math.atan2(d-b,c-a)
        def poly(l):return [(a+l*cos(th+v),b+l*sin(th+v)) for v in (0,2.42,pi,3.863)]
        pts=poly(16);pts[2]=(a-4*cos(th),b-4*sin(th))
        q.poly(pts,INK);q.line(pts+pts[:1],CREAM,1.6)
    p.animate=travel
    return p

TYPES={fn.__name__:fn for fn in (quote,parallel,timeline,tree,compare,shield,count,route)}
def make(cfg):return TYPES[cfg['kind']](cfg).finish()
