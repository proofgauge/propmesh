import pathlib,hashlib,json,subprocess,math
import numpy as np
p=pathlib.Path("propmesh-oren-nayar-coupon-private-20261225")
e=json.loads((p/"evidence.json").read_text());sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
assert sha(p/"PLAN.md")==e["plan_sha256"] and sha(p/"probe.py")==e["source_sha256"] and sha(p.parent/"propmesh-shoulder-private-20261225/shoulder.glb")==e["base_sha256"]
# read EXR independently using available FFmpeg (no image writes, no Blender execution).
def exr(path):
 b=subprocess.check_output(["ffmpeg","-v","error","-threads","1","-i",str(path),"-frames:v","1","-c:v","rawvideo","-pix_fmt","gbrapf32le","-f","rawvideo","pipe:1"])
 a=np.frombuffer(b,"<f4").reshape(4,320,320)[[2,0,1,3]].transpose(1,2,0)[::-1].copy()
 assert np.isfinite(a).all() and a[:,:,:3].min()>=-1e-7
 return a
def roi(a,x,y,w,h):
 cx=round((.5+x/.36)*320);cy=round((.5+y/.36)*320)
 return a[cy-h//2:cy+h//2,cx-w//2:cx+w//2]
def rel(a,b):
 return float(np.max(abs(a-b)/np.maximum(np.maximum(abs(a),abs(b)),1e-8)))
def summar(a):
 x=a[:,:,:3].astype(float);mu=x.mean((0,1));h,w=x.shape[:2]
 quadr=[np.mean(q,(0,1)) for r in np.split(x,2,axis=0) for q in np.split(r,2,axis=1)]
 return dict(rgb=mu,luma=mu@[.2126,.7152,.0722],q_rel_max=max(rel(v,mu) for v in quadr),min=x.min(),max=x.max(),alpha_min=a[:,:,3].min())
RES={};err=0.
for run in e["renders"]:
 lab=run["label"];assert sha(p/(lab+".png"))==run["png_sha256"]
 arrays={}
 for k,h in run["exr_sha256"].items():
  f=p/f"{lab}-{k}-0001.exr";assert sha(f)==h;arrays[k]=exr(f)
 for name in ["diff","gloss"]:
  d=arrays[name+"_dir"].copy();d[:,:,:3]*=arrays[name+"_col"][:,:,:3];arrays[name+"_weighted"]=d
 coords={}
 if lab=="angular":
  for i,(a,b) in enumerate([(45,45),(45,-45),(45,0),(0,45)]):
   for j,n in enumerate(["P-A","P-B","D-A","D-B"]):coords[f"{n}/{a}/{b}"]=((i-1.5)*.09,(j-1.5)*.09,12,12)
 else:
  for i,a in enumerate([0,45,70]):
   for j,n in enumerate(["F-A","F-B"]):coords[f"{n}/{a}"]=((i-1)*.09,(j-.5)*.09,8,12)
 R={}
 for name,c in coords.items():
  R[name]={k:summar(roi(a,*c)) for k,a in arrays.items()}
  for k,z in R[name].items():
   old=run["roi_summary"][name][k]
   for key,v in z.items():
    diff=float(np.max(abs(np.asarray(v)-old[key])));err=max(err,diff)
    assert diff<1e-7,(lab,name,k,key,diff,v,old[key])
 RES[lab]=R
A=RES["angular"];furn=RES["furnace"]
get=lambda row,i,o,k:A[f"{row}/{i}/{o}"][k]["rgb"]
for pre in ["P","D"]:
 for sig in ["diff_dir","diff_weighted"]:
  ar=get(pre+"-A",45,45,sig)/get(pre+"-A",45,-45,sig);br=get(pre+"-B",45,45,sig)/get(pre+"-B",45,-45,sig)
  assert max(abs(ar-1))<=.02 and min(br)>1.1
  print(pre,sig,"A/B ratios",ar.tolist(),br.tolist())
 for row in [pre+"-A",pre+"-B"]:
  v=get(row,45,0,"diff_weighted")/math.cos(math.radians(45));w=get(row,0,45,"diff_weighted");z=rel(v,w);assert z<=.02
  print("weighted normalized reciprocity",row,z)
for i,o in [(45,45),(45,-45),(45,0),(0,45)]:
 v=get("P-A",i,o,"gloss_weighted");w=get("P-B",i,o,"gloss_weighted");assert rel(v,w)<=.02
 assert all(A[f"D-{r}/{i}/{o}"]["gloss_weighted"]["max"]<=1e-8 for r in ["A","B"])
 print("spec",i,o,rel(v,w))
for n,r in furn.items():
 col=r["combined"]["rgb"];assert min(col)>=.98 and max(col)<=1.02 and r["combined"]["alpha_min"]>=.999 and r["combined"]["q_rel_max"]<=.02
 print("furnace",n,col.tolist(),"weighted diffuse",r["diff_weighted"]["rgb"].tolist(),"quadrant error",r["combined"]["q_rel_max"])
for n,di in A.items():
 assert di["combined"]["alpha_min"]>=.999
 for k in ["combined","diff_dir","diff_weighted"]+ (["gloss_dir","gloss_weighted"] if n.startswith("P-") else []):assert di[k]["q_rel_max"]<=.02
assert len(e["gates"])==122 and all(e["gates"].values()) and e["numeric_all_pass"]
S=e["imported_principled"];assert S["Diffuse Roughness"]=={"value":0.,"links":[]} and all(S[k]["links"] for k in ["Base Color","Roughness","Normal"]) and S["IOR"]["value"]==1.5 and S["Specular IOR Level"]["value"]==.5
for key,a,b,k in [("coupon_socket_contract","P-A","P-B","Diffuse Roughness"),("coupon_socket_contract","D-A","D-B","Roughness"),("white_furnace_socket_contract","F-A","F-B","Roughness")]:
 sa,sb=e[key][a],e[key][b];assert set(sa)==set(sb) and [i for i in sa if sa[i]!=sb[i]]==[k] and sa[k]["value"]==0 and abs(sb[k]["value"]-.541)<1e-6
for z in e["angular_geometry_source_proof"]:
 n=np.array(z["normal"]);v=np.array(z["source_direction"]);i,o=z["angles_i_o"];assert abs(n@v-math.cos(math.radians(i)))<1e-6 and abs(n[2]-math.cos(math.radians(o)))<1e-6
 assert np.allclose(z["local_mesh"],[[-.02,-.02,0],[.02,-.02,0],[.02,.02,0],[-.02,.02,0]],atol=1e-9,rtol=0)
print("all independent 10 EXR pass summaries max abs difference",err,"stored gate count",len(e["gates"]),"wall",e["wall_s"])
