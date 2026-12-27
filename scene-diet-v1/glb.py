"""Minimal glTF 2.0 transport for single-scene, static, embedded GLBs."""
import json,struct
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation

DT={5120:'i1',5121:'u1',5122:'<i2',5123:'<u2',5125:'<u4',5126:'<f4'}
COLUMNS={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}


def unit(x):
    return x/np.maximum(1e-15,np.linalg.norm(x,axis=-1,keepdims=True))


class File:
    def __init__(self,path):
        self.raw=raw=Path(path).read_bytes()
        if len(raw)<28:raise ValueError('Expected GLB')
        magic,v,total,sz,typ=struct.unpack_from('<4sIII4s',raw)
        if magic!=b'glTF' or v!=2 or total!=len(raw) or typ!=b'JSON':raise ValueError('GLB 2 required')
        self.doc=d=json.loads(raw[20:20+sz])
        n,typ=struct.unpack_from('<I4s',raw,20+sz)
        if typ!=b'BIN\0' or n+28+sz!=total:raise ValueError('One embedded BIN chunk required')
        self.buffer=memoryview(raw)[28+sz:]
        if len(d.get('scenes',[]))!=1 or len(d['buffers'])!=1 or 'uri' in d['buffers'][0]:
            raise ValueError('Expected one scene with one embedded buffer')
        if d.get('animations') or d.get('skins') or any('weights' in m for m in d['meshes']):
            raise ValueError('Use a static mesh export without skins or morphs')
        if any('uri' in i for i in d.get('images',[])):raise ValueError('Embed all images')
        if any(a.get('sparse') or 'bufferView' not in a for a in d['accessors']):
            raise ValueError('Expand sparse accessors first')
        if any(x not in ['KHR_lights_punctual','KHR_texture_transform','KHR_mesh_quantization',
                         'KHR_texture_basisu','EXT_texture_webp'] and not x.startswith('KHR_materials_')
                    for x in d.get('extensionsUsed',[])):
            raise ValueError('Unsupported extension. Export uncompressed standard GLB')
        self.cache={}
        self.objects=[]
        self.world={}
        def visit(idx,parent):
            node=d['nodes'][idx]
            if idx in self.world:raise ValueError('Not a tree')
            if 'matrix' in node:
                mat=np.array(node['matrix']).reshape(4,4).T
            else:
                mat=np.eye(4)
                mat[:3,:3]=Rotation.from_quat(node.get('rotation',[0,0,0,1])).as_matrix()*node.get('scale',[1,1,1])
                mat[:3,3]=node.get('translation',[0,0,0])
            w=parent@mat
            self.world[idx]=w
            if 'mesh' in node:
                self.objects.append((idx,node['mesh'],w))
            for j in node.get('children',[]):visit(j,w)
        for k in d['scenes'][0]['nodes']:visit(k,np.eye(4))
        if not self.objects:raise ValueError('No mesh nodes')
        for m in d['meshes']:
            for p in m['primitives']:
                if p.get('mode',4)!=4 or p.get('targets') or p.get('extensions'):
                    raise ValueError('Use uncompressed triangles, without morph targets')
                pos=self.data(p['attributes']['POSITION'])
                if pos.shape[1]!=3 or not np.isfinite(pos).all():raise ValueError('Invalid position')
                if 'indices' in p:
                    f=self.data(p['indices'])
                    if f.dtype.kind!='u' or f.size%3 or f.max()>=len(pos):raise ValueError('Invalid indices')
                elif len(pos)%3:raise ValueError('Invalid triangle count')
                if any(len(self.data(a))!=len(pos) for a in p['attributes'].values()):
                    raise ValueError('Attribute size mismatch')

    def view(self,index):
        b=self.doc['bufferViews'][index]
        start=b.get('byteOffset',0)
        return self.buffer[start:start+b['byteLength']]

    def data(self,index,converted=False):
        if (index,converted) in self.cache:return self.cache[index,converted]
        a=self.doc['accessors'][index]
        b=self.doc['bufferViews'][a['bufferView']]
        dt=np.dtype(DT[a['componentType']])
        c=COLUMNS[a['type']]
        x=np.ndarray((a['count'],c),dtype=dt,buffer=self.view(a['bufferView']),
            offset=a.get('byteOffset',0),strides=(b.get('byteStride',dt.itemsize*c),dt.itemsize))
        if converted and a.get('normalized',False):
            x=np.maximum(-1.,x.astype('f')/float(np.iinfo(dt).max))
        self.cache[index,converted]=x
        return x

    def faces(self,p):
        if 'indices' in p:return self.data(p['indices']).reshape(-1,3)
        return np.arange(len(self.data(p['attributes']['POSITION'])),dtype='u4').reshape(-1,3)

    def triangles(self):
        return sum(len(self.faces(p)) for _,m,w in self.objects for p in self.doc['meshes'][m]['primitives'])


class Writer:
    def __init__(self,base=None):
        self.doc=dict(base or dict(asset={'version':'2.0'},scene=0,scenes=[dict(nodes=[])],
                     nodes=[],meshes=[],images=[],materials=[],textures=[]))
        self.doc['accessors']=[]
        self.doc['bufferViews']=[]
        self.buf=bytearray()

    def block(self,data,**kwargs):
        self.buf.extend(b'\0'*(-len(self.buf)%4))
        i=len(self.doc['bufferViews'])
        self.doc['bufferViews'].append(dict(buffer=0,byteOffset=len(self.buf),byteLength=len(data),**kwargs))
        self.buf.extend(data)
        return i

    def add(self,x,pos=False,index=False,meta=None):
        x=np.ascontiguousarray(x).reshape((-1,1) if index else (len(x),-1))
        props={}
        stride=x.strides[0]
        if not index and stride%4:
            props['byteStride']=stride+(-stride%4)
            buf=np.zeros((len(x),props['byteStride']),'u1')
            buf[:,:stride]=x.view('u1')
        else:buf=x
        view=self.block(memoryview(buf).cast('B'),target=34963 if index else 34962,**props)
        c=next(k for k,v in DT.items() if x.dtype==np.dtype(v))
        a=dict(meta or {})
        a.pop('byteOffset',None)
        a.update(bufferView=view,componentType=c,count=len(x),
                 type='SCALAR' if index or x.shape[1]==1 else 'VEC'+str(x.shape[1]))
        if pos or 'min' in a or 'max' in a:a.update(min=x.min(0).tolist(),max=x.max(0).tolist())
        i=len(self.doc['accessors'])
        self.doc['accessors'].append(a)
        return i

    def save(self,path):
        self.doc['buffers']=[dict(byteLength=len(self.buf))]
        raw=json.dumps(self.doc,separators=(',',':'),allow_nan=False).encode()
        raw+=b' '*(-len(raw)%4)
        self.buf.extend(b'\0'*(-len(self.buf)%4))
        with Path(path).open('wb') as fp:
            fp.write(struct.pack('<4sIII4s',b'glTF',2,28+len(raw)+len(self.buf),len(raw),b'JSON'))
            fp.write(raw)
            fp.write(struct.pack('<I4s',len(self.buf),b'BIN\0'))
            fp.write(self.buf)
