"""SSIM with 7x7 local sample moments (valid interior), 8-bit RGB and Y."""
import sys
from scipy.ndimage import uniform_filter
from bench import *


def gray(x):
    return (.2126*x[:,:,0]+.7152*x[:,:,1]+.0722*x[:,:,2]).astype('f')


def ssim(a,b):
    def window(x):return uniform_filter(x,7)[3:-3,3:-3]
    x,y=a.astype('d'),b.astype('d')
    u,v=window(x),window(y)
    k=49/48
    xx=k*(window(x*x)-u*u)
    yy=k*(window(y*y)-v*v)
    xy=k*(window(x*y)-u*v)
    l=(2*u*v+6.5025)/(u*u+v*v+6.5025)
    c=(2*xy+58.5225)/(xx+yy+58.5225)
    return l*c


def quality(a,b):
    channels=[ssim(x,y).mean() for x,y in zip(a.transpose(2,0,1),b.transpose(2,0,1))]
    field=ssim(gray(a),gray(b))
    diff=abs(a.astype('i2')-b)
    row=dict(rgb=np.mean(channels),y=field.mean(),minimum_channel=min(channels),max_code=diff.max(),
             mean_code=diff.mean(),changed=(diff.max(2)>0).mean())
    return row,field


def compare(name):
    rows=[]
    best=-1
    for j in FRAMES:
        a,b=[np.load(WORK/f'{name}-{i}-{j}.npy') for i in [0,1]]
        row,field=quality(a,b)
        row['frame']=j
        rows.append(row)
        # Record both the largest individual pixel discrepancy and the most
        # changed 96x96 contiguous patch by local SSIM loss.
        loss=uniform_filter(1-field,96,mode='constant')
        y,x=np.unravel_index(np.argmax(loss),loss.shape)
        if loss[y,x]>best:
            best=loss[y,x]
            saved=[a,b,j,x+3,y+3]
    a,b,j,x,y=saved
    delta=abs(a.astype('i2')-b)
    peak=np.max(delta,2)
    py,px=np.unravel_index(np.argmax(peak),peak.shape)
    h,w=peak.shape
    marked=np.zeros_like(a)
    marked[:]=[13,17,24]
    marked[:,:,0]=np.clip(13+17*peak,0,255)
    marked[:,:,1]=np.clip(17+peak*3,0,255)
    for array,label in [(a,'before'),(b,'after'),(marked,'diff')]:
        Image.fromarray(array).save(SHOW/f'{name}-{label}.png',compress_level=4)
    from PIL import ImageDraw
    board=Image.new('RGB',(6*192+4*2,2*192+48),(21,24,30))
    draw=ImageDraw.Draw(board)
    for line,(cx,cy) in enumerate([(x,y),(px,py)]):
        l,t=min(w-192,max(0,cx-96)),min(h-96,max(0,cy-48))
        for i,(img,label) in enumerate([(a,'Before'),(b,'After'),(marked,'Difference')]):
            region=Image.fromarray(img[t:t+96,l:l+192]).resize((384,192),Image.Resampling.NEAREST)
            board.paste(region,(388*i,line*216+22))
            draw.text((388*i+5,line*216+3),f'{label}    frame {j}    x {cx}, y {cy}    2x',fill=(231,226,210))
    board.save(SHOW/f'{name}-detail.png')
    info=dict(worst_frame=int(j),center=[int(x),int(y)],peak=[int(px),int(py)],patch_ssim=1-float(best),
              **{key:float(min(r[key] for r in rows)) for key in ('rgb','y','minimum_channel')},
              mean_code=float(max(r['mean_code'] for r in rows)),peak_code=int(max(r['max_code'] for r in rows)))
    (NUM/f'{name}-image.json').write_text(json.dumps(info,indent=2)+'\n')
    save_rows(NUM/f'{name}-quality.csv',rows)
    print(name,info,flush=True)
    assert min(info['rgb'],info['y'])>.995


if __name__=='__main__':
    for name in sys.argv[1:] or NAMES:compare(name)
