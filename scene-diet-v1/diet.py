"""Optimize a static glTF shot for all given camera poses at once."""
import re
import argparse,ctypes as ct,hashlib,io,csv,json,math,time,copy
from collections import defaultdict,Counter
from pathlib import Path
import numpy as np
from PIL import Image
import meshoptimizer as mo
from meshoptimizer._loader import lib
from glb import File,Writer
from sweep import Sweep,bounds

# Set the ABI explicitly. Some Python wheels omit this one declaration.
P=ct.c_void_p
S=ct.c_size_t
lib.meshopt_simplifyWithAttributes.argtypes=[P,P,S,P,S,S,P,S,P,S,P,S,ct.c_float,ct.c_uint,P]
lib.meshopt_simplifyWithAttributes.restype=S


def faces_kept(x,f,views):
    # Work in mesh space. A single union mask protects all instances of this LOD.
    a,b,c=x[f].transpose(1,0,2)
    n=np.cross(b-a,c-a)
    length=np.linalg.norm(n,axis=1)
    plane=(n*a).sum(1)
    mask=np.zeros(len(f),bool)
    for low,high,sun,tag in views:
        mask|=n@sun>=-1e-6*length*np.linalg.norm(sun)
        if tag=='visible':
            # AABB containing every sampled eye in local coordinates
            mask|=np.maximum(n*low,n*high).sum(1)>=plane-.0001*length
        if mask.all():break
    return mask


def reduce_mesh(file,p,f,level,pixels,tolerance):
    x=np.ascontiguousarray(file.data(p['attributes']['POSITION'],True),dtype='f')
    if level==0 or len(f)<24 or tolerance==0:return f,0.
    attrib=[]
    weights=[]
    for sem,w in [('NORMAL',.023),('TEXCOORD_0',.082),('COLOR_0',.061)]:
        if sem not in p['attributes']:continue
        a=file.data(p['attributes'][sem],True)
        attrib.append(a)
        weights.extend([w]*a.shape[1])
    # Relative geometric distance and attributes. Keep open boundaries fixed.
    opts=mo.SIMPLIFY_LOCK_BORDER
    idx=np.ascontiguousarray(f.ravel(),dtype=np.uint32)
    out=np.empty_like(idx)
    err=np.zeros(1,dtype='f')
    settings=dict(options=opts,target_index_count=max(12,int(len(f)*[1,.51,.22][level])*3),
                  target_error=min(.004,tolerance/max(1.,pixels)),result_error=err)
    if attrib:
        attr=np.ascontiguousarray(np.column_stack(attrib),dtype='f')
        count=mo.simplify_with_attributes(out,idx,x,attr,np.float32(weights),**settings)
    else:count=mo.simplify(out,idx,x,**settings)
    if not count or count%3 or out[:count].max()>=len(x):raise ValueError('Invalid reduction')
    return out[:count].reshape(-1,3),float(err[0])


def canonical(file):
    # Hash complete typed streams, not vertex counts or bounding boxes.
    streams={}
    def digest(index):
        if index not in streams:
            a=file.doc['accessors'][index]
            x=file.data(index)
            streams[index]=(a['type'],a['componentType'],bool(a.get('normalized')),
                            hashlib.blake2b(x.tobytes(),digest_size=24).digest())
        return streams[index]
    aliases={}
    representatives=[]
    for i,m in enumerate(file.doc['meshes']):
        groups=[]
        for p in m['primitives']:
            shape=tuple((k,digest(a)) for k,a in sorted(p['attributes'].items()))
            ids=digest(p['indices']) if 'indices' in p else ()
            extra=json.dumps({k:v for k,v in p.items() if k not in ('attributes','indices')},sort_keys=True)
            groups.append((shape,ids,extra))
        key=(tuple(groups),json.dumps({k:v for k,v in m.items() if k not in ('primitives','name')},sort_keys=True))
        representatives.append(aliases.setdefault(key,i))
    return representatives


def cost_tags(node,mesh,mat):
    label=' '.join(x.get('name','') for x in (node,mesh,mat)).lower()
    ext=mat.get('extensions',{})
    out=[]
    if mat.get('alphaMode','OPAQUE')!='OPAQUE' or 'KHR_materials_transmission' in ext:
        out.append('transparent')
    if re.search(r'(?<![a-z])(hair|fur|eyelash)|髪|毛髪',label):out.append('hair')
    if any(k in label for k in ('wool','velvet','fuzz','sheen','起毛','毛織')) or 'KHR_materials_sheen' in ext:
        out.append('nap')
    if mat.get('doubleSided'):out.append('two_sided')
    return out


ADVICE={'transparent':'遠景で抜きの重なりを減らし、葉の輪郭は小さな面で作る。透過と影は再比較する。',
        'hair':'遠い房は束で表し、輪郭の細い毛は寄りの絵だけに残す。',
        'nap':'遠い布の毛羽を粗さと法線に置き換え、縁の逆光を確認する。',
        'two_sided':'閉じた面で表裏が正しい場合だけ片面に切り替える。薄い葉や帆は両面を保つ。'}


def textures(file,writer,demand):
    d=file.doc
    dst=writer.doc
    if not d.get('images'):return []
    wanted=defaultdict(float)
    def visit(x,limit=None):
        if isinstance(x,dict):
            for k,v in x.items():
                if k.endswith('Texture') and isinstance(v,dict) and 'index' in v:
                    tex=d['textures'][v['index']]
                    safe=(k=='baseColorTexture' and not v.get('extensions') and not v.get('texCoord',0))
                    if 'source' in tex:
                        src=tex['source']
                        wanted[src]=max(wanted[src],limit if safe else math.inf)
                    for alt in tex.get('extensions',{}).values():
                        if 'source' in alt:wanted[alt['source']]=math.inf
                else:visit(v,limit)
    for i,m in enumerate(d.get('materials',[])):
        limit=demand.get(i,math.inf)
        if m.get('alphaMode','OPAQUE')!='OPAQUE':limit=math.inf
        visit(m,limit)
    log=[]
    dst['images']=[]
    for i,im in enumerate(d['images']):
        data=file.view(im['bufferView'])
        img=dict(im)
        limit=wanted.get(i,math.inf)
        oldsize=len(data)
        before=after=''
        if im['mimeType'] in ('image/jpeg','image/png'):
            with Image.open(io.BytesIO(data)) as pic:
                w,h=pic.size
                before=after=f'{w}x{h}'
                # Only full octaves. Preserve alpha test, normal and data maps.
                ratio=1
                while min(w,h)/(2*ratio)>=max(64,limit):ratio*=2
                while ratio>1:
                    size=(math.ceil(w/ratio),math.ceil(h/ratio))
                    small=pic.resize(size,Image.Resampling.BOX)
                    # Avoid erasing grain on large reductions. Each additional
                    # octave uses part of the same linear-light contrast budget.
                    check=small.resize((w,h),Image.Resampling.BILINEAR)
                    delta=(np.asarray(check.convert('RGB'),'f')/255)**2.2-(np.asarray(pic.convert('RGB'),'f')/255)**2.2
                    if np.sqrt(np.mean(delta*delta))*math.log2(ratio)>.10:
                        ratio//=2
                        continue
                    out=io.BytesIO()
                    small.save(out,format='PNG')
                    if out.tell()<oldsize:
                        data=out.getvalue()
                        img['mimeType']='image/png'
                        after=f'{size[0]}x{size[1]}'
                    break
        img['bufferView']=writer.block(data)
        dst['images'].append(img)
        log.append(dict(image=i,old=before,new=after,bytes_before=oldsize,bytes_after=len(data)))
    return log


def need(file,p,scale):
    attr=p['attributes']
    if 'TEXCOORD_0' not in attr:return math.inf
    x=file.data(attr['POSITION'],True)
    uv=file.data(attr['TEXCOORD_0'],True)
    f=file.faces(p)
    # Largest singular value of dp / duv over every nondegenerate triangle.
    a,b,c=x[f].transpose(1,0,2)
    u,v,w=uv[f].transpose(1,0,2)
    e,h=b-a,c-a
    r,s=v-u,w-u
    det=r[:,0]*s[:,1]-r[:,1]*s[:,0]
    valid=abs(det)>1e-9
    if not valid.all():return math.inf
    dx=(e*s[:,1,None]-h*r[:,1,None])/det[:,None]
    dy=(h*r[:,0,None]-e*s[:,0,None])/det[:,None]
    p2,q2,pq=(dx*dx).sum(1),(dy*dy).sum(1),(dx*dy).sum(1)
    maximum=np.max(.5*(p2+q2+np.sqrt((p2-q2)**2+4*pq*pq)))
    return float(1.65*scale*np.sqrt(maximum))


def prune_nodes(doc):
    nodes=doc['nodes']
    retained=set()
    def walk(i):
        n=nodes[i]
        kids=[j for j in n.get('children',[]) if walk(j)]
        if 'children' in n:
            if kids:n['children']=kids
            else:del n['children']
        if kids or any(k in n for k in ('mesh','camera','extensions','extras')) or i in keep_empty:
            retained.add(i)
            return True
        return False
    keep_empty=set(doc.pop('_empty'))
    root=doc['scenes'][0]
    roots=[i for i in root['nodes'] if walk(i)]
    renumber={idx:j for j,idx in enumerate(sorted(retained))}
    root['nodes']=[renumber[i] for i in roots]
    for i in retained:
        if 'children' in nodes[i]:nodes[i]['children']=[renumber[j] for j in nodes[i]['children']]
    doc['nodes']=[nodes[i] for i in sorted(retained)]
    return renumber


class Streams:
    """Collect references first. Different detail levels reuse one vertex pool."""
    def __init__(self):
        self.jobs=defaultdict(list)
        self.pool={}

    def queue(self,p,f):
        key=tuple(sorted(p['attributes'].items()))
        item=dict(p)
        self.jobs[key].append((item,f))
        return item

    def store(self,writer,x,index=False,pos=False,meta=None):
        stamp=json.dumps(meta or {},sort_keys=True)
        key=(index,pos,stamp,x.shape,x.dtype.str,hashlib.blake2b(x.tobytes(),digest_size=24).digest())
        if key not in self.pool:
            self.pool[key]=writer.add(x,pos=pos,index=index,meta=meta)
        return self.pool[key]

    def write(self,file,writer):
        for key,primitives in self.jobs.items():
            attrs=dict(key)
            keep=np.zeros(len(file.data(attrs['POSITION'])),bool)
            for item,f in primitives:keep[f]=True
            remap=np.cumsum(keep,dtype=np.uint32)-1
            attributes={}
            for k,a in attrs.items():
                meta={name:v for name,v in file.doc['accessors'][a].items()
                      if name not in ('byteOffset','bufferView','min','max','count')}
                attributes[k]=self.store(writer,file.data(a)[keep],pos=k=='POSITION',meta=meta)
            for item,f in primitives:
                idx=remap[f]
                idx=idx.astype('u1' if idx.max()<255 else 'u2' if idx.max()<65535 else 'u4')
                item.update(attributes=attributes,indices=self.store(writer,idx,index=True))


def save_rows(path,rows):
    if not rows:return
    with path.open('w',newline='') as fp:
        w=csv.DictWriter(fp,fieldnames=rows[0],lineterminator='\n')
        w.writeheader()
        w.writerows(rows)

def optimize(source,track,output,tolerance=.14,detail=225,bake=False):
    begin=time.perf_counter()
    src=Path(source)
    dst=Path(output)
    if dst.resolve()==src.resolve():raise ValueError('Use a new output path')
    if not 0<=tolerance<=2 or detail<=0:raise ValueError('Expected 0..2 px and positive cutoff')
    camera=json.loads(Path(track).read_text()) if not isinstance(track,dict) else track
    file=File(src)
    d=file.doc
    if 'KHR_lights_punctual' in d.get('extensions',{}):
        raise ValueError('Bake a separate directional-only cut without additional punctual lights')
    objects,bb=bounds(file)
    path=Sweep(camera,bb)
    alias=canonical(file)
    writer=Writer(d)
    new=writer.doc
    new['scenes']=copy.deepcopy(d['scenes'])
    new['nodes']=copy.deepcopy(d['nodes'])
    new['_empty']=[j for j,n in enumerate(d['nodes']) if 'mesh' not in n]
    new['meshes']=[]
    loaded=time.perf_counter()
    buckets=defaultdict(list)
    rows={}
    counts=Counter()
    demand=defaultdict(float)
    totals=Counter()
    for i,k,w in file.objects:
        t=time.perf_counter()
        item=new['nodes'][i]
        mesh=d['meshes'][k]
        tag,pixels,ppm=path.classify(*objects[i])
        level=0 if pixels>=detail else (1 if pixels>detail*.36 else 2)
        if camera.get('conservative',False):
            tag='protected'
            level=0
        n=0
        flags=Counter()
        for p in mesh['primitives']:
            num=len(file.faces(p))
            n+=num
            mat=d['materials'][p['material']] if 'material' in p else {}
            for key in cost_tags(item,mesh,mat):flags[key]+=num
        totals.update(flags)
        counts[tag]+=1
        row=rows[i]=dict(node=i,name=item.get('name',str(i)),status=tag,projected_px=round(pixels,3),
                         level=level,mesh_before=k,mesh_after=-1,node_after=-1,tri_before=n,tri_after=0,
                         **{k:flags[k] for k in ADVICE},classify_s=0.,shared_reduce_s=0.)
        if tag=='outside':
            del item['mesh']
        else:
            root=alias[k]
            A=w[:3,:3]
            inverse=np.linalg.inv(A)
            eyes=(path.eye-w[:3,3])@inverse.T
            view=(eyes.min(0),eyes.max(0),inverse @ path.sun,tag)
            buckets[root,level].append((i,pixels,ppm*np.linalg.norm(A,2),view))
        row['classify_s']=time.perf_counter()-t
    if not buckets:raise ValueError('No objects meet this camera and sun')
    classified=time.perf_counter()
    lod=Counter()
    pool=Streams()
    changes=[]
    for (root,level),instances in buckets.items():
        t=time.perf_counter()
        mesh=d['meshes'][root]
        primitives=[]
        pixels=max(v[1] for v in instances)
        scale=max(v[2] for v in instances)
        kept=0
        many=len(instances)
        for p in mesh['primitives']:
            mid=p.get('material',-1)
            mat=d['materials'][mid] if mid>=0 else {}
            f=file.faces(p)
            original=len(f)
            flag=mat.get('alphaMode','OPAQUE')!='OPAQUE'
            if not camera.get('conservative',False) and not mat.get('doubleSided') and not flag:
                x=file.data(p['attributes']['POSITION'],True).astype('d')
                f=f[faces_kept(x,f,[v[3] for v in instances])]
            lod['back']+=(original-len(f))*many
            if not len(f):continue
            old=len(f)
            protected=flag or mat.get('extensions',{}).get('KHR_materials_transmission')
            f,error=reduce_mesh(file,p,f,0 if protected else level,pixels,tolerance)
            lod['simplified']+=(old-len(f))*many
            kept+=len(f)
            primitives.append(pool.queue(p,f))
            if old!=len(f):
                changes.append(dict(mesh=root,level=level,instances=many,material=mid,tri_start=old,
                                    tri_end=len(f),px=pixels,estimated_px=error*pixels))
            if mid>=0 and 'baseColorTexture' in mat.get('pbrMetallicRoughness',{}):
                demand[mid]=max(demand[mid],need(file,p,scale) if level else math.inf)
        j=len(new['meshes'])
        if kept:
            new['meshes'].append(dict(mesh,primitives=primitives))
        elapsed=time.perf_counter()-t
        for i,_,_,view in instances:
            if kept:
                new['nodes'][i]['mesh']=j
                rows[i].update(mesh_after=j,tri_after=kept)
            else:
                del new['nodes'][i]['mesh']
                rows[i]['status']='back'
            rows[i]['shared_reduce_s']=elapsed
    if not new['meshes']:raise ValueError('Only back faces in shot')
    pool.write(file,writer)
    renumber=prune_nodes(new)
    for i,r in rows.items():r['node_after']=renumber.get(i,-1)
    # Approximate front-to-back traversal for opaque nodes. Keep every
    # hierarchy and avoid reordering if transparent sorting is required.
    if not any(m.get('alphaMode')=='BLEND' for m in d.get('materials',[])):
        forward=path.fwd[len(path.eye)//2]
        eye=path.eye[len(path.eye)//2]
        depths={}
        for i in rows:
            if i not in renumber:continue
            c,h=objects[i]
            depths[renumber[i]]=float((c-eye)@forward)
        def near_first(i):return depths.get(i,math.inf)
        new['scenes'][0]['nodes'].sort(key=near_first)
        for n in new['nodes']:
            if 'children' in n:n['children'].sort(key=near_first)
    reduced=time.perf_counter()
    images=textures(file,writer,demand)
    mapped=time.perf_counter()
    dst.parent.mkdir(parents=True,exist_ok=True)
    writer.save(dst)
    save_rows(dst.with_suffix('.items.csv'),list(rows.values()))
    save_rows(dst.with_suffix('.lod.csv'),changes)
    save_rows(dst.with_suffix('.images.csv'),images)
    final=File(dst)
    total=file.triangles()
    final_count=final.triangles()
    assert final_count==sum(r['tri_after'] for r in rows.values())
    stats=dict(tri_before=total,tri_after=final_count,objects_before=len(file.objects),objects_after=len(final.objects),
               meshes_before=len(d['meshes']),distinct_source_shapes=len(set(alias)),meshes_after=len(new['meshes']),
               removed_offscreen=sum(r['tri_before'] for r in rows.values() if r['status']=='outside'),
               backfaces=lod['back'],lod=lod['simplified'],instances=len(final.objects)-len(new['meshes']),
               objects_by_status=counts,original_bytes=src.stat().st_size,final_bytes=dst.stat().st_size,
               resized_images=sum(a['old']!=a['new'] for a in images),
               material_flags={k:dict(triangles=totals[k],objects=sum(r[k]>0 for r in rows.values()),advice=a) for k,a in ADVICE.items()},
               read_s=loaded-begin,classify_s=classified-loaded,reduce_s=reduced-classified,tex_s=mapped-reduced,
               save_verify_s=time.perf_counter()-mapped,seconds=time.perf_counter()-begin)
    assert total==stats['removed_offscreen']+lod['back']+lod['simplified']+final_count
    if bake:
        from draw import Render
        import gc
        start=time.perf_counter()
        model=Render(dst,camera)
        depth=dst.with_suffix('.shadow.npz')
        duration=model.bake(depth)
        save_rows(dst.with_suffix('.bake.csv'),[dict(node=n,shadow_s=dt) for (n,_),dt in zip(model.nodes,duration)])
        stats.update(bake_s=time.perf_counter()-start,shadow_bytes=depth.stat().st_size,seconds=time.perf_counter()-begin)
        Render.current=None
        del model
        gc.collect()
    dst.with_suffix('.report.json').write_text(json.dumps(stats,ensure_ascii=False,indent=2)+'\n')
    return stats


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('source',type=Path)
    p.add_argument('cameras',type=Path)
    p.add_argument('output',type=Path)
    p.add_argument('--error',type=float,default=.14)
    p.add_argument('--detail',type=float,default=225)
    p.add_argument('--bake',action='store_true',help='Also compute a reusable directional shadow map for draw.py')
    a=p.parse_args()
    print(json.dumps(optimize(a.source,a.cameras,a.output,a.error,a.detail,a.bake),ensure_ascii=False,indent=2))
