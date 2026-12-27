"""Precompute light tracks outside Blender. Units: metres, UTC hours, lux, candela."""
import argparse,ctypes as ct,json,math
from pathlib import Path
from functools import lru_cache
import numpy as np
from base import fire,orbit

ROOT=Path(__file__).resolve().parent
Y=np.array([.2126,.7152,.0722])
# Ordered presets from fire-v1/src/lens.hpp, at the nominal heights of fire.py.
PRESETS={
    'oil-lamp':(1.24,.0052,[1.,.421,.150]),
    'candle':(1.05*.031/.025,.0076*.031/.025,[1.,.421,.150]),
    'torch':(27.,.069,[1.,.371,.097]),
    'coals':(2.1,.156,[1.,.106,.012])}


@lru_cache(1)
def air():
    f=ct.CDLL(str(ROOT/'work/sky.so')).sky_sources
    f.argtypes=[ct.c_void_p,ct.c_void_p]
    f.restype=None
    return f


@lru_cache(1024)
def daylight(lat,lon,jd,dust):
    data=orbit.at(jd,lat,lon)
    s,m=data['sun'],data['moon']
    top=126000/s['distance_au']**2
    luna=126000*10**(-.4*(m['magnitude']+26.74))
    p=np.array([*s['toward'],*m['toward'],s['diameter_deg'],m['diameter_deg'],top,luna,dust],'f')
    beams=np.empty((3,3),'f')
    air()(p.ctypes.data,beams.ctypes.data)
    result={}
    for src,body,rgb in zip((s,m),('sun','moon'),beams):
        color=rgb/max(1.e-12,float(rgb.max()))
        east,up,north=src['toward']
        result[body]=dict(dir=[east,north,up],rgb=color.tolist(),lux=float(rgb@Y),
            altitude=src['alt_deg'],azimuth=src['az_deg'],diameter=src['diameter_deg'])
    result['moon']['fraction']=m['lit_fraction']
    result['sky']=beams[2].tolist()
    return result


def intensity(source):
    rgb=np.array(source['rgb'])
    return rgb*(source['lux']/max(1.e-12,rgb@Y))


def clamp(x):
    return max(0.,min(1.,x))


def value(a):
    t=clamp(a)
    return t*t*(3-2*t)


def validate(s):
    assert -90<=s['lat']<=90 and -180<=s['lon']<=180 and 0<=s.get('dust',.18)<=1
    assert 0<s['seconds']<=600 and 1<=s.get('fps',24)<=120
    assert s.get('calendar','auto') in ('auto','julian','gregorian')
    assert s.get('gain',1)>0
    for a in s.get('lamps',[]):
        assert a['kind'] in PRESETS and len(a['xyz'])==3 and a.get('scale',1)>0
    for g in s.get('screens',[]):
        assert g['kind'] in ('leaves','band','gap') and g['size']>0
        assert len(g['xyz'])==len(g.get('normal',[0,0,1]))==3


def compute(s,index,count):
    # 'rate' means seconds of astronomical time per second of footage.
    fps=s.get('fps',24)
    time=index/fps
    t=index/max(1,count-1)
    hour=s['hour']+time*s.get('rate',0)/3600
    jd=orbit.midnight(s['date'],s.get('calendar','auto'))+(hour-s.get('utc_offset',s['lon']/15))/24
    result=daylight(s['lat'],s['lon'],jd,s.get('dust',.18))
    lamps=[]
    for k,lamp in enumerate(s.get('lamps',[])):
        kind=lamp['kind']
        cd,radius,rgb=PRESETS[kind]
        factor=fire.power(kind,time,lamp.get('seed',32+13*k))
        lamps.append(dict(xyz=lamp['xyz'],cd=cd*factor*lamp.get('scale',1),kind=kind,
                          radius=lamp.get('radius',radius),rgb=rgb,factor=factor))
    shifts=[]
    for g in s.get('screens',[]):
        speed=g.get('speed',1)
        phase=g.get('phase',0)
        omega=math.tau*speed*time
        amplitude=g.get('amplitude',.018)
        if g['kind']=='leaves':
            a=(.79*math.sin(.203*omega+phase)+.21*math.sin(.391*omega+phase*.63))
            b=(.42*math.sin(.17*omega+phase)+.14*math.cos(.48*omega))
            shifts.append([a*amplitude,b*amplitude,1.])
        elif g['kind']=='band':
            shifts.append([(.5-t)*speed,0.,1.])
        else:
            shifts.append([(.5-t)*speed*.27,0.,.26+value(t)*1.7])
    return dict(frame=index+1,time=time,hour=hour,jd=jd,lamps=lamps,shifts=shifts,**result)


def bake(spec):
    validate(spec)
    count=round(spec['seconds']*spec.get('fps',24))
    frames=[compute(spec,i,count) for i in range(count)]
    return dict(settings=spec,frames=frames)


def save(spec,file):
    file=Path(file)
    file.parent.mkdir(parents=True,exist_ok=True)
    file.write_text(json.dumps(bake(spec),separators=(',',':'),allow_nan=False)+'\n')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('source',type=Path)
    p.add_argument('output',type=Path)
    a=p.parse_args()
    save(json.loads(a.source.read_text()),a.output)
