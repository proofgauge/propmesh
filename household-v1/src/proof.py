from interior import *
from zipfile import ZipFile,ZIP_DEFLATED
sys.path.insert(0,str(ROOT))
from build import generate
folder=ROOT/'work/proof'
folder.mkdir(parents=True,exist_ok=True)
CLOSE=[1,4,7,8,11,12,13,14,15,16,21,26,30,34,39,40]
def write(name,img):
    Image.fromarray(img).save(folder/(name+'.jpg'),quality=95,subsampling=0)
    print(name,flush=True)

def scenes():
    variants()
    for kitchen in [False,True]:
        for night in [False,True]:
            name=('kitchen' if kitchen else 'table')+('_lamp' if night else '_day')
            write(name,still(night,kitchen,1600,6,17))
def closeups():
    for i in CLOSE:
        write(f'detail_{i:02}',plate(i,1280,960,4,13))

def digit(a,x,y,d):
    # Line segments drawn directly into the margin.
    for j,(u,v,w,h) in enumerate([(1,0,10,2),(10,1,2,9),(10,11,2,9),(1,19,10,2),(0,11,2,9),(0,1,2,9),(1,9,10,2)]):
        if str(j) in ['012345','12','01643','01236','1562','05623','056234','012','0123456','015623'][d]:
            a[y+v:y+v+h,x+u:x+u+w]=[56,48,42]

def sheet():
    W,H=488,338
    a=np.zeros((8*(H+8)+8,5*(W+8)+8,3),'B')+[32,35,36]
    for i in range(1,41):
        x=(i-1)%5*(W+8)+8;y=(i-1)//5*(H+8)+8
        a[y:y+H,x:x+W]=plate(i,W,H,4,8)
        digit(a,x+12,y+11,i//10);digit(a,x+29,y+11,i%10)
    write('index',np.uint8(a))
def variations():
    h=180;w=255
    for page in range(4):
        a=np.full((10*(h+5)+5,3*(w+6)+6,3),37,dtype='B')
        for row in range(10):
            i=10*page+row+1
            for j,(age,seed) in enumerate([(.09,601),(.51,102),(.96,278)]):
                f=ROOT/f'work/v{i}_{j}.glb'
                generate(i,age,seed,False,1.,f)
                x=6+j*(w+6);y=5+row*(h+5)
                a[y:y+h,x:x+w]=plate(i,w,h,2,5,file=f)
                if not j:
                    digit(a,x+6,y+6,i//10);digit(a,x+21,y+6,i%10)
        write(f'wear_{page+1}',a)
def package():
    zipfile=ROOT/'preview/household.zip'
    with ZipFile(zipfile,'w',compression=ZIP_DEFLATED) as z:
        for name in sorted(folder.glob('*.jpg')):z.write(name,name.name)
        for name in ['見方.md','回答.html','手本.md']:z.write(ROOT/name,name)
    print(zipfile.stat().st_size,flush=True)
    assert zipfile.stat().st_size<=25000000
if __name__=='__main__':
    for arg in sys.argv[1:] or ['scenes','sheet','close','wear','pack']:
        {'close':closeups,'scenes':scenes,'sheet':sheet,'wear':variations,'pack':package}[arg]()
