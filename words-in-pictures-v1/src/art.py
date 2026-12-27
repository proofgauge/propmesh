"""Etched scenes and two-color ornaments. All unscaled coordinates are phone pixels."""
import numpy as np
import math
from math import cos,sin,pi
from PIL import Image,ImageDraw
from pathlib import Path
from functools import lru_cache
ROOT=Path(__file__).resolve().parents[1]
W,H,S=640,360,2
INK='#142b31';SLATE='#234450';DEEP='#10252b';TEAL='#2e5859'
CREAM='#fff4da';GOLD='#f6cb79';RUST='#983c24';RED='#bc5435';MID='#7a6c52';SKY='#a8d5cd'
def rgb(c):return np.array(list(bytes.fromhex(c.lstrip('#'))),dtype=np.float32)
def u(x):return tuple(round(i*S) for i in x)
def points(ps):return [u(p) for p in ps]
def cubic(a,b,c,d,count=36):
    return [tuple((1-t)**3*A+3*t*(1-t)**2*B+3*t*t*(1-t)*C+t**3*D for A,B,C,D in zip(a,b,c,d))
            for t in [i/count for i in range(count+1)]]
class Pen:
    def __init__(self,canvas):self.im=canvas;self.d=ImageDraw.Draw(canvas)
    def line(self,ps,c,w=1):self.d.line(points(ps),c,width=max(1,round(w*S)),joint='curve')
    def poly(self,ps,c):self.d.polygon(points(ps),c)
    def rect(self,x,y,a,b,c):self.d.rectangle(u((x,y,a,b)),fill=c)
    def oval(self,x,y,a,b,c=None,edge=None,w=1):
        self.d.ellipse(u((x-a,y-b,x+a,y+b)),fill=c,outline=edge,width=max(1,round(w*S)))
    def loop(self,x,y,r,c,w=1):self.oval(x,y,r,r,None,c,w)
    def jewel(self,x,y,d,c):self.poly([(x-d,y),(x,y-d),(x+d,y),(x,y+d)],c)
    def ray(self,x,y,r,c,n=24):
        for j in range(n):
            a=j*2*pi/n;i=r*(1.19 if j%2 else 1.41)
            self.line([(x+r*cos(a),y+r*sin(a)),(x+i*cos(a),y+i*sin(a))],c,.93)
    def framed(self,x,y,w,h,bg,edge):
        l=x-w/2;r=x+w/2;t=y-h/2;b=y+h/2
        self.poly([(l+9,t),(r-9,t),(r,t+9),(r,b-9),(r-9,b),(l+9,b),(l,b-9),(l,t+9)],bg)
        for j in [-1,1]:
            for k in [-1,1]:
                a=x+(w/2-6)*j;d=y+(h/2-6)*k
                self.line([(a-16*j,d),(a-6*j,d),(a,d-6*k),(a,d-16*k)],edge,1.1)
    def rule(self,x,y,w,c):
        for j in [-1,1]:self.line([(x+8*j,y),(x+w*j*.5,y)],c,1.14)
        self.jewel(x,y,4.1,c)

def grain(canvas,seed,amplitude=3.2):
    a=np.asarray(canvas);r=np.random.default_rng(seed)
    n=r.standard_normal(a.shape[:2],dtype='f')*amplitude
    n+=r.standard_normal((a.shape[0],1),dtype='f')*.76
    return Image.fromarray(np.clip(a+n[...,None],0,255).astype('uint8'))

def draw_olive(p,x,y,w,angle,ink):
    c,s=cos(angle),sin(angle)
    def tr(a,b):return (x+w*(c*a-s*b),y+w*(a*s+c*b))
    p.line([tr(-.03,.06),tr(.25,-.056),tr(.67,-.072),tr(1,0)],ink,1.56)
    for j in range(9):
        a=.11+j*.091
        b=-.074*sin(pi*a)
        d=(-1)**j*.164
        p.poly([tr(a,b),tr(a+.055,b+d*.62),tr(a+.236,b+d),tr(a+.104,b+d*.31)],ink)
        if j%3==1:p.oval(*tr(a+.128,b-.056),w*.028,w*.043,ink)

def hills(p,base):
    for j,c in enumerate(['#ae7962','#9c5f49','#5c5150','#32454a',INK]):
        ridge=[]
        for x in range(-1,W+8,4):
            y=base+25*j+20*cos(x*.028+.7*j)+16*sin(x*.013+j)+4*cos(x*.103+j)
            ridge.append((x,y))
        p.poly(ridge+[(W+3,H),(-5,H)],c)
        p.line(ridge,'#dda773' if j<2 else '#76665b',.87)
    for x,y in [(21,255),(571,268),(531,261),(621,245)]:
        p.rect(x,y,x+31,y+44,SLATE)
        p.oval(x+15,y,15,10,SLATE)
        p.rect(x+5,y+8,x+9,y+13,GOLD)
    for x in (56,593,618):
        p.poly([(x-9,326),(x-5,245),(x,223),(x+7,247),(x+9,326)],INK)

def actor(p,side):
    # The same coordinate transform emits both the drawing and protected areas.
    def t(x,y):return (x if side=='left' else W-x,y)
    def line(pts,c,w=1):p.line([t(*v) for v in pts],c,w)
    def poly(pts,c):p.poly([t(*v) for v in pts],c)
    def disk(x,y,a,b,c):p.oval(*t(x,y),a,b,c)
    poly([(-12,360),(-8,231),(47,189),(90,176),(126,222),(172,360)],INK)
    poly([(47,172),(38,208),(86,230),(100,159)],'#975234')
    disk(70,133,51,63,'#b6643b')
    poly([(71,90),(111,112),(117,134),(130,153),(120,157),(113,178),(94,197),(72,179)],'#d88652')
    poly([(95,139),(117,131),(130,153),(120,157),(107,156)],'#f0aa70')
    line([(90,131),(100,127),(111,130)],INK,3)
    line([(100,136),(109,136)],INK,2)
    poly([(67,133),(79,151),(95,157),(111,156),(120,163),(109,165),(111,167),(119,167),
          (116,186),(101,206),(72,193),(55,156)],'#452d24')
    disk(56,95,43,31,INK)
    poly([(0,159),(15,87),(41,65),(83,67),(118,92),(104,110),(78,115),(57,154),(42,173),(19,169)],'#533428')
    poly([(-21,203),(4,101),(41,66),(86,69),(116,93),(78,87),(41,128),(34,183),(3,219)],'#9b492f')
    line([(-8,167),(26,94),(63,69),(102,78)],'#bf7447',4)
    line([(-7,203),(10,156),(32,113),(63,87),(97,84),(116,91)],GOLD,2)
    disk(65,139,8,14,'#dc8a51')
    line([(3,212),(36,243),(122,283)],TEAL,11)
    poly([(57,216),(155,241),(178,217),(208,215),(186,298),(143,319),(40,277)],'#efcd8c')
    poly([(153,237),(178,217),(208,215),(186,298),(143,319)],'#b67f4b')
    line([(55,216),(154,241),(178,217),(209,215)],CREAM,4)
    line([(155,241),(143,319)],'#906143',2)
    for j in range(6):line([(78,227+j*6),(139,244+j*6)],'#916345',1.1)
    poly([(142,327),(163,303),(171,282),(188,272),(194,284),(178,308),(171,322)],'#d58a56')
    for j in range(4):line([(166,295+5*j),(190,275+4*j),(196,273+4*j)],'#eca76a',3.2)
    poly([(-4,246),(43,250),(99,291),(165,317),(145,362),(-5,370)],TEAL)
    line([(24,258),(84,302),(154,330)],'#65907a',3.5)
    line([(111,358),(124,328),(136,307)],GOLD,3.5)
    # Short burin strokes run with the fabric, beard and page edges.
    for i in range(10):
        line([(5+2*i,186-5*i),(7+2*i,163-5*i)],'#c37a48',1.1)
        line([(49+3*i,289+2*i),(34+3*i,311+2*i)],SLATE,1.35)
    for i in range(7):
        line([(73+i*5,165+i*.7),(80+i*4,189+i*.8)],'#724332',1.35)
        line([(163-i,243+4*i),(194-i,224+4*i)],'#8c5331',1)
    line([(99,137),(105,137),(110,136)],'#573421',2)
    disk(107,138,1.8,1.5,INK)
    line([(110,155),(114,153),(117,154)],'#9d482b',1.4)
    line([(62,142),(64,133),(68,135)],'#98472a',1.5)
    def bounds(key,x0,y0,x1,y1):
        a,b=t(x0,y0),t(x1,y1)
        return (key,min(a[0],b[0]),y0,max(a[0],b[0]),y1)
    return [bounds('face',13,52,138,213),bounds('hand',119,253,211,346),bounds('book',30,201,217,332)]

@lru_cache(maxsize=6)
def backdrop(style,reader):
    y=np.linspace(0,1,S*H,dtype='f')[:,None,None]
    hi,lo={'sky':('#355d6b','#ffbf77'),'wall':('#704e3e','#bc7953'),
           'earth':('#c28151','#633925'),'paper':('#ead3a2','#bd915e')}[style]
    a=np.broadcast_to(rgb(hi)*(1-y)+rgb(lo)*y,(S*H,S*W,3)).astype('uint8')
    p=Pen(Image.fromarray(a))
    r=np.random.default_rng(142)
    if style=='sky':
        if reader:
            sx=177 if reader=='left' else 463
            p.oval(sx,86,23,23,'#ffde92')
            p.ray(sx,86,28,'#f4ce84',36)
            p.loop(sx,86,31,'#ffdda0')
        for j in range(16):
            a=int(r.integers(0,630));b=int(r.integers(5,201))
            p.line([(a,b),(a+int(r.integers(26,115)),b)],'#beae83',.5)
        hills(p,222)
    elif style=='wall':
        for j in range(6):
            x=-int(r.integers(25,162))
            while x<W:
                w=int(r.integers(127,205));h=j*68
                tone=r.choice(['#9c674c','#a16c53','#915f44','#b78766','#a47250'])
                p.rect(x,h,x+w-2,h+66,tone)
                p.line([(x,h+65),(x,h),(x+w-3,h)],'#dbac79',1)
                for _ in range(29):
                    b=x+int(r.integers(2,w-4));d=h+int(r.integers(5,65))
                    p.line([(b,d),(b+r.uniform(1,8),d-.3)],'#83513c',.57)
                x+=w
        for x in (0,566):
            p.rect(x,0,x+75,H,'#85523b')
            for j in range(6):p.rect(x+4+11*j,26,x+12+11*j,341,'#b98762')
            for yy in (0,21,329,347):p.rect(x-4,yy,x+80,yy+9,'#d4a06b')
    elif style=='earth':
        for i in range(450):
            x,y=r.uniform([0,0],[640,360]);d=r.uniform(2,16)
            p.poly([(x,y),(x+d,y-3),(x+d*1.37,y+d*.24),(x+d*.29,y+d*.44)],r.choice(['#906247','#825037','#b6784a']))
        for j in range(4):draw_olive(p,35+j*156,347,106,-1.165+j*.068,INK)
    elif style=='paper':
        for j in range(11):
            ps=[(x,27*j+13*cos(x*.046+j)+.057*x) for x in range(0,W+4,4)]
            p.line(ps,'#b9905d',.68)
        for x in [9,16,W-9,W-16]:p.line([(x,0),(x,H)],'#936142',1)
        for j in [0,1]:
            for k in range(25):p.jewel(12+616*j,k*15,3.4,'#733c27')
        draw_olive(p,490,320,130,-.86,TEAL)
    marks=actor(p,reader) if reader else []
    return grain(p.im,628,4.4),marks
