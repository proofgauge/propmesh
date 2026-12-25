"""L1-C body-only evaluation, original source/rig/PNG controls strict. No render."""
from pathlib import Path
import sys
DEST=Path(__file__).resolve().parent
PRIOR_CAPTURE=DEST.parent/'propmesh-light-rig-paired-seed-capture-time-private-20261225'
sys.path.insert(0,str(PRIOR_CAPTURE))
from rms_proof import compare_reports,local_lock,static_tests
local_lock()
from common import *
from stage_math import roi,ratio,BANDS
import io,time
from PIL import Image
from scipy.ndimage import gaussian_filter,distance_transform_edt,label
from png_time_gate import exact
from sampling_contract import SEEDS,CAP,comparison,exr_header,read_linear_raw
source_lock();START=time.monotonic()
assert OUT==PRIOR_CAPTURE and DEST!=OUT
RMS_PROOFS={}
def put_new(name,d):
 p=DEST/name
 assert not p.exists()
 p.write_text(json.dumps(json_native(d),indent=2,allow_nan=False))
 print(name,FILE(p),flush=True)

r=json.loads((OUT/'render-evidence.json').read_text());strict_required(r,('source_sha','asset_sha','preflight_sha','stage_preflight_sha','sampling_preflight_sha','camera_sha','mask_sha','renders','all_pass','wall_s','after_locks'));assert r['all_pass'] and r['source_sha']==FILE(OUT/'render.py') and r['asset_sha']==FILE(ASSET) and r['camera_sha']==FILE(CAMERA) and r['stage_preflight_sha']==FILE(OUT/'stage-preflight.json') and r['preflight_sha']==FILE(OUT/'physical-preflight.json') and r['sampling_preflight_sha']==FILE(OUT/'sampling-preflight.json') and r['after_locks']==locks() and r['wall_s']<=120
st=json.loads((OUT/'stage-preflight.json').read_text());assert st['all_pass'] and r['mask_sha']==st['mask_npz_sha']==FILE(OUT/'mask-preflight.npz')
P=np.load(OUT/'mask-preflight.npz',allow_pickle=False);assert set(P.files)=={'positive','negative'}
assert [(e['sign'],e['variant'],e['seed']) for e in r['renders']]==[(s,v,k) for s in (1,-1) for v in ('A','B') for k in SEEDS]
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
def evaluate_display(A,B,m):
 X,Yb=y(A),y(B);ar,br=broad(X,m),broad(Yb,m);get=lambda D,band:D[band]['median'];am=get(ar,'0.48-0.6');bm=get(br,'0.48-0.6')
 lowA,lowB=ratio(get(ar,'0.12-0.24'),am),ratio(get(br,'0.12-0.24'),bm);upperB=ratio(get(br,'0.7-0.8'),bm)
 far=roi(m,.55,.80,.22,.78,12);center=roi(m,.2,.8,.22,.78,12)
 farA=ratio(np.percentile(X[far],10),am);farB=ratio(np.percentile(Yb[far],10),bm)
 def spread(Y):
  v=Y[center];return ratio(np.percentile(v,90)-np.percentile(v,10),np.median(v))
 spA,spB=spread(X),spread(Yb)
 sa,sb=stats(A,m),stats(B,m);loc=ratio(sb['local_RMS'],sa['local_RMS']);bands=[ratio(y,x) for x,y in zip(sa['bands'],sb['bands'])]
 g=dict(lower_ratio_gain=lowB-lowA>=.04,not_flat_lower=lowB<=.88,mid_exposure_guard=.85<=ratio(bm,am)<=1.15,upper_mid_guard=1<=upperB<=1.35,far_side_not_collapse=farB>=.8*farA,spread_not_flat=spB>=.65*spA,local_texture=.90<=loc<=1.25,bands_4_8_8_16=all(.85<=v<=1.25 for v in bands[3:]),source_and_pixels=True)
 return dict(mask_pixels=int(m.sum()),broad_A=ar,broad_B=br,lower_ratio_A=lowA,lower_ratio_B=lowB,lower_gain=lowB-lowA,mid_ratio=ratio(bm,am),upper_mid_B=upperB,far_p10_mid_A=farA,far_p10_mid_B=farB,far_ratio=ratio(farB,farA),spread_A=spA,spread_B=spB,spread_ratio=ratio(spB,spA),stats_A=sa,stats_B=sb,local_ratio=loc,bands_ratio=bands,background_proxy_A=grain_background(X,m),background_proxy_B=grain_background(Yb,m),rgb_difference_body_RMS=float(np.sqrt(np.mean(((A[:,:,:3].astype(float)-B[:,:,:3])/255)[center]**2))),gates=g)
def linear_h230(z,m):
 yy,xx=np.where(m);y0,y1=yy.min(),yy.max()+1;x0,x1=xx.min(),xx.max()+1;hh=y1-y0;ww=x1-x0;nw=round(230*ww/hh)
 # Linear radiance image only, display code analysis separately uses the unchanged original RGB resize above.
 a=np.asarray(Image.fromarray(z[y0:y1,x0:x1].astype(np.float32),mode='F').resize((nw,230),Image.Resampling.BILINEAR),float)
 mm=np.asarray(Image.fromarray(m[y0:y1,x0:x1]).resize((nw,230),Image.Resampling.NEAREST),bool)
 use=roi(mm,.2,.8,.22,.78,12);z=extend(a,mm);z=z-gaussian_filter(z,12)
 G=[gaussian_filter(z,k) for k in (.5,1,2,4,8,16)]
 return [v-w for v,w in zip(G[:-1],G[1:])]+[G[0]-G[3]],use
def rms(x):return float(np.sqrt(np.mean(x*x)))
def signal_noise(f1,f2,use):
 a=f1[use];b=f2[use];M=(a+b)*.5;D=a-b;signal=rms(M);assert signal>1e-12 and np.std(a)>1e-12 and np.std(b)>1e-12
 noise32=rms(D)/np.sqrt(2);noise64=rms(D)*.5
 return dict(mean_signal_RMS=signal,seed1_RMS=rms(a),seed2_RMS=rms(b),seed_delta_RMS=rms(D),noise32_RMS=float(noise32),noise_mean_RMS=noise64,noise_mean_to_signal=ratio(noise64,signal),seed_field_correlation=float(np.corrcoef(a,b)[0,1]),difference_quantiles=np.percentile(D,[1,5,50,95,99]).tolist())
def raw_array(e,m):
 raw=e['linear'];p=OUT/raw['file'];n=OUT/raw['array_file'];assert FILE(p)==raw['sha'] and FILE(n)==raw['array_file_sha'] and exr_header(p.read_bytes())==raw['header']
 a=np.load(n,allow_pickle=False);assert read_linear_raw(a,m)==raw['readback'];return a[:,:,:3].astype(float)@Y
old_run=json.loads((L1_FINAL/'render-evidence.json').read_text());old_raw=json.loads((L1_FINAL/'raw-per-gate.json').read_text());assert old_run['all_pass'] and not old_raw['all_numeric']
res={};diagnoses={}
for sign in (1,-1):
 sk=f'{sign:+d}';m=P['positive' if sign==1 else 'negative'];assert m.dtype==bool and m.shape==(320,320) and SHA(m.tobytes())==st['geometry'][str(sign)]['mask_sha']
 rows={(e['variant'],e['seed']):e for e in r['renders'] if e['sign']==sign};assert len(rows)==4
 prev={e['variant']:e for e in old_run['renders'] if e['sign']==sign};base=rows['A',SEEDS[0]]
 L={};I={};old={}
 for variant in ('A','B'):
  oe=prev[variant];op=L1_FINAL/oe['file'];assert FILE(op)==oe['sha'];old[variant]=image(op)
  old_bg=grain_background(y(old[variant]),m);assert abs(old_bg-old_raw['views'][sk]['background_proxy_'+variant])<1e-14
  for seed in SEEDS:
   e=rows[variant,seed];strict_required(e,('file','sha','variant','sign','seed','seconds','baseline_old_physical_match','metadata_control','linear','sampling','capture','cache_before','cache_after','geometry_and_graph','invariant_scene','scene_after_equal','stage','stage_after_equal'))
   assert FILE(OUT/e['file'])==e['sha'] and e['baseline_old_physical_match'] and e['cache_before']['all_pass'] and e['cache_after']['all_pass'] and e['scene_after_equal'] and e['stage_after_equal'] and e['sampling']['max_samples']==CAP and e['sampling']['seed']==seed
   assert e['geometry_and_graph']==base['geometry_and_graph'] and e['cache_before']['array_sha']==base['cache_before']['array_sha'] and e['cache_after']['pointers']==base['cache_before']['pointers'] and e['stage']==rows[variant,SEEDS[0]]['stage']
   meta=comparison((OUT/e['file']).read_bytes(),op.read_bytes(),CAP,e['seconds']);RMS_PROOFS[e['file']]=compare_reports(meta,e['metadata_control'],image(OUT/e['file']),image(op))
   I[variant,seed]=image(OUT/e['file']);L[variant,seed]=raw_array(e,m)
 # Original metrics evaluated individually, never rescued by seed means.
 res[sk]={str(seed):evaluate_display(I['A',seed],I['B',seed],m) for seed in SEEDS}
 B32_bg=[res[sk][str(seed)]['background_proxy_B'] for seed in SEEDS];blank_ratio=ratio(np.mean(B32_bg),old_raw['views'][sk]['background_proxy_B'])
 broad_stability=[]
 for seed in SEEDS:
  v=res[sk][str(seed)]
  for variant in ('A','B'):
   for k,b in v['broad_'+variant].items():broad_stability.append(abs(b['median']-old_raw['views'][sk]['broad_'+variant][k]['median']))
 # Identical geometric radiance positions, true linear (not display) differences.
 fl={};mask0=None
 for k,z in L.items():
  F,u=linear_h230(z,m);fl[k]=F
  if mask0 is None:mask0=u
  else:assert np.array_equal(mask0,u)
 rawbands={}
 for j,k in enumerate(('0.5-1','1-2','2-4','4-8','8-16','0.5-4')):
  aa,ab=fl['A',SEEDS[0]][j],fl['A',SEEDS[1]][j];ba,bb=fl['B',SEEDS[0]][j],fl['B',SEEDS[1]][j]
  row={'A':signal_noise(aa,ab,mask0),'B':signal_noise(ba,bb,mask0),'paired_stage':signal_noise(ba-aa,bb-ab,mask0)}
  rawbands[k]=row
 blank=np.zeros_like(m);blank[20:45,20:65]=True;blank&=distance_transform_edt(~m)>12;assert blank.any()
 rawblank={}
 for variant in ('A','B'):
  aa,ab=[L[variant,seed] for seed in SEEDS];fa=aa-gaussian_filter(aa,.7);fb=ab-gaussian_filter(ab,.7);dr=fa[blank]-fb[blank]
  rawblank[variant]={'noise_32_RMS':rms(dr)/np.sqrt(2),'noise_mean_RMS':rms(dr)/2,'seed_highpass_RMS':[rms(fa[blank]),rms(fb[blank])]}
 mid=roi(m,.30,.70,.48,.60)
 mids={v:float(np.median((L[v,SEEDS[0]]+L[v,SEEDS[1]])[mid]*.5)) for v in ('A','B')};assert min(mids.values())>0
 for k,rr in rawbands.items():rr['linear_mean_band_B_A_after_mid_normalization']=ratio(rr['B']['mean_signal_RMS']/mids['B'],rr['A']['mean_signal_RMS']/mids['A'])
 diagnoses[sk]={'blank_32_display_seed_values':B32_bg,'blank_B_32mean_16ratio':blank_ratio,'blank_decrease':blank_ratio<=.90,'broad_32_16_max_abs_displayY':max(broad_stability),'broad_stable':max(broad_stability)<=.02,'body_linear_bands':rawbands,'blank_linear_seed_noise':rawblank,'matched_H230_body_pixels':int(mask0.sum()),'linear_mid':mids,'old_reverse_band_ratio_16':old_raw['views'][sk]['bands_ratio'][-1],'new_32_band_ratios_per_seed':{str(k):res[sk][str(k)]['bands_ratio'][-1] for k in SEEDS}}
gates={k:all(v[k2]['gates'][k] for v in res.values() for k2 in v) for k in next(iter(next(iter(res.values())).values()))['gates']}
raw=dict(source_sha=FILE(Path(__file__)),render_evidence_sha=FILE(OUT/'render-evidence.json'),immutable_asset_sha=FILE(ASSET),camera_sha=FILE(CAMERA),mask_sha=FILE(OUT/'mask-preflight.npz'),old_16_numeric_HOLD=True,views_per_seed=res,gates=gates,all_numeric=all(gates.values()),paired_noise_diagnostics=diagnoses,evaluation_wall_s=time.monotonic()-START,render_count=0)
strict_required(raw,('source_sha','render_evidence_sha','immutable_asset_sha','camera_sha','mask_sha','old_16_numeric_HOLD','views_per_seed','gates','all_numeric','paired_noise_diagnostics','evaluation_wall_s','render_count'));assert len(RMS_PROOFS)==8;put_new('rms-exact-proofs.json',RMS_PROOFS);put_new('raw-per-gate.json',raw)
summary=dict(raw_sha=FILE(DEST/'raw-per-gate.json'),gates=gates,all_numeric=raw['all_numeric'],views_per_seed={sk:{k:{x:v[x] for x in ('lower_ratio_A','lower_ratio_B','lower_gain','mid_ratio','upper_mid_B','far_ratio','spread_ratio','local_ratio','bands_ratio','gates')} for k,v in row.items()} for sk,row in res.items()},sampling_diagnostic={k:{x:v[x] for x in ('blank_B_32mean_16ratio','blank_decrease','broad_32_16_max_abs_displayY','broad_stable','old_reverse_band_ratio_16','new_32_band_ratios_per_seed')}|{'stage_8_16_noise_ratio':v['body_linear_bands']['8-16']['paired_stage']['noise_mean_to_signal']} for k,v in diagnoses.items()},art='HOLD pending eight independent native body-only views; no average art, no 640 or production adoption')
put_new('evaluation.json',summary);print(json.dumps(json_native(summary),indent=2,allow_nan=False),flush=True);source_lock();local_lock()
