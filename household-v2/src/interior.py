from studio import *
from pathlib import Path

def variants():
    sys.path.insert(0,str(ROOT))
    from build import generate
    for i in (3,4,5,6,7,8,11,15,16,20,34):
        for j in (1,2):
            generate(i,[.63,.328,.94][j],(48+i)*j,False,1.,ROOT/'work'/f'{i}_{j}.glb')

def add_set(s):
    for k,parts in s.groups.items():
        if k!=14:
            for ch in ('base','normal'):
                name=MAPS[TEX[k]]+'_'+ch
                register(name,(ROOT/'textures'/('near_'+name+'.jpg')).read_bytes())
        data,f=join(parts)
        v=np.zeros((len(data),15),'f')
        v[:,:11]=data
        v[:,:3]*=.001
        normal=v[:,3:6]
        u=unit(np.cross(Z,normal))
        u[abs(normal[:,2])>.97]=X
        v[:,11:14]=u;v[:,14]=1
        send(k,v,f)

def masonry(s):
    def block(p,d,c=stone,k=ROCK):
        s.box(p,d,c,k,.064,n=4)
    rng=s.r
    # Exterior wall with a timber-lined opening.
    for j in range(10):
        z=102+j*208
        for a,b in ([(-2900,-874),(-271,2830)] if 4<=j<8 else [(-2900,2830)]):
            x=a
            while x<b:
                w=min(b-x,rng.uniform(332,761))
                if b-x-w<200:w=b-x
                block([x+w*.5,1447+rng.uniform(-17,17),z],[w-2,258,207],stone*rng.uniform(.67,1.1))
                x+=w
    for z in [815,1688]:block([-574,1389,z],[924,361,57],wood,WOOD)
    for x in [-888,-256]:block([x,1333,1240],[33,255,813],wood,WOOD)
    for y in np.arange(-2160,1610,446):
        for j in range(8):
            block([-2639+641*j,y,-59],[639,443,118],stone*rng.uniform(.482,.856))
    for j in range(8):
        for i in range(6):
            block([-1454,-1289+j*366,125+i*252],[245,364,249],stone*rng.uniform(.571,1.064))
    for j in range(9):
        for i in range(2):
            block([-471+j*147,830+i*150,142],[148,152,284],earth*rng.uniform(.75,1.131))
    block([114,899,298],[1342,388,32],stone*.536)
    for z in [618,1029]:
        block([552,1116,z],[1154,308,39],wood,WOOD)
        for x in (97,941):
            block([x,1227,z-63],[59,196,114],oak,WOOD)
    for j in range(9):
        block([-1125,1118,64+j*91],[284,207,83],walnut,WOOD)
    for x in [-791,-698,-594,-489,-385,-288]:
        block([x,1358,1241],[19,24,815],oak,WOOD)
    block([-574,1358,1198],[638,28,25],walnut,WOOD)
    for j in range(9):
        block([-1187+289*j,1428,1945],[291,450,131],wood,WOOD)
    # Woven floor runner.
    for j in range(48):
        block([10,-441+j*19,5],[1111,18.9,8],(fiber if j%15>2 else rust)*rng.uniform(.63,.88),REED)
    for sign in [-1,1]:
        for j in range(59):
            y=-441+15.4*j
            s.cord([[sign*552,y,3],[sign*rng.uniform(576,613),y+6,2.3]],2.88,oak,REED,4,3)

def flame(s,p,scale=1):
    a,h=np.meshgrid(lin(0,2*pi,15),lin(0,1,9))
    r=scale*(.16+4.75*sin(pi*h)**.81*(1.27-.86*h))
    s.grid(14,xyz(r*cos(a)+scale*3.6*h*h,r*sin(a),29*scale*h)+V(p)*1000,a,h,sand)
    s.groups[14][-1][0][:,7]=h.ravel()

def still(lit=False,kitchen=False,w=800,aa=1,ao=5):
    reset()
    decor=Shape(0)
    masonry(decor)
    left=place(20,[0,-.16,.011]);right=place(20,[0,.16,.011],pi,file=ROOT/"work/20_1.glb")
    z=left[:,2].max()-.0025
    # No changes to the spacing or size between the two lighting conditions.
    taken=defaultdict(int)
    def prop(i,x,y,z=z,a=0):
        f=None if not taken[i] else ROOT/'work'/f'{i}_{taken[i]}.glb'
        taken[i]+=1
        return place(i,[x,y,z],a,file=f)
    prop(12,-.134,-.153,z,.636)
    prop(13,.068,-.114,z,-.513)
    prop(14,-.219,.049,z,.51)
    prop(9,.014,-.257,z,-.121)
    prop(6,.074,.103,z,.731)
    prop(7,.216,.065,z,.58)
    prop(8,.232,-.071)
    prop(5,-.181,.228,z,-.361)
    prop(11,.203,.224,z,-.46)
    prop(22,-.063,.234,z,.09)
    prop(15,.214,-.206,z,-.325)
    prop(16,-.079,.041,z,.341)
    prop(2,-.062,.129,z,.167)
    for i,x,y,a in [(4,-.891,.587,-.71),(3,-.964,.267,-.75),(19,.887,.489,-.36),
                     (32,-.655,.941,.38),(21,.596,-.181,.17),(17,-1.113,-.112,.82),
                     (25,-.795,-.34,-.261),(27,.78,-.51,1.32),(28,.78,-.741,.198)]:
        prop(i,x,y,0,a)
    prop(1,-.273,.902,.313)
    prop(4,.528,.776,.313)
    prop(3,.127,.923,.313)
    for i,x,zs,a in [(7,.121,.638,.6),(6,.344,.638,.48),(5,.523,.638,0),(10,.814,.638,-.42),
                  (3,.236,1.05,0),(11,.519,1.05,.21),(8,.71,1.05,.51),(16,.854,1.05,.4)]:
        prop(i,x,1.126,zs,a)
    # Set the wood tools on a low block.
    prop(18,-.694,-.111,.019,1.579)
    prop(29,-.921,-.318,.013,1.631)
    prop(34,.713,-.819,.0,2.19)
    prop(34,.559,-.881,.0,2.29)
    prop(15,-1.113,-.112,1.278,.295)
    # A sieve hung upright from the left wall.
    place(10,[-1.324,.568,.971],axes=V([Y,Z,X]))
    decor.cord([[-1313,561,1075],[-1356,561,1075]],6.6,walnut,WOOD)
    lights=[]
    if lit:
        for p in [(.274,-.225,z+.028),(-.033,.057,z+.026),(-1.053,-.093,1.302)]:
            flame(decor,p,1.24)
            lights.append(V(p)+.043*Z)
        lights.append([-.26,.897,.564])
        for j in range(8):flame(decor,[-.261+.082*cos(2.41*j),.912+.092*sin(2.41*j),.423],2.2+.42*j)
    add_set(decor)
    if kitchen:
        eye=[1.29,-2.427,1.398];at=[-.147,.301,.486];fov=56
    else:
        eye=[.478,-.799,1.301];at=[-.005,-.031,.485];fov=45
    return shoot(eye,at,fov,1.1,w,w*5//8,2 if lit else 1,lights,aa,ao,.816 if lit else .668)
if __name__=='__main__':
    variants()
    for k in (False,True):
        for l in (False,True):
            save(('kitchen' if k else 'table')+str(int(l)),still(l,k,800,2,6))
