"""Household models, one GLB per item and detail level."""
from pathlib import Path
import sys,argparse,math
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root/'src'))
from kitchen import Shape,kitchen,CAT
from toolshelf import build
from export import save

def generate(item,age,seed,far,size,out,patina=False):
    if not (1<=item<=len(CAT) and 0<=age<=1 and math.isfinite(size) and size>0 and seed>=0):
        raise ValueError('number, age, seed or size out of range')
    s=Shape(item,age=age,seed=seed,far=far)
    s.patina=patina
    if item>40:
        from domestic import other
        other(s)
    elif not kitchen(s):build(s)
    out.parent.mkdir(parents=True,exist_ok=True)
    return save(s,out,size)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('items',nargs='*',type=int)
    p.add_argument('--patina',action='store_true')
    p.add_argument('--age',type=float,default=.63)
    p.add_argument('--size',type=float,default=1.)
    p.add_argument('--seed',type=int,default=17)
    p.add_argument('--out',type=Path)
    p.add_argument('--lod',choices=['near','far','both'],default='both')
    a=p.parse_args()
    for idx in a.items or range(1,len(CAT)+1):
        path=a.out or (root if not a.patina and (a.age,a.size,a.seed)==(.63,1.,17) else root/'work'/'custom')
        for lod in (['near','far'] if a.lod=='both' else [a.lod]):
            f=path/lod/f'{idx:02}.glb'
            count=generate(idx,a.age,a.seed,lod=='far',a.size,f,a.patina)
            print(lod,idx,count,f.stat().st_size,flush=True)
