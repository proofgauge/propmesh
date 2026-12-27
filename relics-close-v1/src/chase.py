"""Chasing tools. A stroke is a swept round punch with a selectable cross section."""
from shapes import *
from scipy.ndimage import map_coordinates
import math

class Die:
    def __init__(self,x0,x1,y0,y1,n):
        self.x,self.y=x0,y0
        self.scale=n/(x1-x0)
        self.letters=[]
        self.h=np.zeros((int(np.ceil(self.scale*(y1-y0)))+1,n+1),'f')
    def apply(self,x,y,x1,y1,w,d,rx=0,ry=0,add=False):
        sx=self.scale
        u,v=(x-self.x)*sx,(y-self.y)*sx
        a,b=(x1-x)*sx,(y1-y)*sx
        m,n=(rx or w)*sx,(ry or w)*sx
        u0=max(0,int(min(u,u+a)-m-1));u1=min(self.h.shape[1],int(max(u,u+a)+m+2))
        v0=max(0,int(min(v,v+b)-n-1));v1=min(self.h.shape[0],int(max(v,v+b)+n+2))
        if u0>=u1 or v0>=v1:return
        X=np.arange(u0,u1)[None,:]-u;Y=np.arange(v0,v1)[:,None]-v
        t=clip((X*a+Y*b)/max(1.e-12,a*a+b*b)) if a*a+b*b else 0
        q=clip(1-((X-a*t)/m)**2-((Y-b*t)/n)**2)
        cut=d*q**.793
        f=self.h[v0:v1,u0:u1]
        if add or d<0:f+=cut
        else:np.maximum(f,cut,out=f)
    def ellipse(self,x,y,rx,ry,d,add=False):self.apply(x,y,x,y,0,d,rx,ry,add)
    def pen(self,path,w,d,add=False):
        for (x,y),(a,b) in zip(path,path[1:]):self.apply(x,y,a,b,w,d,add=add)
    def arc(self,x,y,rx,ry,a,b,w,d,n=30):
        t=lin(a,b,n)
        self.pen(np.column_stack([x+rx*cos(t),y+ry*sin(t)]),w,d)
    def __call__(self,x,y):
        return map_coordinates(self.h,[(y-self.y)*self.scale,(x-self.x)*self.scale],order=1,mode='constant')

# Hand-cut strokes in a 6 by 10 cell. No font or photo.
LET={
'A':'003960 1454', 'B':'00094968665404 4463625100', 'C':'58190802105061',
'E':'69090060 0545','G':'5829080210506343','H':'0009 6069 0565',
'I':'3930 1959 1050','L':'090060','M':'0009346960',
'N':'00096069','O':'19180802105062685919','P':'00094968665404',
'R':'00094968665404 3460','T':'0969 3930','V':'093069','Y':'093569 3530',
'Π':'00096960','Ρ':'00094968665404','Ω':'002021120307183958676351414060',
'Α':'003960 1454','Υ':'093569 3530','Ϲ':'58190802105061'
}
for a,b in zip("ΕΗΙΜΝΟΤ","EHIMNOT"):LET[a]=LET[b]
def script(tool,text,center,height,step,width,depth,angle=0,ink=False,seed=6):
    rng=np.random.default_rng(seed)
    for i,letter in enumerate(text):
        if letter==' ':continue
        tool.letters.append(letter)
        q=height/9
        dx=(i-(len(text)-1)/2)*step
        R=rot(angle+rng.uniform(-.084,.067))[:2,:2]
        pos=V(center)+[cos(angle)*dx,sin(angle)*dx]+rng.normal(0,.026,2)*height
        for digits in LET[letter].split():
            p=V(list(digits),float).reshape(-1,2)
            p-=[3,4.5]
            p+=(rng.normal(0,.193 if ink else .084,p.shape))
            p[:,0]*=.871 if ink else .893
            if ink:p[:,0]+=.24*p[:,1]
            p=p@R*q+pos
            for j,(a,b) in enumerate(zip(p,p[1:])):
                rad=width*(rng.uniform(.719,1.26) if ink else rng.uniform(.907,1.12))
                tool.pen([a,b],rad,depth)
            if not ink:
                for i0 in [0,-1]:
                    tool.ellipse(*p[i0],width*1.29,width*.91,depth*.93)

def legend(tool,s,center,radius,start,end,h,w):
    for j,a in enumerate(lin(start,end,len(s)-1)):
        pos=V(center)+radius*V([cos(a),sin(a)])
        script(tool,s[j],pos,h,0,w,.81,angle=a-pi/2,seed=j*11+1)

# Low-frequency dishing, individually struck facets, hairline scratches.
def toolmarks(x,y,period=1.,seed=4):
    rng=np.random.default_rng(seed)
    v=(x/period);u=(y/period)
    h=0
    for n,amp in [(17,.47),(8,.30),(4,.23),(2,.116),(.98,.062),(.46,.032)]:
        a=rng.standard_normal((80,80),dtype='f')
        h+=amp*map_coordinates(a,[u/n,v/n],order=3,mode='grid-wrap')
    return h
