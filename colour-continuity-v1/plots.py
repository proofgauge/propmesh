"""Dark-on-ivory shot-order graph and full-frame before/after plates."""
from PIL import Image,ImageDraw,ImageFont
from pixels import *
from functools import lru_cache

PAPER='#f6f4ec'
INK='#222e37'
COLOR=['#ba543b','#258278','#577fa1']
@lru_cache(None)
def font(n):
    try:return ImageFont.truetype('DejaVuSans.ttf',n)
    except OSError:return ImageFont.load_default(size=n)

def graph(rows,path):
    im=Image.new('RGB',(2020,1430),PAPER)
    d=ImageDraw.Draw(im)
    def label(x,y,s,c=INK,size=21,anchor='lt'):d.text((x,y),s,c,font(size),anchor=anchor)
    label(64,48,'Colour continuity',size=47)
    label(1950,68,f'{len(rows)} shots    /    sequence order',size=24,anchor='rt')
    d.line((66,127,1951,127),INK,2)
    items=[('Highlights','P95',5),('Average','Mean',slice(0,3)),('Shadows','P05',3),
           ('Skin','sRGB',slice(6,9)),('White cloth','sRGB',slice(9,12)),('Sky','sRGB',slice(12,15))]
    a=np.array([x['v'] for x in rows])
    b=np.array([x['after'] for x in rows])
    xx=np.linspace(280,1938,len(rows))
    stride=max(1,int(np.ceil(len(xx)/16)))
    for j,(name,desc,key) in enumerate(items):
        y=175+j*187
        d.rectangle([280,y,1938,y+146],fill='#fffef9')
        label(65,y+23,name,size=28)
        label(66,y+68,desc,'#5e6c71')
        for i,x in enumerate(xx):
            if i and rows[i]['key']!=rows[i-1]['key']:d.line((x,y,x,y+146),'#e4dfd3',2)
            if i%stride==0 and j==5:label(x,y+159,str(i+1),size=17,anchor='mt')
        for f in (0,.5,1):d.line((280,y+146*f,1938,y+146*f),'#d4d6d5',1)
        for f in [0,1]:label(264,y+146*(1-f),str(f),'#66757b',16,'rm')
        if j<3:
            seq=[q[:,key] for q in (a,b)]
            if j==1:seq=[v @ Y for v in seq]
            series=[(encode(seq[0]),'#b97452',3),(encode(seq[1]),INK,2)]
        else:
            for idx,c in enumerate(COLOR):d.rectangle((66+idx*38,y+107,93+idx*38,y+112),c)
            series=[(v,c,2) for v,c in zip(encode(a[:,key]).T,COLOR)]
        for v,c,w in series:
            prev=None
            for x,h in zip(xx,v):
                if not np.isfinite(h):prev=None;continue
                curr=(x,y+146*(1-h))
                if prev:d.line([prev,curr],c,w)
                if len(xx)<30:d.ellipse((x-2,curr[1]-2,x+2,curr[1]+2),c)
                prev=curr
    for k,s in enumerate(rows):
        c={'grade':'#447e6b','redraw':'#be4228','review':'#db923b'}.get(s['result'])
        if c:d.rectangle((xx[k]-2,1324,xx[k]+2,1340),c)
    label(64,1374,'Luma',size=22)
    label(156,1374,'Input','#b97452');label(253,1374,'Estimated output')
    label(611,1374,'Patches    /    input red, green, blue',size=21)
    label(1292,1374,'Grade','#447e6b');label(1451,1374,'Redraw','#be4228');label(1616,1374,'Review','#be7819')
    label(1952,1374,'0-1','#5e6c71',20,'rt')
    im.save(path)

def plate(s,metric,path):
    p=s['files'][0]
    a,_,_=read(p)
    b=grade(a,s['controls'])
    w,h=800,450
    im=Image.new('RGB',(1680,640),PAPER)
    d=ImageDraw.Draw(im)
    d.text((32,23),'  /  '.join(s['key']).upper(),INK,font(29))
    d.text((1647,23),s['id'],INK,font(27),anchor='ra')
    for i,(q,name) in enumerate([(a,'Input'),(b,'Corrected')]):
        sheet=Image.fromarray(np.rint(encode(q)*255).astype('u1'))
        x=32+i*816
        d.text((x,73),name,'#51696c',font(22))
        im.paste(sheet.resize((w,h),Image.Resampling.LANCZOS),(x,111))
    ev,lift,warm=s['controls']
    d.text((32,585),f'EV  {ev:+.3f}       Lift  {lift if abs(lift)>.00005 else 0:+.4f}       Warmth  {warm:+.3f}',INK,font(24))
    d.text((1648,585),f'Mean dE76  {metric[0]:.2f}   to   {metric[1]:.2f}',INK,font(24),anchor='ra')
    im.save(path)
