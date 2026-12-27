"""Seven numeric recipes. All positions in metres, Z up and Y north."""
from pathlib import Path
import json,math
from schedule import bake,ROOT
import numpy as np
from PIL import Image,ImageDraw


def lamp(kind,p,scale=1):
    return dict(kind=kind,xyz=p,scale=scale)


CLOCK=[1.,5.39,7.45,12.,17.85]
DEFAULT=dict(date='0030-04-07',lat=31.8,lon=35.2,seconds=8,fps=24,dust=.15)
# eye, focus, horizontal field in degrees
def shot(set_name,eye,target,angle,hour,until,**opts):
    return dict(**DEFAULT,room=set_name,camera=[eye,target,angle],hour=hour,
                rate=(until-hour)*3600*24/191,**opts)


SHOTS={
 'court':shot('court',[-.88,-5.63,2.06],[0,1.73,1.33],62,6.12,9.26,
              lamps=[lamp('oil-lamp',[-1.45,1.025,1.14]),lamp('oil-lamp',[2.29,3.17,1.21])]),
 'leaves':shot('leaves',[-.72,-2.48,1.88],[.0,.1,.785],52,9.38,9.44,
               screens=[dict(kind='leaves',size=4.75,xyz=[1.22,-.679,2.22],normal=[.79,-.39,.56],
                             amplitude=.026,phase=.51,speed=.54),
                        dict(kind='leaves',size=5.56,xyz=[1.88,-1.,2.84],normal=[.79,-.39,.56],
                             amplitude=.019,phase=2.7,speed=.715,variant=2)]),
 'coast':shot('bay',[-99,-175,77],[5,79,18],66,8.68,8.89,
              screens=[dict(kind='band',size=1000,xyz=[263,-71,210],speed=.41)]),
 'moon':shot('bay',[-80,-130,48],[30,76,12],64,22.43,22.49,
             screens=[dict(kind='gap',size=970,xyz=[217,-167,210],speed=.45)]),
 'window':shot('window',[-1.92,-2.36,1.58],[.73,.98,.98],78,15.94,18.414,
               dust_box=[[-2.26,-1.7,.08],[2.3,2.00,2.47]],dust_count=840),
 'lamps':shot('lamps',[-.26,-2.18,1.35],[0,.09,1.07],43,22.23,22.23,
              lamps=[lamp('oil-lamp',[-.338,-.186,.876]),lamp('candle',[.435,-.076,1.076]),
                     lamp('coals',[.639,.04,.883]),lamp('torch',[-.812,.502,1.377],.35)]),
 'steps':shot('steps',[2.56,-8.92,6.19],[.14,.41,.66],60,14.71,16.64),
}


def leaflet(size,seed):
    rng=np.random.default_rng(seed)
    r=rng.uniform
    screen=Image.new('L',(size,size))
    draw=ImageDraw.Draw(screen)
    def pt(q):
        return tuple(q*size)
    def twig(q,ang,length,level):
        direction=np.array([math.cos(ang),math.sin(ang)])
        normal=np.array([-direction[1],direction[0]])
        prev=q
        side=1 if r()<.5 else -1
        for j in range(1,6):
            t=j*.2
            b=q+length*(direction*t+normal*.17*t*t)
            draw.line([pt(prev),pt(b)],fill=255,width=max(1,round(size*length*(.042-.022*t))))
            side*=-1
            if level>0:
                twig(b,ang+side*r(.32,1.33),length*r(.27,.59),level-1)
            else:
                for k in range(2):
                    a=ang+side*r(.35,1.69)
                    d=np.array([math.cos(a),math.sin(a)])*r(.019,.051)
                    v=np.array([-d[1],d[0]])*r(.137,.29)
                    points=[b+d*u+v*(.16*u*u+s*math.sin(u*math.pi)**.82)
                            for s in [-1,1] for u in np.linspace(0,1,8)[::s]]
                    draw.polygon(list(map(pt,points)),fill=255)
                    side*=-1
            prev=b
        if level>0:twig(b,ang+r(-.5,.5),length*.613,level-1)
    for j in range(8 if seed==31 else 5):
        p=np.array([r(-.035,.97),r(-.04,1.02)])
        twig(p,r(-2.,1.45),r(.17,.37),2)
    return screen


def clouds(size,kind):
    rng=np.random.default_rng(411)
    y,x=(np.indices((size,size),dtype='f')+.5)/size-.5
    noise=np.zeros_like(x)
    for i in range(7):
        n=6*2**i
        noise+=np.asarray(Image.fromarray(rng.standard_normal((n,n),dtype='f')).resize((size,size),Image.Resampling.BICUBIC))*(.52**i)
    a=np.abs(x+.33*y+.024*noise) if kind=='band' else np.hypot(x,y)+.021*noise
    width=.044 if kind=='band' else .088
    q=np.clip((a-width+.043)/.086,0,1)
    return Image.fromarray(np.uint8((q*q*(3-2*q))*(220 if kind=='band' else 245)))


def write():
    (ROOT/'recipes').mkdir(exist_ok=True)
    for name,s in SHOTS.items():
        (ROOT/'recipes'/(name+'.json')).write_text(json.dumps(s,indent=2)+'\n')
        (ROOT/'work'/(name+'.json')).write_text(json.dumps(bake(s),separators=(',',':'))+'\n')
        print('light',name,flush=True)
    for i,hour in enumerate(CLOCK):
        s=dict(SHOTS['court'],hour=hour,rate=0,seconds=1/24)
        (ROOT/'work'/f'clock{i}.json').write_text(json.dumps(bake(s))+'\n')
    for name,seed in [('leaves',31),('leaves2',83)]:
        leaflet(2048,seed).save(ROOT/'maps'/(name+'.png'))
    for key in ('band','gap'):
        clouds(1024,key).save(ROOT/'maps'/(key+'.png'))


if __name__=='__main__':write()
