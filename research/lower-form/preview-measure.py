"""Apparent contour screening only, no recovered dimensions or source geometry."""
from pathlib import Path
from PIL import Image
import numpy as np,json,sys
from scipy.ndimage import label
out=Path(__file__).resolve().parent
refs=out.parent/'propmesh-earthenware-combined-research/local-review'
paths={'reference1':refs/'met-reference-1.jpg','reference2':refs/'met-reference-2.jpg'}
paths.update({p.stem:p for p in sorted(out.glob('*.png'))})
def profile(path):
 im=np.asarray(Image.open(path).convert('RGB')).astype(np.int16)
 records=[]
 for t in (24,30,36):
  m=(im[:,:,0]-im[:,:,2]>t)&(im[:,:,0]-im[:,:,1]>t*.5)
  lab,n=label(m);c=np.bincount(lab.ravel());c[0]=0;m=lab==np.argmax(c)
  yy,xx=np.where(m);H=int(yy.max()-yy.min()+1);W=int(xx.max()-xx.min()+1);rows=[]
  for q in (.05,.10,.20,.30,.50,.60,.70,.80,.90):
   r=round(yy.max()-q*(H-1));xs=np.where(m[r])[0]
   rows.append((q,(int(xs.max()-xs.min()+1)/W if len(xs) else None)))
  records.append({'t':t,'bbox':[int(xx.min()),int(yy.min()),int(xx.max()),int(yy.max())],'W/H':W/H,'width_by_H':dict(rows)})
 return records
metrics={k:profile(p) for k,p in paths.items()}
print(json.dumps(metrics,indent=2))
if len(paths)>2:(out/'contour-metrics.json').write_text(json.dumps(metrics,indent=2))
