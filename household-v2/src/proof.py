"""Side-by-side views of the actual GLB geometry."""
from display import *
from zipfile import ZipFile,ZIP_DEFLATED
import argparse
sys.path.insert(0,str(ROOT))
from build import generate
folder=ROOT/'work/proof'
folder.mkdir(parents=True,exist_ok=True)
CLOSE=[1,8,11,13,25,27,30,58,60,74]
FORMS=[4,5,8,11,12,13,14,19,21,32]
def write(name,img,q=88):
    Image.fromarray(img).save(folder/(name+'.jpg'),quality=q,subsampling=0 if q>=92 else 2)
    print(name,(folder/(name+'.jpg')).stat().st_size,flush=True)
def panels(first,last):
    for j in range(first-1,last):
        rows=[np.hstack([frame(5*j+i+1,n,560,390,4,8) for n in range(2)]) for i in range(5)]
        write('pair_%02d'%(j+1),np.vstack(rows),86)

def before(old):
    for j in range(8):
        rows=[]
        for i in range(1+j*5,j*5+6):
            path=old/'near'/('%02d.glb'%i)
            rows.append(np.hstack([frame(i,False,404,278,3,6,file=f,before=f is not None) for f in (path,None)]))
        write('change_%02d'%(j+1),np.vstack(rows),86)
def variants5():
    for page in range(2):
        rows=[]
        for i in FORMS[page*5:page*5+5]:
            row=[]
            for j in range(5):
                f=ROOT/f'work/choice_{i}_{j}.glb'
                generate(i,[.63,.19,.84,.46,.96][j],17+j,False,1.,f)
                row.append(frame(i,False,318,232,3,6,file=f))
            rows.append(np.hstack(row))
        write(f'forms_{page+1}',np.vstack(rows),89)
def detail():
    for i in CLOSE:
        write(f'detail_{i:02}',frame(i,i in (11,30,60),1280,896,6,15),93)
def scenes():
    variants()
    write('courtyard',courtyard(),87)
    for night in [False,True]:
        write('table_lamp' if night else 'table_day',still(night,False,1520,6,13),92)
        write('room_lamp' if night else 'room_day',still(night,True,1520,6,13),92)
def package():
    zipfile=ROOT/'preview/household.zip'
    with ZipFile(zipfile,'w',compression=ZIP_DEFLATED) as z:
        for name in sorted(folder.glob('*.jpg')):z.write(name,name.name)
        for name in ['見方.md','回答.html','手本.md']:z.write(ROOT/name,name)
    print(zipfile.stat().st_size,flush=True)
    assert zipfile.stat().st_size<=25000000
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('steps',nargs='+',choices=['pairs','before','variants','close','scenes','pack'])
    ap.add_argument('--first',type=int,default=1)
    ap.add_argument('--last',type=int,default=20)
    ap.add_argument('--old',type=Path)
    a=ap.parse_args()
    for cmd in a.steps:
        {'before':lambda:before(a.old),'pairs':lambda:panels(a.first,a.last),'variants':variants5,
         'close':detail,'scenes':scenes,'pack':package}[cmd]()
