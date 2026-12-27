"""Render six-shot boards from the input and the first proposed edit."""
from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
from math import sin,cos,pi
from functools import lru_cache
from cuts import analyse,JP,SIZES
from examples import triptychs
import argparse,random

@lru_cache(None)
def font(size):
    return ImageFont.truetype('NotoSansCJK-Regular.ttc',size,index=0)

def tint(a,b,t):
    return tuple(round(u+(v-u)*t) for u,v in zip(a,b))

def scene(row,kind):
    # Simple procedural sets and profile figures, in a 16:9 illustration frame.
    z=row['light']
    cool=kind==1
    im=Image.new('RGB',(1152,648))
    g=ImageDraw.Draw(im)
    def tone(c):
        return tuple(round(max(0,min(255,v*(.35+z*1.06)))) for v in c)
    def polygon(p,c):g.polygon(p,fill=tone(c))
    def rect(t,c):g.rectangle(t,fill=tone(c))
    def oval(t,c):g.ellipse(t,fill=tone(c))
    def line(t,c,width):g.line(t,fill=tone(c),width=width,joint='curve')
    ink=(26,32,42);dark=(49,60,70);wood=(126,82,58)
    clay=(207,105,57);gold=(250,184,88);sand=(244,204,145)
    a=(73,137,161) if cool else (99,148,153)
    for j in range(648):
        c=tint(a,sand,min(1,j/426))
        line([(0,j),(1152,j)],c,1)
    oval((679,112,841,274),(255,243,186))
    for j in range(3):
        poly=[(x,287+39*j+57*sin(x*.005+j)+29*cos(.011*x+2*j)+6*sin(.04*x)) for x in range(0,1160,6)]
        polygon(poly+[(1156,649),(0,649)],tint((162,178,164),dark,j*.34))
    rng=random.Random(45)
    if kind==1:
        rect((0,371,1152,648),(65,132,145))
        for i in range(170):
            x=rng.randint(0,1152);y=rng.randrange(378,646)
            line([(x,y),(x+rng.randint(8,67),y)],(210,187,140) if 608<x<826 else (123,161,155),rng.randrange(1,5))
        polygon([(88,396),(342,396),(300,422),(138,421)],ink)
        polygon([(186,374),(208,205),(322,371)],sand)
        line([(206,191),(206,401)],ink,5)
    if kind==0:
        rect((0,448,1152,647),(197,155,107))
        for j in range(4):
            rect((j*390-70,21,j*390+20,511),wood)
            line([(j*390+20,21),(j*390+20,507)],sand,7)
        rect((0,0,1152,94),dark)
        for j in range(30):
            x=j*21-20
            oval((x,277+int(35*sin(j)),x+70,412),tint((54,81,66),(127,138,72),rng.random()))
        rect((0,439,1152,498),wood)
    if kind==2:
        if row['place']=='小屋':
            rect((0,0,1152,648),wood)
            for i in range(17):
                line([(i*74,0),(i*74,648)],ink,5)
                line([(i*74+5,0),(i*74+5,648)],clay,4)
            oval((525,53,999,527),gold)
            oval((556,84,968,496),(255,223,147))
            line([(761,70),(761,506)],wood,12)
            line([(539,292),(980,292)],wood,12)
        else:
            oval((525,53,999,527),(250,203,134))
            oval((556,84,968,496),(255,228,162))
            polygon([(0,486),(970,438),(1152,451),(1152,650),(0,650)],dark)
            for i in range(11):
                x=i*122
                line([(x,426),(x,560)],ink,17)
            line([(0,440),(1152,393)],ink,20)
    if kind==0 and row['scale']=='detail':
        rect((0,519,1152,648),wood)
        for i in range(10):
            line([(0,533+i*15),(1152,531+i*15)],ink,2)
        polygon([(0,204),(311,279),(495,351),(391,479),(201,422),(0,400)],sand)
        oval((230,276,504,463),(207,133,83))
        oval((295,247,545,332),(215,145,90))
        polygon([(416,110),(579,535),(795,535),(955,110)],clay)
        polygon([(431,149),(580,532),(689,532),(580,149)],(147,67,48))
        oval((410,55,959,197),gold);oval((438,74,931,172),wood)
        for j in range(12):
            x=505+32*j
            polygon([(x,243),(x+27,243),(x+14,279)],sand)
        line([(519,322),(853,322)],gold,9)
        for j in reversed(range(4)):
            oval((342+j*5,313+j*37,519+int(49*sin(j*.96)),365+j*37),(232-j*9,157-j*8,97-j*5))
        return im
    def figure(x,y,scale,facing,coat):
        def coord(dx,dy):return round(x+facing*scale*dx),round(y+scale*dy)
        def patch(points,c):polygon([coord(*p) for p in points],c)
        def disk(dx,dy,w,h,c):
            xx,yy=coord(dx,dy)
            oval((xx-scale*w,yy-scale*h,xx+scale*w,yy+scale*h),c)
        skin=(213,139,93)
        patch([(-62,24),(42,15),(52,126),(-46,162)],skin)
        patch([(-120,158),(-38,92),(40,118),(97,146),(159,497),(-198,494)],coat)
        patch([(-107,165),(-56,136),(-101,494),(-191,494)],tint(coat,ink,.44))
        patch([(-70,86),(-24,116),(83,115),(48,176),(-51,140)],sand)
        disk(-11,-29,83,101,skin)
        patch([(47,-84),(75,-59),(83,-15),(108,9),(78,20),(68,61),(24,75),(-21,51),(-7,-38)],skin)
        disk(-35,-76,85,81,ink)
        patch([(-120,-46),(-119,-90),(-57,-156),(53,-123),(86,-78),(17,-71),(-27,-21),(-41,55),(-90,77)],ink)
        disk(-12,2,16,23,(239,167,106))
        disk(53,-20,13,7,(246,215,164))
        disk(60,-20,5,6,ink)
        patch([(29,-37),(53,-44),(74,-37),(56,-36),(30,-31)],ink)
        patch([(56,35),(80,31),(70,39)],wood)
        patch([(-104,-87),(44,-113),(77,-97),(-113,-64)],coat)
        if kind==0:
            u={'持つ':186,'渡す':326,'置く':282}[row['action']]
            v={'持つ':114,'渡す':129,'置く':194}[row['action']]
            if row['action']=='置く':rect((0,int(y+(v+83)*scale),1152,648),wood)
            patch([(-16,202),(97,v+83),(u-42,v+31),(u-8,v+80),(108,v+157),(-31,299)],tint(coat,sand,.24))
            patch([(u-68,v),(u+68,v),(u+32,v+84),(u-34,v+84)],clay)
            for j in range(8):
                q=u-40+j*10
                patch([(q,v+27),(q+8,v+27),(q+4,v+36)],sand)
            disk(u,v,72,15,gold);disk(u,v,57,9,wood)
            disk(u-53,v+62,38,20,skin)
            for j in range(3):disk(u-42,v+51+9*j,24,4,(231-j*7,161-j*8,99-j*5))
    side=row['gaze'] or 1
    if kind==1 and row['scale']=='wide':
        figure(327,385,.63,1,clay);figure(812,383,.64,-1,dark)
    else:
        s={'medium':1.13,'wide':.73,'close':1.79,'detail':2.2}[row['scale']]
        x=298 if kind==2 else (421 if side==1 else 705)
        figure(x,round(156+101*s),s,side,clay if row['person']=='A' else (47,85,101))
    return im

def page(folder,k,table):
    import copy
    q=analyse(table)['issues'][0]
    p=q['proposals'][0]
    revised=copy.deepcopy(table)
    op=p['change']
    if 'in_luma' in op:
        revised[-2]['light']=op['out_luma'];revised[-1]['light']=op['in_luma']
    else:revised[-1].update(op)
    assert not analyse(revised)['issues']
    im=Image.new('RGB',(2048,1350),'#f8f5ee')
    g=ImageDraw.Draw(im)
    def text(x,y,s,size=32,c='#192b33'):
        g.text((x,y),s,font=font(size),fill=c)
    text(75,41,f'0{k+1}     '+['広さの変化','視線のつながり','明るさのつながり'][k],54)
    text(1518,64,'CUT   /   '+['SCALE','EYELINE','LIGHT'][k],29,'#607378')
    for j,rows in enumerate((table,revised)):
        y=155+564*j
        color='#974421' if not j else '#176760'
        text(77,y,'変更前' if j==0 else '変更後',34,color)
        label=' '.join(q['reasons'].values()) if not j else p['description']+'   ＋0枚'
        text(257,y+3,label,29)
        for i,r in enumerate(rows):
            x=76+i*640
            if r!=table[i]:g.rectangle((x-7,y+67,x+615,y+423),outline=color,width=5)
            im.paste(scene(r,k).resize((608,342),Image.Resampling.LANCZOS),(x,y+74))
            short=JP[SIZES.index(r['scale'])]
            vis='右' if r['gaze']>0 else '左'
            caption=[short+'    '+r['action'],('全景' if i==0 else r['person']+'    視線 '+vis),'明るさ   '+f"{r['light']:.2f}"][k]
            text(x+1,y+431,f'{i+1:02d}     '+caption,27,color if r!=table[i] else '#34434a')
    g.line([(76,673),(1964,673)],fill='#d5d3c7',width=2)
    text(76,1250,'3枚の順序はそのまま。枠は修正した絵。',26,'#5b6967')
    im.save(folder/f'0{k+1}.png')

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('directory',type=Path)
    out=parser.parse_args().directory;out.mkdir(parents=True,exist_ok=True)
    for i,t in enumerate(triptychs()):page(out,i,t)
