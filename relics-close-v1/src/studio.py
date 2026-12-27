"""A movable key light and thumb-sized objects. Inputs are the delivered GLBs."""
from shapes import *
import ctypes as C,io,sys
from PIL import Image
lib=C.CDLL(str(ROOT/'work/light.so'))
def ptr(a):return C.c_void_p(a.ctypes.data)
bank=[];texseen=set()
def reset():
    lib.start();bank.clear();texseen.clear()
def send(k,v,f):
    v=np.ascontiguousarray(v,dtype='f');f=np.ascontiguousarray(f,dtype='i')
    bank.extend((v,f));lib.geometry(len(v),len(f),k,ptr(v),ptr(f))
def register(name,data):
    typ,kind=name.split('_')
    index=MAPS.index(typ)*2+(kind=='normal')
    if index in texseen:return
    a=np.asarray(Image.open(io.BytesIO(data)))
    texseen.add(index);bank.append(a);lib.texture(index,len(a),ptr(a))
def decode(file):
    raw=file.read_bytes();size=struct.unpack_from('<I',raw,12)[0]
    d=json.loads(raw[20:20+size])
    def buf(i):
        b=d['bufferViews'][i]
        off=28+size+b['byteOffset']
        return memoryview(raw)[off:off+b['byteLength']]
    def read(i):
        a=d['accessors'][i]
        return np.frombuffer(buf(a['bufferView']),dtype={5126:'f',5123:'H',5125:'I',5121:'B'}[a['componentType']]).reshape(a['count'],-1)
    for im in d['images']:register(im['name'],buf(im['bufferView']))
    for m in d['meshes']:
        pr=m['primitives'][0];a=pr['attributes'];k=NAMES.index(m['name'])
        p=read(a['POSITION']);nv=len(p)
        v=np.zeros((nv,15),'f')
        def ungl(q):return q[:,[0,2,1]]*[1,-1,1]
        v[:,:3]=ungl(p);v[:,3:6]=ungl(read(a['NORMAL']))
        v[:,8:11]=read(a['COLOR_0'])[:,:3]/255.
        v[:,6:8]=read(a['TEXCOORD_0']);t=read(a['TANGENT'])
        v[:,11:14]=ungl(t);v[:,14]=t[:,3]
        f=read(pr['indices']).reshape(-1,3)
        yield k,v,f
def place(i,o=(0,0,0),angle=0,axes=None,far=False,file=None):
    file=file or ROOT/'models'/(i+'.glb')
    a=rot(angle) if axes is None else axes
    cloud=[]
    for k,v,f in decode(file):
        for l in (0,3,11):v[:,l:l+3]=v[:,l:l+3]@a
        v[:,:3]+=o
        cloud.append(v[:,:3]);send(k,v,f)
    return np.vstack(cloud)
def shoot(eye,focus,fov,S,w,h,mode=0,lights=(),aa=2,samples=5,exp=.572):
    cfg=V([*eye,*focus,fov,S,exp,*np.ravel(lights)],'f')
    out=np.empty((h,w,3),'B');lib.commit()
    lib.frame(w,h,aa,samples,mode,len(lights),ptr(cfg),ptr(out))
    return out
def framing(p,angle=-1.21,elev=.521,aspect=1.36,fill=.856):
    O=unit(V([cos(angle)*cos(elev),sin(angle)*cos(elev),sin(elev)]))
    R=unit(np.cross(Z,O));U=np.cross(O,R)
    ext=np.ptp(p,axis=0).max();D=ext*3.23
    uvw=p@V([R,U,O]).T
    c=(uvw.max(0)+uvw.min(0))*.5
    for j in range(2):
        xy=(uvw[:,:2]-c[:2])/(D+c[2]-uvw[:,2:])
        c[:2]+=(xy.min(0)+xy.max(0))*D*.5
    center=c@V([R,U,O])
    fov=np.rad2deg(2*np.arctan(max(np.ptp(xy,axis=0)*[1,aspect])*.5/fill))
    return center+O*D,center,fov,ext
def light(deg=-24,l=1,r=1):
    lib.keylight(C.c_float(np.deg2rad(deg)),C.c_float(l),C.c_float(r))
def view(name,index,p,aspect=1.2):
    flat=name in ('mite','denarius','solidus','sherd','wax','key')
    angle=(-1.571,-1.99,-1.26)[index]
    elev=(1.451,.788,1.432)[index] if flat else (.176,.539,.056)[index]
    if name in ('solidus','denarius','mite') and index==2:angle=-pi/2
    if name=='matrix':elev=[1.45,.739,.106][index];angle=[-pi/2,-.57,-.086][index]
    if name=='lamp':angle=[-1.42,-.87,-1.861][index]
    if name=='chalice':angle=[-1.571,-2.621,-1.571][index]
    return framing(p,angle,elev,aspect,.842)
def setup(name,index,aspect=1.2):
    reset()
    axes=np.diag([-1,1,-1]) if name in ('denarius','mite','solidus') and index==2 else None
    p=place(name,axes=axes,o=(0,0,0 if axes is None else dict(mite=.00155,solidus=.001,denarius=.002)[name]))
    return view(name,index,p,aspect)
def save(name,p):
    Image.fromarray(p).save(ROOT/'work'/(name+'.jpg'),quality=95,subsampling=0)
if __name__=='__main__':
    for name in sys.argv[1:]:
        for j in range(3):
            light((-35,-14,-28)[j])
            save(name+str(j),shoot(*setup(name,j),600,500,aa=3,samples=7))
        print(name,flush=True)
