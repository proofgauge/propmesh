"""Bounds and decode checks on file data, including every non-default test variant."""
import json,struct,sys,io
from pathlib import Path
import numpy as np
from zipfile import ZipFile
from PIL import Image
from build import generate,root,CAT
def verify(file,item,far,size=1.,age=.63,seed=17):
    data=file.read_bytes()
    assert data[:4]==b'glTF' and len(data)==struct.unpack_from('<I',data,8)[0]<=6000000
    l=struct.unpack_from('<I',data,12)[0]
    d=json.loads(data[20:20+l])
    assert d['asset']['extras']==dict(number=item['no'],seed=seed,age=age,size=size,lod='far' if far else 'near')
    def read(id):
        a=d['accessors'][id];b=d['bufferViews'][a['bufferView']]
        typ={5126:'<f4',5123:'<u2',5125:'<u4',5121:'B'}[a['componentType']]
        return np.frombuffer(data,typ,b['byteLength']//np.dtype(typ).itemsize,28+l+b['byteOffset']).reshape(a['count'],-1)
    coords=[];count=0
    for m in d['meshes']:
        for primitive in m['primitives']:
            attr=primitive['attributes']
            p=read(attr['POSITION'])[:,[0,2,1]]*[1000,-1000,1000]
            n=read(attr['NORMAL']);uv=read(attr['TEXCOORD_0']);t=read(attr['TANGENT'])
            assert all(np.isfinite(x).all() for x in [p,n,uv,t])
            assert np.allclose(np.linalg.norm(n,axis=-1),1,atol=1e-5)
            assert np.allclose(np.linalg.norm(t[:,:3],axis=-1),1,atol=1e-5)
            assert abs((n*t[:,:3]).sum(axis=-1)).max()<1e-5
            idx=read(primitive['indices']).reshape(-1,3)
            assert idx.max()<len(p)
            count+=len(idx);coords.append(p)
    assert 0<count<=(3000 if far else 30000),(item['slug'],count)
    points=np.concatenate(coords)
    assert abs(points[:,2].min())<1.e-4
    mm=np.ptp(points,axis=0)
    delta=np.abs(mm/(np.array(item['mm'])*size)-1.)
    selected=[delta['xyz'.index(v)] for v in item['measured']]
    assert max(delta)<.10,(item['slug'],delta)
    return dict(mm=mm.round(3).tolist(),error=round(float(max(selected))*100,4),triangles=count,bytes=len(data))
def aggregate():
    assert len(CAT)==100 and len({o['slug'] for o in CAT})==100
    assert all(x['no']==j and set(x)==set(CAT[0]) for j,x in enumerate(CAT,1))
    out=[]
    for item in CAT:
        for lod in ['near','far']:
            f=root/lod/('%02d.glb'%item['no'])
            out.append(dict(no=item['no'],lod=lod,**verify(f,item,lod=='far')))
    for lod in ['near','far']:
        vals=[q for q in out if q['lod']==lod]
        print('maximum',lod,{k:max(q[k] for q in vals) for k in ['triangles','bytes','error']})
    return out

def extra():
    n=0
    for item in CAT:
        i=item['no']
        for far in (False,True):
            seen=[]
            for age,seed in [(.09,601),(.51,102),(.96,278),(.63,601),(.09,17)]:
                f=root/'work'/'test.glb'
                generate(i,age,seed,far,1.,f)
                rec=verify(f,item,far,1.,age,seed);seen.append(rec['mm'])
                n+=1
            assert len(set(tuple(v) for v in seen))==5
            generate(i,.63,17,far,1.25,f)
            verify(f,item,far,1.25);n+=1
    assert n==1200
    print(n,'additional generation and bounds tests')
def table(out):
    parts=['# 形と大きさの手本','','[メトロポリタン美術館の公開台帳](https://github.com/metmuseum/openaccess) で名称、年代、寸法を調査。一部は所蔵品の公開写真も参照。台帳は CC0、写真は API の isPublicDomain が真のものに限った。数値は台帳から mm に換算し、比較できる方向だけを「照合」に記した。元の題名は短縮した箇所がある。','','X は長辺または横、Y は奥行、Z は高さ。比較時に物の置き方を変えている。例えば柄の長さが記録された物は X に寝かせる。丸い口の径は直交する二方向で確認した。片手杯は柄の無い方向を使う。台帳が一部の寸法のみのとき、残りは形状からの推定値。台帳に年代がない場合、年代未記載とした。誤差は近景と遠景の照合方向での最大絶対値。','','|番号・部品|所蔵番号と品名|年代|基準 X × Y × Z mm|照合|近景の実測 mm|最大差|補足|','|---|---|---|---|---|---|---|---|']
    for i,v in enumerate(CAT):
        a,b=out[2*i:2*i+2]
        parts.append('|{no:02d} {label}|[{accession}](https://www.metmuseum.org/art/collection/search/{met}) {object}|{date}|'.format(**v)+' × '.join(map(str,v['mm']))+'|'+v['measured'].upper()+'|'+' × '.join(f'{x:.2f}' for x in a['mm'])+f"|{max(a['error'],b['error']):.2f}%|{v['notes']}|")
    return '\n'.join(parts)+'\n'
def archive():
    z=root/'preview'/'household.zip'
    assert z.stat().st_size<=25000000
    with ZipFile(z) as f:
        assert f.testzip() is None
        expected={f'pair_{j:02}.jpg' for j in range(1,21)}|{f'change_{j:02}.jpg' for j in range(1,9)}
        expected|={f'detail_{i:02}.jpg' for i in [1,8,11,13,25,27,30,58,60,74]}
        expected|={'forms_1.jpg','forms_2.jpg','courtyard.jpg','回答.html','見方.md','手本.md'}
        expected|={a+'_'+b+'.jpg' for a in ('table','room') for b in ('day','lamp')}
        assert len(f.namelist())==len(expected)==48 and set(f.namelist())==expected
        for n in f.namelist():
            if n.endswith('.jpg'):
                a=Image.open(io.BytesIO(f.read(n)));a.load()
                assert a.width>=760
            else:assert (root/n).read_bytes()==f.read(n)
        print(len(f.namelist()),'files in',z.name,z.stat().st_size,'bytes')
if __name__=='__main__':
    out=aggregate()
    if '--update' in sys.argv:
        (root/'measurements.json').write_text(json.dumps(out,indent=2)+'\n')
        (root/'手本.md').write_text(table(out))
    assert json.loads((root/'measurements.json').read_text())==out
    assert (root/'手本.md').read_text()==table(out)
    if '--extra' in sys.argv:extra()
    if '--models' not in sys.argv:archive()
