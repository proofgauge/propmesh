"""L1-C static source geometry, prior corrected B and test contracts; no render."""
from common import *
from stage_math import *
from png_time_gate import exact
import time
source_lock();start=time.monotonic();inputs=locks();prior=prior_lock();source=json.loads((OUT/'source-evidence.json').read_text());png=json.loads((OUT/'png-preflight-evidence.json').read_text());assert source['all_pass'] and png['all_pass'] and all(png['checks'].values()) and len(png['checks'])==35
R=json.loads((TIMING_RUN/'render-evidence.json').read_text());assert R['all_pass'] and len(R['renders'])==4
G=glb();C,t=source_bounds()
tests={**synthetic_units(),**transport_units(),**parser_units(),**schema_units()}
geo={};controls={};masks={}
for sign in (1,-1):
 k=str(sign);rec=next(x for x in R['renders'] if x['sign']==sign and x['variant']=='B');p=TIMING_RUN/f'B-{sign:+d}.png';assert FILE(p)==rec['sha'] and rec['cache_before']['all_pass'] and rec['cache_after']['all_pass'] and rec['scene_after_equal']
 same,x,y=exact(p.read_bytes(),p.read_bytes());assert same and x==y
 gr=rec['geometry_and_graph']['adapter_graph'];assert len(gr['added'])==6 and len(gr['new_nodes'])-len(gr['old_nodes'])==3
 controls[k]=dict(sha=FILE(p),timing=x,graph_3node_6link=True,caches_exact=True)
 cam=C['cameras'][k];bad=ray_report(sign,t,cam,stage(sign,t,roll=False)['sweep_v'])
 assert not bad['stage_rays_all_hit'] and bad['stage_miss_count']==2240 and bad['stage_miss_rows']==list(range(313,320))
 S=stage(sign,t);geo[k]=geom_report(sign,t,G,cam,S);geo[k]['old_flat_fixture_rejected']=bad
 # Independent signed known screen displacement; right/up source points from basis.
 cw=np.asarray(cam['camera_world'],float);right=normalize(cw[:3,0]);up=normalize(cw[:3,1]);p0=np.asarray(t);uv=projection_xys(np.stack([p0,p0+right*.03,p0+up*.03]),cam)
 assert uv[1,0]>uv[0,0] and uv[2,1]<uv[0,1] and abs((uv[1,0]-uv[0,0])-.03*320/cam['ortho_scale'])<1e-3 and abs((uv[0,1]-uv[2,1])-.03*320/cam['ortho_scale'])<1e-3
 m=mesh_mask(G['P'],G['F'],cam);assert 30000<m.sum()<50000
 assert not m[313:320].any();geo[k]['original_missing_rows_body_overlap']=0;geo[k]['mask_pixels']=int(m.sum());geo[k]['mask_sha']=SHA(m.tobytes());geo[k]['signed_projection_exact']=True
 for lo,hi in BANDS:assert roi(m,.30,.70,lo,hi).sum()>100
 assert roi(m,.2,.8,.22,.78,12).sum()>100 and roi(m,.55,.80,.22,.78,12).sum()>100
 geo[k]['required_roi_nonempty']=True;masks[k]=m
tests['both_corrected_old_png_controls']=True;tests['both_stage_finite_and_camera_coverage']=True
E={str(s):illumination(s) for s in (1,-1)}
for k,v in E['1'].items():
 for q,x in v.items():
  if type(x) is not bool:assert abs(x-E['-1'][k][q])<1e-10
  else:assert x==E['-1'][k][q]
tests['finite_center_irradiance_ratio']=True;tests['card_positive_expected_and_old_shadowing_rejected']=True;tests['mirrored_analytic_irradiance_exact']=True
p=OUT/'mask-preflight.npz';assert not p.exists();np.savez_compressed(p,positive=masks['1'],negative=masks['-1'])
rep=dict(source_sha=FILE(ASSET),camera_sha=FILE(CAMERA),source_preflight_sha=FILE(OUT/'source-evidence.json'),png_preflight_sha=FILE(OUT/'png-preflight-evidence.json'),stage_tests=tests,controls=controls,geometry=geo,irradiance_proxy=E,mask_npz_sha=FILE(p),wall_s=time.monotonic()-start,all_pass=all(tests.values()),render_count=0)
strict_required(rep,('source_sha','camera_sha','source_preflight_sha','png_preflight_sha','stage_tests','controls','geometry','irradiance_proxy','mask_npz_sha','wall_s','all_pass','render_count'));assert rep['all_pass'];put('stage-preflight.json',rep)
