import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent/'src'))
from export import *
from coins import money
spec=json.loads((ROOT/'spec.json').read_text())
names=[r[0] for r in spec]
for directory in ('models','work','textures','preview'):(ROOT/directory).mkdir(exist_ok=True)
def make(name='chalice',seed=17):
    i=names.index(name)
    s=Shape(i+1,age=.43,seed=seed)
    s.mm=spec[i][2]
    s.reading=spec[i][5]
    s.letters=[]
    if 2<=i<=4:money(s)
    elif i<=1:
        from vessel import chalice,sherd
        (chalice,sherd)[i](s)
    else:
        from accessories import tapers,matrix,wax,key,lamp
        (tapers,matrix,wax,key,lamp)[i-5](s)
    assert "".join(s.letters)==s.reading.replace(" ","")
    return s
def write(k):
    s=make(k);f=ROOT/'models'/(k+'.glb')
    print(k,save(s,f),f.stat().st_size,flush=True)
if __name__=='__main__':
    for k in sys.argv[1:] or names:write(k)
