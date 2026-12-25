from pathlib import Path
import json,hashlib
from PIL import Image
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view
out=Path(__file__).resolve().parent;old=out.parent/'propmesh-shoulder-private-20261225';d=json.loads((out/'continuation-evidence.json').read_text());assert d['render_contract_pass']
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert len(d['renders'])==4 and all(sha(out/r['file'])==r['sha256'] for r in d['renders'])
assert sha(old/'shoulder.glb')==d['asset_sha256']
WEIGHT=np.array([.2126,.7152,.0722]);boxes={'body':(105,215,120,230),'upper':(135,185,125,145),'lower':(135,185,230,250),'under_lip':(135,185,57,65),'neck':(135,185,70,79)}
def img(p):
 a=np.asarray(Image.open(p).convert('RGB'));assert a.shape==(320,320,3);return a

def metric(a):
 x=a.astype(np.float64)/255.;x=np.where(x<=.04045,x/12.92,((x+.055)/1.055)**2.4);L=x@WEIGHT
 v={k:L[y0:y1,x0:x1] for k,(x0,x1,y0,y1) in boxes.items()};s=v['body'];b=sliding_window_view(s,(5,5)).mean(axis=(-1,-2));res=s[2:-2,2:-2]-b
 return {'mean':{k:float(m.mean()) for k,m in v.items()},'q90_minus_q10':float(np.quantile(s,.9)-np.quantile(s,.1)),'box5_highpass_rms':float(np.sqrt(np.mean(res*res))),'clip_fraction':float(np.any(a[120:230,105:215]>=255,axis=-1).mean()),'lower_to_upper':float(v['lower'].mean()/v['upper'].mean()),'band_to_neck':float(v['under_lip'].mean()/v['neck'].mean())}
result={'render_evidence_sha256':sha(out/'continuation-evidence.json'),'plan_sha256':sha(out/'PLAN.md'),'roi_boxes_xy':boxes,'per_view':{}}
for sign in ('+1','-1'):
 a=img(out/f'A-{sign}.png');b=img(out/f'B-{sign}.png');z=img(old/f'shoulder-{sign}.png');same=np.array_equal(a,z);A=metric(a);B=metric(b)
 gates={'A_exact_pixels':bool(same),'body_tone_noncollapse':B['q90_minus_q10']>=.75*A['q90_minus_q10'],'highpass_preserved':B['box5_highpass_rms']>=.8*A['box5_highpass_rms'],'no_clipping_regression':B['clip_fraction']<=A['clip_fraction']+.01}
 result['per_view'][sign]={'A':A,'B':B,'MAE_body_rgb_8bit':float(np.abs(a[120:230,105:215].astype('int16')-b[120:230,105:215].astype('int16')).mean()),'ratios':{k:B[k]/A[k] for k in ('q90_minus_q10','box5_highpass_rms','lower_to_upper','band_to_neck')},'gates':gates}
result['numeric_all_pass']=all(all(x['gates'].values()) for x in result['per_view'].values());(out/'evaluation.json').write_text(json.dumps(result,indent=2,allow_nan=False));print(json.dumps(result,indent=2))
