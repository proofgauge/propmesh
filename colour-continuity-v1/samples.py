"""Original illustrated test scenes. No fonts or external images are needed."""
from PIL import Image,ImageDraw
from pathlib import Path
from math import sin,cos,pi
import random
from pixels import *
from continuity import table,KEY,PATCH

GROUPS=[('arcade','day','window','clear'),('arcade','night','oil','quiet'),
        ('coast','dusk','sun','warm'),('coast','day','sun','clear'),
        ('court','night','moon','cool'),('court','dusk','window','quiet')]

def picture(group,seed,w=640):
    rng=random.Random(seed);H=w*9//16
    location,hour,lamp,_=GROUPS[group]
    night=hour=='night'
    coast=location=='coast'
    shift=rng.randint(-19,19)
    # A study in flat painted planes, with large folds and three independently lit grounds.
    s=w/640
    im=Image.new('RGB',(w,H))
    b=ImageDraw.Draw(im)
    def poly(c,*pts):
        b.polygon([(round(x*s),round(y*s)) for x,y in pts],fill=c)
    def line(c,width,*pts):
        b.line([(round(x*s),round(y*s)) for x,y in pts],fill=c,width=max(1,round(width*s)),joint='curve')
    def oval(c,x,y,a,d):
        b.ellipse([round((x-a)*s),round((y-d)*s),round((x+a)*s),round((y+d)*s)],fill=c)
    def rect(c,x1,y1,x2,y2):b.rectangle([round(x1*s),round(y1*s),round(x2*s),round(y2*s)],fill=c)
    for j in range(H):
        t=min(1,j/(.638*H))
        u=(65,130,177) if hour!='dusk' else (132,112,162)
        v=(222,222,193) if hour!='dusk' else (250,183,112)
        b.line((0,j,w,j),tuple(round(a*(1-t)+b*t) for a,b in zip(u,v)))
    if night:
        for _ in range(45):
            oval('#ecf0d9',rng.randint(1,638),rng.randint(4,109),.56,.56)
    oval('#fbecbd',510,99,20 if not night else 13,20 if not night else 13)
    for j in range(3):
        pts=[(i,156+j*23+14*sin(.029*i+j*1.376)+10*cos(.052*i-.3*j)+rng.uniform(-3,3)) for i in range(0,651,10)]
        poly(['#97a4a5','#687f81','#476366'][j],(0,270),*pts,(650,270))
    rect('#5d8890',0,196,640,290)
    for i in range(186):
        x=rng.randint(0,640);y=rng.randint(197,289)
        line(rng.choice(['#91b1b1','#3d676a','#739897','#e1c9a4']),1,(x,y),(x+rng.randint(3,41),y))
    for x,y,scale in [(430+shift*.36,212,.84),(546,223,.57)]:
        poly('#443a32',(x-21*scale,y),(x+26*scale,y-2),(x+18*scale,y+4),(x-14*scale,y+6))
        line('#493d34',2,(x,y),(x,y-scale*62))
        poly('#eed7ae',(x+2,y-scale*57),(x+2,y-5),(x+29*scale,y-10))
        poly('#c39359',(x-3,y-scale*44),(x-20*scale,y-4),(x-1,y-5))
    rect('#a27248',0,276,640,360)
    for i in range(7):line('#7d5439',2,(i*128-118,360),(i*91+21,276))
    for y in (282,298,325,354):line('#cc9861',2,(0,y),(640,y))
    rect('#64513f',0,253,640,267);rect('#cda476',0,246,640,254)
    for i in range(15):
        x=49*i
        rect('#80603f',x,267,x+8,276)
    if not coast:
        rect('#795b43',0,0,315,360)
        rect('#987456',580,0,640,360)
        rect('#87694f',310,0,595,18)
        for sign in [-1,1]:
            for j in range(12):
                a=j*pi/24
                def arch(rr,t):return (451+sign*rr*cos(t),144-rr*sin(t))
                poly(rng.choice(['#c9a37c','#ae855d','#b9916c']),arch(129,a),arch(129,a+.128),arch(187,a+.133),arch(187,a))
        for j in range(9):
            rect('#836044',0,j*43,275,j*43+1)
            line('#634a3b',1,((j%2+1)*92,j*43),((j%2+1)*92,j*43+42))
        for x in [303,598]:
            rect('#b49065',x-17,128,x+17,327)
            rect('#855e44',x-11,128,x-7,327);rect('#d1aa76',x+4,128,x+11,327)
            for i in [0,1,2]:
                rect(['#78533a','#b99265','#e8c08b'][i],x-25-i*3,135-i*7,x+25+i*3,141-i*7)
            rect('#8b6542',x-24,316,x+24,357)
        if location=='court':
            for x in range(333,574,29):
                rect('#2d4840',x,220,x+18,246)
                for j in range(7):
                    oval('#48725a',x+rng.randint(-12,11),220+rng.randint(-16,17),6,9)
    else:
        poly('#93613c',(0,0),(60,0),(33,360),(0,360))
        line('#4a3830',5,(38,62),(317,17),(639,4))
        for x in range(36,315,48):
            poly('#bd7040',(x,56-x*.14),(x+29,51-x*.14),(x+16,85-x*.14))
    x=207+shift
    umber='#482a23';ink='#231b20';skin=['#bd774d','#925439','#d59261'][group%3]
    shade=['#925134','#733721','#aa5833'][group%3]
    gold='#e8a46b'
    def face(c,*pts):poly(c,*[(u+x,v) for u,v in pts])
    face('#304845',(-181,360),(-145,290),(-62,237),(32,235),(122,285),(158,360))
    face('#1f3135',(-181,360),(-145,290),(-72,246),(-80,360))
    face(shade,(-42,175),(23,179),(31,240),(-4,286),(-65,236))
    face(skin,(-53,98),(-14,68),(43,75),(64,117),(65,133),(79,159),(66,164),(65,198),(42,225),(9,220),(-35,189))
    face('#d79563',(31,83),(53,93),(64,123),(51,117))
    face(shade,(-46,102),(-11,124),(-23,145),(-6,187),(17,214),(-2,207),(-47,176))
    face(ink,(-79,114),(-68,77),(-29,49),(21,51),(52,67),(71,91),(52,95),(6,90),(-23,113),(-30,161),(-42,141),(-55,191),(-74,184))
    for j in range(12):
        xx=x-64+j*10;yy=82-24*sin(pi*j/13)
        oval(ink if j%3 else '#352520',xx,yy,17,16)
    oval(shade,x-41,153,13,21)
    oval(umber,x-42,154,7,12)
    face(umber,(2,127),(16,118),(44,119),(49,125),(18,124))
    face('#f4d8b2',(12,140),(31,133),(45,137),(33,143),(17,143))
    oval('#3b2924',x+34,138,5,6);oval('#eddbb5',x+35,136,1,1)
    line(ink,3,(x+11,140),(x+29,133),(x+45,136))
    line(umber,2,(x+67,163),(x+54,163),(x+53,161))
    face('#372324',(-36,162),(-11,184),(11,190),(40,183),(59,193),(66,178),(73,209),(53,239),(19,236),(-17,212))
    face('#692f29',(26,183),(35,179),(61,182),(51,188),(37,188))
    line('#efa77a',1,(x+35,182),(x+55,184))
    for i in range(12):line('#53332b',2,(x-15+i*6,197+i%3*4),(x-4+i*5,215+i%4*4))
    face('#b6a185',(-71,219),(-9,257),(53,237),(67,261),(18,311),(-102,266))
    face('#e7dcc3',(-67,213),(2,255),(58,237),(50,269),(-5,286),(-78,245))
    face('#9a856b',(-91,247),(-22,274),(53,253),(79,284),(27,302),(-53,307))
    face('#e1d5bb',(-91,242),(-38,268),(12,287),(55,278),(32,300),(-47,292))
    face('#c18646',(-149,290),(-90,250),(-30,321),(-4,360),(-29,360),(-99,280))
    for i in [0,11]:line('#e1b061',3,(x+77+i,276),(x+110+i,360))
    if lamp=='oil' or not coast:
        oval('#633c2a',483,315,49,13)
        oval('#c08045',482,306,43,14)
        oval('#584238',479,302,26,7)
        line('#3c2420',4,(482,302),(482,291))
        if lamp=='oil':
            poly('#ffe6a3',(478,291),(473,280),(482,265),(488,282),(485,291))
    a=linear(np.asarray(im,dtype='f')/255.)
    yy,xx=np.mgrid[:H,:w].astype('f')/s
    shading=.851+.15*np.sin(xx/185+yy/244)+.081*np.sin(xx/95-yy/101)
    a*=np.maximum(.64,shading)[...,None]
    if hour=='dusk':a*=[.86,.585,.392]
    if night:
        a*=[.094,.164,.296]
        if lamp=='oil':
            gain=np.exp(-((xx-386)**2+(yy-275)**2)/62011)[...,None]
            a*=1+gain*[5.71,1.62,.26]
            a+=np.exp(-((xx-482)**2+(yy-282)**2)/213)[...,None]*[.65,.23,.046]
    a*=np.random.default_rng(seed).normal(1,.019,(H,w,1)).astype('f')
    def region(left,top,width,height):return ' '.join(f'{t:.7f}' for t in (left/640,top/360,width/640,height/360))
    return np.clip(a,.0002,.926),[region(x+5,149,31,23),region(x-35,239,25,14),region(395,55,73,43)]

def changed(a,group,kind,rng):
    # Different from the inverse model. RGB gains and toe compression are applied successively.
    sign=rng.choice([-1,1])
    if kind=='ok':return a
    ev=0.;w=0.;lift=0.
    if kind=='drop':ev=-rng.uniform(.29,.461)
    if kind=='rise':ev=rng.uniform(.342,.486)
    if kind=='tint':w=sign*rng.uniform(.128,.209)
    if kind=='toe':lift=rng.uniform(.0067,.012)
    if kind=='mix':
        ev=sign*rng.uniform(.211,.314)
        w=rng.choice([-1,1])*rng.uniform(.121,.184)
        lift=rng.uniform(.003,.007)
    if kind=='face':
        a=a.copy();a[:,:int(a.shape[1]*.452)]*=.174
    if kind=='burn':ev=1.73
    v=a*np.float32(2**ev)
    v=v*np.array([2**w,2**(-.025*w),2**(-w)],'f')
    return (v+lift*np.clip(1-v,0,1)**2).astype('f')

def samples(dest=Path('work/inputs'),width=640):
    dest=Path(dest)
    dest.mkdir(parents=True,exist_ok=True)
    rules=[];sheet=[];gold=[]
    fields=['id','file',*KEY,*PATCH]
    for j,group in enumerate(GROUPS):
        for k in range(3):
            sid=f'base{j}{k}'
            a,marks=picture(j,413+j*17+k,width)
            write(dest/(sid+'.png'),a,None,8)
            rules.append([sid,sid+'.png',*group,*marks])
    randomizer=random.Random(916)
    tags=['drop','rise','tint','toe','mix']*8+['ok']*30
    randomizer.shuffle(tags)
    tags+=['face','burn']+['drop','tint','mix','ok','ok','ok']*19+['rise','ok','tint','ok']
    assert len(tags)==190
    for i,tag in enumerate(tags):
        sid='s%03d'%(i+1)
        # Adjacent takes share a location. References have separate seeds and poses.
        group=(i//4+3*(i//24))%len(GROUPS)
        seed=5847+i*17
        a,marks=picture(group,seed,width)
        ext='.exr' if i%4==2 else '.png'
        x=changed(a,group,tag,randomizer)
        depth=32 if ext=='.exr' else 8
        write(dest/(sid+ext),x,None,depth)
        if i<70:write(dest/('target'+sid+ext),a,None,depth)
        sheet.append([sid,sid+ext,*GROUPS[group],*marks])
        gold.append([sid,tag,group,seed])
    for path,entries in [('anchors',rules),('sequence',sheet)]:table(dest/(path+'.csv'),fields,entries)
    table(dest/'truth.csv',['id','tag','group','seed'],gold)

if __name__=='__main__':samples()
