"""Fit, typeset and measure lettering at its final display scale."""
import re
from dataclasses import dataclass
from PIL import ImageFont, features
from fontTools.ttLib import TTFont
from art import *

FPS=24
N=6*FPS
FONTS={'text':'NotoSerif-Regular','cap':'NotoSans-Bold','he':'NotoSerifHebrew-Regular'}
@lru_cache(None)
def charset(f):
    with TTFont(ROOT/'fonts'/(FONTS[f]+'.ttf')) as font:
        return set(font.getBestCmap())
@lru_cache(None)
def face(f,s):
    if not features.check('raqm'):raise RuntimeError('RAQM required')
    return ImageFont.truetype(ROOT/'fonts'/(FONTS[f]+'.ttf'),s*S,layout_engine=ImageFont.Layout.RAQM)

@lru_cache(maxsize=1024)
def lettering(text,f,s):
    if not text.strip() or '\n' in text or len(text)>130 or not 1<=s<=100:
        raise ValueError('one short nonempty string and size 1..100 required')
    for ch in text:
        if ord(ch) not in charset(f):raise ValueError(f'unsupported glyph {ch!r} in {f}')
    font=face(f,s)
    kw=dict(font=font,**({'direction':'rtl','language':'he'} if f=='he' else {}))
    l,t,r,b=font.getbbox(text,**{k:v for k,v in kw.items() if k!='font'})
    m=Image.new('L',(r-l+12,b-t+12))
    ImageDraw.Draw(m).text((6-l,6-t),text,fill=255,**kw)
    l,t,r,b=m.getbbox()
    return m.crop((l,t,r+(r-l)%2,b+(b-t)%2))

def phone(m):
    return m.resize((m.width//S,m.height//S),Image.Resampling.BOX)
@lru_cache(None)
def height(ch,f,s):
    a=np.array(phone(lettering(ch,f,s)))
    v=np.flatnonzero(a.max(axis=1)>=128)
    return int(v[-1]-v[0]+1) if len(v) else 0

def overlap(a,b,margin=0):
    return all(a[i]+0 < b[i+2]+margin and b[i]<a[i+2]+margin for i in (0,1))

def place(w,h,avoid):
    for y in dict.fromkeys([H//2,round(h/2)+12,H-round(h/2)-12]):
        for x in dict.fromkeys([W//2,W-round(w/2)-12,round(w/2)+12]):
            if not any(overlap((x-w/2,y-h/2,x+w/2,y+h/2),v[1:],6) for v in avoid):
                return x,y
    raise ValueError('no safe area for this drawing')

def pace(jobs):
    # Test every window bounded by a release and a deadline, including nested lines.
    rate=0
    for a in {job[0] for job in jobs}:
        for b in {job[1] for job in jobs}:
            if a>=b:continue
            count=sum(n for start,end,n in jobs if a<=start and end<=b)
            rate=max(rate,FPS*count/(b-a))
            if FPS*count>3*(b-a):
                raise ValueError(f'reading time: {count} words from {a/FPS:g} to {b/FPS:g}s exceeds 3/s')
    return rate

lut=np.arange(256,dtype='f')/255
lut=np.where(lut<=.04045,lut/12.92,((lut+.055)/1.055)**2.4)
def lum(img):
    a=lut[img]
    return .05+.2126*a[...,0]+.7152*a[...,1]+.0722*a[...,2]
def contrast(a,b):return np.maximum(a/b,b/a)

@dataclass
class Label:
    text:str
    box:tuple
    color:str
    mask:Image.Image
    start:int
    end:int
    limit:int
    words:int
    height:int
    def show(self,im):
        im.paste(self.color,u(self.box),self.mask)
    def measure(self,bg,fg):
        roi=tuple(slice(self.box[i],self.box[i+2]) for i in [1,0])
        core=np.asarray(phone(self.mask))>=230
        if not np.any(core):raise ValueError(f'insufficient ink {self.text}')
        v=contrast(lum(fg[roi][core]),lum(bg[roi][core])).min()
        if v<=4.5:raise ValueError(f'contrast {v} {self.text}')
        return float(v)

class Board(Pen):
    def __init__(self,cfg,w,h):
        base,marks=backdrop(cfg['bg'],cfg.get('reader'))
        super().__init__(base.copy())
        self.avoid=marks.copy()
        for av in cfg.get('avoid',[]):
            x,y,r,b=av['box']
            if not (0<=x<r<=W and 0<=y<b<=H):raise ValueError('invalid avoid box')
            self.avoid.append((av['kind'],x,y,r,b))
        self.x,self.y=place(w,h,self.avoid)
        self.bounds=(self.x-w/2,self.y-h/2,self.x+w/2,self.y+h/2)
        self.labels=[]
        self.animate=None
    def label(self,text,x,y,s=25,c=INK,f='cap',width=580,start=0,end=N,deadline=None):
        if deadline is None:deadline=end
        if not 0<=start<deadline<=end<=N:raise ValueError('invalid cue times')
        m=lettering(text,f,s)
        ht=min((height(ch,f,s) for ch in text if ch.isalnum()),default=0)
        if ht<=H*.04:raise ValueError(f'small ink {ht}px {text}')
        w,h=m.width//S,m.height//S
        l,t=round(x-w/2),round(y-h/2)
        box=(l,t,l+w,t+h)
        a,b,r,d=self.bounds
        if w>width or l<a or t<b or l+w>r or t+h>d:raise ValueError(f'overflow {text} {w}/{width} {box}')
        for v in self.avoid:
            if overlap(v[1:],box):raise ValueError(f'covers {v[0]}')
        for prev in self.labels:
            if prev.start<end and start<prev.end and overlap(prev.box,box,3):
                raise ValueError(f'collision {prev.text} / {text}')
        n=len(re.findall(r"[A-Za-z]+(?:[’'][A-Za-z]+)*|[0-9]+",text))
        self.labels.append(Label(text,box,c,m,start,end,deadline,n,ht))
    def finish(self):
        self.rate=pace([(a.start,a.limit,a.words) for a in self.labels])
        self.bg=np.array(phone(self.im))
        for i,a in enumerate(self.labels):
            sample=self.im.copy()
            a.show(sample)
            a.ratio=a.measure(self.bg,np.array(phone(sample)))
        return self
    def frame(self,t):
        im=self.im.copy()
        if self.animate:self.animate(Pen(im),t)
        for a in self.labels:
            if a.start<=t<a.end:a.show(im)
        return im
