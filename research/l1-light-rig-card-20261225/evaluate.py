"""L1-C body-only evaluation, original source/rig/PNG controls strict. No render."""
from common import *
from stage_math import roi,ratio,BANDS
import io,time
from PIL import Image
from scipy.ndimage import gaussian_filter,distance_transform_edt,label
from png_time_gate import exact
source_lock();assert FILE(TIME_HELPER)==TIME_HELPER_SHA;START=time.monotonic()
r=json.loads((OUT/'render-evidence.json').read_text());strict_required(r,('source_sha','asset_sha','preflight_sha','stage_preflight_sha','camera_sha','mask_sha','renders','all_pass','wall_s','after_locks'));assert r['all_pass'] and r['source_sha']==FILE(OUT/'render.py') and r['asset_sha']==FILE(ASSET) and r['camera_sha']==FILE(CAMERA) and r['stage_preflight_sha']==FILE(OUT/'stage-preflight.json') and r['preflight_sha']==FILE(OUT/'physical-preflight.json') and r['after_locks']==locks() and r['wall_s']<=120
st=json.loads((OUT/'stage-preflight.json').read_text());assert st['all_pass'] and r['mask_sha']==st['mask_npz_sha']==FILE(OUT/'mask-preflight.npz')
P=np.load(OUT/'mask-preflight.npz',allow_pickle=False);assert set(P.files)=={'positive','negative'}
assert [(e['sign'],e['variant']) for e in r['renders']]==[(1,'A'),(1,'B'),(-1,'A'),(-1,'B')]
Y=np.array([.2126,.7152,.0722])
def image(p):
 with Image.open(p) as im:
  x=np.asarray(im.convert('RGBA'));assert x.shape==(320,320,4);return x
def y(x):return x[:,:,:3].astype(float)@Y/255
def extend(u,m):
 ids=distance_transform_edt(~m,return_distances=False,return_indices=True);return u[tuple(ids)]
def stats(I,m):
 yy,xx=np.where(m);y0,y1=yy.min(),yy.max()+1;x0,x1=xx.min(),xx.max()+1;hh=y1-y0;ww=x1-x0;nw=round(230*ww/hh)
 a=np.asarray(Image.fromarray(I[y0:y1,x0:x1,:3],'RGB').resize((nw,230),Image.Resampling.LANCZOS));mm=np.asarray(Image.fromarray(m[y0:y1,x0:x1]).resize((nw,230),Image.Resampling.NEAREST),bool)
 z=np.log(np.maximum(a.astype(float)@Y/255,1e-5));z=extend(z,mm);z=z-gaussian_filter(z,12)
 use=roi(mm,.2,.8,.22,.78,12);F=[gaussian_filter(z,s) for s in (.5,1,2,4,8,16)];g=F[0]-F[3];t=g[use];rms=lambda u:float(np.sqrt(np.mean(u*u)))
 bands=[rms((a-b)[use]) for a,b in zip(F[:-1],F[1:])]
 return dict(height_px=230,width_px=nw,pixels=int(use.sum()),local_RMS=rms(t),bands=bands,percentiles=np.percentile(t,[1,5,50,95,99]).tolist())
def broad(Y,m):
 rows={}
 for lo,hi in BANDS:
  U=roi(m,.30,.70,lo,hi);rows[f'{lo}-{hi}']={'median':float(np.median(Y[U])),'pixels':int(U.sum())}
 return rows
def grain_background(Y,m):
 # Diagnostic noise/gradient proxy, explicitly not used as art criterion.
 u=np.zeros_like(m);u[20:45,20:65]=True;u&=distance_transform_edt(~m)>12
 if not u.any():return None
 d=Y-gaussian_filter(Y,.7);return float(np.sqrt(np.mean(d[u]**2)))
res={}
prior=json.loads((TIMING_RUN/'render-evidence.json').read_text());assert prior['all_pass']
for sign in (1,-1):
 s=f'{sign:+d}';a,b=[next(e for e in r['renders'] if e['sign']==sign and e['variant']==v) for v in ('A','B')]
 for e in (a,b):
  require_keys(e,('file','sha','variant','sign','seconds','baseline_old_corrected_B_exact','baseline_timing_values','cache_before','cache_after','geometry_and_graph','invariant_scene','scene_after_equal','stage','stage_after_equal'));assert FILE(OUT/e['file'])==e['sha'] and e['cache_before']['all_pass'] and e['cache_after']['all_pass'] and e['scene_after_equal'] and e['stage_after_equal']
 assert a['geometry_and_graph']==b['geometry_and_graph'] and a['invariant_scene']==b['invariant_scene'] and a['cache_after']['array_sha']==b['cache_before']['array_sha'] and a['cache_after']['pointers']==b['cache_before']['pointers'] and a['stage']!=b['stage']
 old=next(e for e in prior['renders'] if e['sign']==sign and e['variant']=='B');assert old['sha']==FILE(TIMING_RUN/f'B-{s}.png')
 A=image(OUT/a['file']);B=image(OUT/b['file']);O=image(TIMING_RUN/f'B-{s}.png');assert np.array_equal(A,O)
 same,aa,bb=exact((OUT/a['file']).read_bytes(),(TIMING_RUN/f'B-{s}.png').read_bytes());assert same and a['baseline_old_corrected_B_exact'] and a['baseline_timing_values']=={'actual':aa,'old':bb,'helper_sha':TIME_HELPER_SHA}
 m=P['positive' if sign==1 else 'negative'];assert m.dtype==bool and m.shape==(320,320) and SHA(m.tobytes())==st['geometry'][str(sign)]['mask_sha']
 X,Yb=y(A),y(B);ar,br=broad(X,m),broad(Yb,m);get=lambda D,band:D[band]['median'];am=get(ar,'0.48-0.6');bm=get(br,'0.48-0.6')
 lowA,lowB=ratio(get(ar,'0.12-0.24'),am),ratio(get(br,'0.12-0.24'),bm);upperB=ratio(get(br,'0.7-0.8'),bm)
 far=roi(m,.55,.80,.22,.78,12);center=roi(m,.2,.8,.22,.78,12)
 farA=ratio(np.percentile(X[far],10),am);farB=ratio(np.percentile(Yb[far],10),bm)
 def spread(Y):
  v=Y[center];return ratio(np.percentile(v,90)-np.percentile(v,10),np.median(v))
 spA,spB=spread(X),spread(Yb)
 sa,sb=stats(A,m),stats(B,m);loc=ratio(sb['local_RMS'],sa['local_RMS']);bands=[ratio(y,x) for x,y in zip(sa['bands'],sb['bands'])]
 g=dict(lower_ratio_gain=lowB-lowA>=.04,not_flat_lower=lowB<=.88,mid_exposure_guard=.85<=ratio(bm,am)<=1.15,upper_mid_guard=1<=upperB<=1.35,far_side_not_collapse=farB>=.8*farA,spread_not_flat=spB>=.65*spA,local_texture=.90<=loc<=1.25,bands_4_8_8_16=all(.85<=v<=1.25 for v in bands[3:]),source_and_pixels=True)
 res[s]=dict(old_corrected_control_exact=True,mask_pixels=int(m.sum()),broad_A=ar,broad_B=br,lower_ratio_A=lowA,lower_ratio_B=lowB,lower_gain=lowB-lowA,mid_ratio=ratio(bm,am),upper_mid_B=upperB,far_p10_mid_A=farA,far_p10_mid_B=farB,far_ratio=ratio(farB,farA),spread_A=spA,spread_B=spB,spread_ratio=ratio(spB,spA),stats_A=sa,stats_B=sb,local_ratio=loc,bands_ratio=bands,background_proxy_A=grain_background(X,m),background_proxy_B=grain_background(Yb,m),rgb_difference_body_RMS=float(np.sqrt(np.mean(((A[:,:,:3].astype(float)-B[:,:,:3])/255)[center]**2))),gates=g)
gates={k:all(v['gates'][k] for v in res.values()) for k in next(iter(res.values()))['gates']}
raw=dict(source_sha=FILE(Path(__file__)),render_evidence_sha=FILE(OUT/'render-evidence.json'),immutable_asset_sha=FILE(ASSET),camera_sha=FILE(CAMERA),mask_sha=FILE(OUT/'mask-preflight.npz'),views=res,gates=gates,all_numeric=all(gates.values()),evaluation_wall_s=time.monotonic()-START,render_count=0)
strict_required(raw,('source_sha','render_evidence_sha','immutable_asset_sha','camera_sha','mask_sha','views','gates','all_numeric','evaluation_wall_s','render_count'));put('raw-per-gate.json',raw)
summary=dict(raw_sha=FILE(OUT/'raw-per-gate.json'),gates=gates,all_numeric=raw['all_numeric'],views={k:{x:v[x] for x in ('lower_ratio_A','lower_ratio_B','lower_gain','mid_ratio','upper_mid_B','far_ratio','spread_ratio','local_ratio','bands_ratio','gates')} for k,v in res.items()},art='HOLD pending native body-only bilateral review; background does not count; no 640 or production adoption')
put('evaluation.json',summary);print(json.dumps(json_native(summary),indent=2,allow_nan=False),flush=True);source_lock()
