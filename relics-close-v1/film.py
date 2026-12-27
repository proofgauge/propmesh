"""Product plates and reproducible lighting sweeps. Run after build.py."""
from build import *
from studio import *
from burn import *
import subprocess,csv,time
folder=ROOT/'work'/'views'
folder.mkdir(exist_ok=True)
films=ROOT/'work'/'movies'
films.mkdir(exist_ok=True)
def exposure(k):return dict(mite=.89,lamp=.918,key=.74,matrix=.594,tapers=.457).get(k,.536)
def picture(k,j,w,h,aa=3,ao=7):
    cfg=setup(k,j,w/h)
    light((-37,-11,-48)[j])
    lamps=[]
    if k=='tapers':
        for kind,v,_ in decode(ROOT/'models/tapers.glb'):
            if kind==14:lamps=flames(v[:,:3])[1]+[0,-.017,.014]
    a=shoot(*cfg,w,h,aa=aa,samples=ao,lights=lamps,exp=exposure(k))
    return a,cfg
def photos(keys):
    for k in keys:
        for j in range(3):
            a,cfg=picture(k,j,1140,950,4,10)
            Image.fromarray(a).save(folder/(k+str(j)+'.jpg'),quality=95,subsampling=0)
        print('stills',k,flush=True)
def writefilm(name,w,h,seq):
    args=['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',str(w)+'x'+str(h),'-r','24','-i','pipe:0',
          '-an','-vcodec','libx264','-pix_fmt','yuv420p','-threads','2','-preset','fast','-crf','16','-movflags','+faststart',str(films/(name+'.mp4'))]
    with subprocess.Popen(args,stdin=subprocess.PIPE) as proc:
        for i,a in enumerate(seq):
            assert a.shape==(h,w,3)
            if i in (0,12,24,36,48,59,71,96,119):save(name+'_'+str(i),a)
            proc.stdin.write(a.tobytes())
    assert proc.returncode==0
    print('film',name,i+1,flush=True)
def sweep(k,w,h):
    cfg=setup(k,0,w/h)
    theta=lin(-62.,-32.,71)
    for angle in theta:
        light(angle)
        yield shoot(*cfg,w,h,aa=2,samples=4,exp=exposure(k))
def burn(w,h):
    static=list(decode(ROOT/'models/tapers.glb'))
    textures=bank.copy()
    layers=next(v for k,v,_ in static if k==14)
    offsets,pivots=flames(layers[:,:3])
    target=pivots.mean(0)-[0,0,.031]
    lines=(target+[.09,-1.1,.155],target,22.6,.56)
    for i in range(120):
        t=i/24;level=levels(t)
        a=layers.copy()
        a[:,:3]+=np.einsum('i,ijk->jk',weights(t),offsets)
        lib.start();bank.clear();bank.extend(textures)
        for k,v,f in static:send(k,v if k!=14 else a,f)
        light(-33,*level)
        yield shoot(*lines,w,h,aa=2,samples=4,exp=.228,lights=pivots+[0,-.018,.019])
def movies(keys):
    for k in keys:
        reset()
        if k=='tapers':writefilm('kindle',736,480,burn(736,480))
        else:writefilm('arc-'+k,704,560,sweep(k,704,560))
if __name__=='__main__':
    if 'photos' in sys.argv:photos([k for k in sys.argv[2:] if k in names] or names)
    else:movies(sys.argv[1:] or ['tapers','chalice','solidus','sherd','denarius'])
