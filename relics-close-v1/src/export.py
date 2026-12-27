"""glTF binary writer. Positions in metres, +Y up. One mesh per surface."""
from shapes import *
def save(model,file,size=1):
    groups=model.fitted(size)
    lod='near'
    total=sum(len(f) for v,f in groups.values())
    assert total<1250000
    data=bytearray()
    D=dict(asset={'version':'2.0','generator':'Relief study'},scene=0,scenes=[dict(nodes=[])],
           nodes=[],meshes=[],accessors=[],bufferViews=[],materials=[],images=[],textures=[])
    def push(key,item):
        D[key].append(item)
        return len(D[key])-1
    def view(raw,target=0):
        desc=dict(buffer=0,byteOffset=len(data),byteLength=len(raw))
        if target:desc.update(target=target)
        data.extend(raw)
        data.extend(bytes(-len(data)%4))
        return push('bufferViews',desc)
    def acc(a,dtype='f',pos=False,motion=False):
        b=np.ascontiguousarray(a,dtype=dtype)
        desc=dict(componentType={'f':5126,'H':5123,'I':5125,'B':5121}[dtype],
            type='SCALAR' if b.ndim==1 else 'VEC'+str(b.shape[1]),count=len(b),
            bufferView=view(b.tobytes(),0 if motion else (34963 if b.ndim==1 else 34962)))
        if dtype=='B':desc.update(normalized=True)
        if pos:desc.update(min=b.reshape(len(b),-1).min(0).tolist(),max=b.reshape(len(b),-1).max(0).tolist())
        return push('accessors',desc)
    cache={}
    def tex(index,channel):
        name=MAPS[index]+'_'+channel
        if name not in cache:
            p=ROOT/'textures'/(lod+'_'+name+'.jpg')
            i=push('images',dict(name=name,mimeType='image/jpeg',bufferView=view(p.read_bytes())))
            cache[name]=push('textures',dict(source=i))
        return cache[name]
    materials={}
    for k,(v,f) in groups.items():
        name=NAMES[k]
        pbr=dict(metallicFactor=METALNESS[k],roughnessFactor=ROUGH[k],
                 baseColorTexture=dict(index=tex(TEX[k],'base')))
        m=dict(name=name,doubleSided=True,pbrMetallicRoughness=pbr,
               normalTexture=dict(index=tex(TEX[k],'normal'),scale=.56 if k in (GLAZE,POLISH) else 1.))
        if k==14:m['emissiveFactor']=[1.,.49,.083]
        if k==16:m['normalTexture']['scale']=.56
        materials[k]=push('materials',m)
        if k==GLASS:
            D['materials'][-1].update(alphaMode='BLEND')
            pbr['baseColorFactor']=[1.,1.,1.,.449]
        cols=np.round(np.column_stack([np.clip(v[:,8:11],0,1),np.ones(len(v))])*255)
        a=dict(POSITION=acc(gl(v[:,:3]),pos=True),NORMAL=acc(gl(v[:,3:6])),COLOR_0=acc(cols,'B'))
        a['TEXCOORD_0']=acc(v[:,6:8])
        # Accumulate surface derivatives per vertex and encode UV handedness.
        va,vb,vc=v[f[:,0]],v[f[:,1]],v[f[:,2]]
        u=vb-va;w=vc-va
        det=u[:,6]*w[:,7]-u[:,7]*w[:,6]
        T=(u[:,:3]*w[:,7:8]-w[:,:3]*u[:,7:8])*np.sign(det)[:,None]
        tang=np.zeros((len(v),3));sign=np.zeros(len(v))
        for i in range(3):
            np.add.at(tang,f[:,i],T)
            np.add.at(sign,f[:,i],np.sign(det))
        N=v[:,3:6].astype(float)
        tang=unit(np.cross(N,np.cross(tang,N)))
        assert np.all(np.linalg.norm(tang,axis=1)>.99), (name, k)
        a['TANGENT']=acc(np.column_stack([gl(tang),np.where(sign<0,-1,1)]))
        idx=acc(f.ravel(),'H' if len(v)<65536 else 'I')
        mesh=push('meshes',dict(name=name,primitives=[dict(attributes=a,indices=idx,material=materials[k])]))
        D['scenes'][0]['nodes'].append(push('nodes',dict(name=name,mesh=mesh)))
        if k==14:
            from burn import flames,weights
            offsets,_=flames(v[:,:3])
            pr=D['meshes'][mesh]['primitives'][0]
            pr['targets']=[dict(POSITION=acc(gl(delta),pos=True)) for delta in offsets]
            D['meshes'][mesh]['weights']=[0.,0.,0.,0.]
            times=np.arange(121)/24
            a0=acc(times,pos=True,motion=True)
            a1=acc(np.array([weights(t) for t in times]).ravel(),motion=True)
            D['animations']=[dict(name='Kindle and extinguish',samplers=[dict(input=a0,output=a1,interpolation='LINEAR')],
                  channels=[dict(sampler=0,target=dict(node=len(D['nodes'])-1,path='weights'))])]
    D['asset']['extras']=dict(number=model.idx,seed=model.seed,age=model.age,size=size,reading=model.reading,mm=model.mm)
    D['buffers']=[dict(byteLength=len(data))]
    j=json.dumps(D,separators=(',',':'),allow_nan=False).encode()
    j+=b' '*(-len(j)%4)
    file.write_bytes(struct.pack('<4s4I',b'glTF',2,28+len(j)+len(data),len(j),0x4e4f534a)+j+
                     struct.pack('<2I',len(data),0x004e4942)+data)
    assert file.stat().st_size<48000000
    return total
