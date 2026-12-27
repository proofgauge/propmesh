"""Small seamless material swatches. The final tint comes from vertex colours."""
from pathlib import Path
import numpy as np
from scipy.ndimage import map_coordinates
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
MAPS=['clay','grain','stone','reed','linen','oxide','leather','crumb','skin','coal','bone']
def make(idx,side,lod):
    rng=np.random.default_rng(318+idx)
    y,x=np.mgrid[:side,:side].astype('f')/side
    def n(w,h=None,offset=0):
        a=rng.normal(size=(h or w,w)).astype('f')
        return map_coordinates(a,[side*0+(y+offset)*len(a),(x+.135*offset)*w],mode='grid-wrap',order=1)
    def clip(v):return v.clip(0,1)
    r=n(6)+.56*n(13)+.28*n(35)+.176*n(86)
    speck=n(156)+.64*n(287)+.31*n(458)
    dust=rng.normal(size=x.shape)
    pits=clip((speck+.215*r-1.44)*1.8)
    pale=clip((speck-.415*r-1.17)*1.7)
    veins=clip(np.abs(n(5,17,.01*r))-.62)
    band=clip(n(4,137)+.26*dust-.33)
    t=.917+.031*r+.022*dust+.026*speck-.144*pits
    h=.19*r+.09*speck+.073*dust-.71*pits
    base=[1,.962,.922]
    if idx==0:
        h+=.174*n(4,123,.001*r)+.13*n(7,43,.00087*r)
        t+=.051*band-.071*veins+.095*pale-.032*np.abs(n(3,27))
    if idx==1:
        warp=n(5,7)*.018+n(13,4)*.009+r*.0091
        rings=np.sin((y+warp)*np.pi*82+.44*n(3,57))
        grain= .10*rings+.13*n(7,171,.678*warp)+.058*n(11,389,.317*warp)
        t+=grain-.219*clip(-grain*4-1.03)
        h+=2.46*grain+.42*n(4,41,.572*warp)
    if idx==2:
        h+=.49*veins+.456*speck+.28*n(11)
        t+=.112*speck-.104*veins-.107*pits
    if idx==3:
        a=n(7,132,.003*r)+.32*n(33,298)
        t+=.138*a-.16*band
        h+=.233*a-.196*band
    if idx==4:
        u=2*np.pi*(36*x+.035*n(9,7));v=2*np.pi*(40*y+.053*n(7,10))
        w=np.where(np.sin(.5*u)*np.sin(.5*v)>0,np.cos(u),np.cos(v))
        t+=.178*w+.084*n(7,48)+.061*n(39,5)
        h+=w*1.05
    if idx==5:
        h+=.277*n(56)+.272*n(151)-.451*pits
        t+=.112*speck-.194*clip(.62*r+.741*n(49)-.35)-.22*pits
    if idx==6:
        t+=.074*r-.149*clip((.314-abs(n(28,47,.005*r)))*3)
        h+=.347*n(69)-.72*clip((.29-abs(n(14,19,.003*r)))*4)
    if idx==7:
        cavities=clip(2.1*(n(50,51,.006*r)+.35*speck+.23*r-1.14))
        h=h+ .48*n(22)+.43*n(67)-1.67*cavities
        t=t-.399*cavities+.124*n(31)+.076*speck-.122*pits
    if idx==8:
        t+=.046*r-.116*veins+.06*band-.137*pits
        h+=.295*n(97)+.097*speck
    if idx==9:
        h+=1.15*veins+1.31*band
        t+=.169*n(5,38,.003*r)-.433*veins-.36*band
    if idx==10:
        t+=.03*n(11,87,.006*r)
        h*=.42
    rgb=255*t[...,None]*base
    a,b=[(np.roll(h,1,i)-np.roll(h,-1,i))*.42*side/448 for i in (1,0)]
    norm=np.stack([a,b,np.ones_like(x)],-1)
    for suffix,arr in [('base',rgb),('normal',127.5+127.5*norm/np.linalg.norm(norm,axis=-1,keepdims=True))]:
        p=ROOT/'textures'/f'{lod}_{MAPS[idx]}_{suffix}.jpg'
        Image.fromarray(arr.clip(0,255).astype('B')).save(p,quality=91,subsampling=0)
if __name__=='__main__':
    for i in range(len(MAPS)):
        make(i,512,'near');make(i,128,'far')
