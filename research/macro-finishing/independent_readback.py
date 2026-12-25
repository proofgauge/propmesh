import numpy as np, pathlib, hashlib, json, struct, io
from PIL import Image
p=pathlib.Path("propmesh-macro-finishing-private-20261225");e=json.loads((p/"build-evidence.json").read_text());Z=np.load(p/"fields.npz",allow_pickle=False);root=p.parent
sha=lambda x:hashlib.sha256(x).hexdigest()
assert sha((p/"fields.npz").read_bytes())==e["fields_sha256"]
for file,expect in [("earthenware.py","59aa308e208d43072081d756b4d72e1240e950ea2dd78e70b04073abaa419940"),("earthenware_pbr.py","7f88190bd405810226230b76c23c5769be7ea50d05336ecacd7b9b4e58085289")]:
 assert sha((root/"propmesh-weathered-research/src/propmesh"/file).read_bytes())==expect
raw=(root/"propmesh-shoulder-private-20261225/shoulder.glb").read_bytes();assert sha(raw)==e["input_sha256"]
n,k=struct.unpack_from("<II",raw,12);assert k==0x4e4f534a;d=json.loads(raw[20:20+n]);B=raw[28+n:];m=d["materials"][0];i=d["textures"][m["normalTexture"]["index"]]["source"];v=d["bufferViews"][d["images"][i]["bufferView"]];png=B[v["byteOffset"]:v["byteOffset"]+v["byteLength"]];assert sha(png)==e["source_normal_png_sha256"]
rgb0=np.asarray(Image.open(io.BytesIO(png)).convert("RGB"));assert np.array_equal(rgb0,Z["old_rgb"])
h0=Z["h0"];h1=Z["h1"];M=Z["M"];N=1024;L=e["original_arc_m"];du=Z["du_m"];ds=Z["ds_m"];A=Z["area_per_texel_row_m2"]
assert all(x.shape==(N,N) and np.isfinite(x).all() for x in [h0,h1,M]) and np.all((M>=0)&(M<=1)) and np.array_equal(A,du*ds)
active=M>0;treated=M>=.75;assert np.array_equal(active,Z["active"]) and np.array_equal(treated,Z["treated"])
# independently reconstruct physical chart row metrics only from stored unchanged GLB geometry.
prim=d["meshes"][0]["primitives"][0]
def get(name,k):
 a=d["accessors"][prim["attributes"][name]];v=d["bufferViews"][a["bufferView"]];return np.frombuffer(B,"<f4",offset=v.get("byteOffset",0)+a.get("byteOffset",0),count=a["count"]*k).reshape(-1,k)
P=get("POSITION",3)[:18880].reshape(118,160,3).astype(float);uv=get("TEXCOORD_0",2)[:18880].reshape(118,160,2).astype(float)
rv=uv[:,0,1];assert (uv[:,:,1]==rv[:,None]).all()
ry=P[:,:,1].mean(1);C=np.sqrt(((P[:,np.r_[1:160,0]]-P)**2).sum(2)).sum(1);ss=np.r_[0,np.cumsum(np.sqrt((np.diff(P,axis=0)**2).sum(2)).mean(1))]
edge=np.arange(N+1)/N;center=(np.arange(N)+.5)/N;cy=np.interp(center,rv,ry);c=np.interp(center,rv,C);s=np.diff(np.interp(edge,rv,ss));good=(edge[:-1]>=rv[0])&(edge[1:]<=rv[-1])&(s>0)
assert np.array_equal(np.where(good,s,L/N),ds) and np.array_equal(np.where(good,c/N,.58/N),du)
body=np.broadcast_to((good&(cy>=.04)&(cy<=.18))[:,None],M.shape);assert np.all(~active|body)
halo=np.zeros(M.shape,bool);halo[:,1:]|=active[:,:-1];halo[:,:-1]|=active[:,1:];halo[:,0]|=active[:,-1];halo[:,-1]|=active[:,0];halo[1:]|=active[:-1];halo[:-1]|=active[1:];allowed=active|halo;halo=halo&~active
assert np.array_equal(allowed,Z["allowed"]) and not np.any(allowed&~good[:,None])
assert (active.sum(),treated.sum(),halo.sum(),body.sum())==(e["active_texels"],e["treated_texels"],e["halo_texels"],e["body_texels"])
assert h0[~active].tobytes()==h1[~active].tobytes() and h1.min()>=h0.min()-1e-12 and h1.max()<=h0.max()+1e-12
# Check endpoint mass with direct delta and area, not subtraction of two large nearly equal sums.
A2=np.broadcast_to(A[:,None],M.shape);mass=np.sum(A2[active]*h0[active]);den=np.sum(A2[active]*abs(h0[active]));diff=np.sum(A2[active]*(h1[active]-h0[active]));assert abs(diff)/den<=1e-10
assert abs(mass-e["mass0_m3"])<1e-20 and abs(den-e["active_mass_scale_m3"])<1e-19
# Reconstruct conductances/weights only, no height update or generator.
ku=.25*np.minimum(M,np.roll(M,-1,axis=1))*(ds/du)[:,None];kv=np.minimum(M[:-1],M[1:])*((du[:-1]+du[1:])/(ds[:-1]+ds[1:]))[:,None]
k=ku+np.roll(ku,1,axis=1);k[:-1]+=kv;k[1:]+=kv;dt=.2/np.max(k/A[:,None]);assert abs(dt-e["step_dt_surrogate"])<1e-20
assert np.min(ku)>=0 and np.min(kv)>=0 and np.max(k*dt/A[:,None])<=.2000000000001
del ku,kv,k
# Independent central metric gradient and energy numerical readback.
cc=np.r_[0,np.cumsum(.5*(ds[:-1]+ds[1:]))]
def slopes(h):
 u=(h[:,np.r_[1:N,0]]-h[:,np.r_[N-1,0:N-1]])/(2*du[:,None]);v=np.zeros_like(h);v[1:-1]=(h[2:]-h[:-2])/(cc[2:]-cc[:-2])[:,None];return u,v
def stats(h,rgb):
 u,v=slopes(h);g=np.hypot(u,v);out={}
 for name,mask in [("treated",treated),("body",body)]:
  w=A2[mask];a=np.average(u[mask]**2,weights=w);b=np.average(v[mask]**2,weights=w);out[name]=(a,b,a+b,b/a)
 un=(np.roll(h,-1,axis=1)-np.roll(h,1,axis=1))*(N/(2*.58));vn=(np.roll(h,-1,axis=0)-np.roll(h,1,axis=0))*(N/(2*L));G=np.hypot(un,vn)
 length=np.sqrt(1+un*un+vn*vn);enc=np.rint(np.clip(np.stack([-un/length,-vn/length,1/length],axis=2)*.5+.5,0,1)*255).astype(np.uint8)
 assert np.array_equal(enc,rgb)
 dec=rgb.astype(float)*(2./255)-1;norm=np.linalg.norm(dec,axis=2);assert dec[:,:,2].min()>0
 return out,np.percentile(g[halo],99),g[halo].max(),np.sqrt(np.mean(G**2)),np.percentile(G,99),np.max(abs(norm-1))
rgb1=Z["new_rgb"];assert np.array_equal(rgb0[~allowed],rgb1[~allowed]);assert np.count_nonzero(np.any(rgb0!=rgb1,axis=2))==e["changed_texels"]
o=stats(h0,rgb0);n=stats(h1,rgb1)
for j,suffix in [(o,"old"),(n,"new")]:
 for key in ["body","treated"]:
  ev=e["body_energy_"+suffix] if key=="body" else e[key+"_"+suffix]
  assert np.allclose(j[0][key],list(ev.values()),atol=1e-15,rtol=1e-12)
for i,key in enumerate(["halo_p99_before_after","halo_max_before_after","nominal_slope_RMS","nominal_slope_p99","normal_decode_unit_error"],1):
 assert np.allclose([o[i],n[i]],e[key],atol=1e-14,rtol=1e-12)
red=1-n[0]["treated"][2]/o[0]["treated"][2];dirred=1-n[0]["treated"][3]/o[0]["treated"][3]
assert abs(red-e["treated_energy_reduction"])<1e-12 and abs(dirred-e["treated_direction_ratio_reduction"])<1e-12 and red>.4 and not e["gates"]["treated_energy_10_40"] and not e["preflight_pass"]
assert len(e["step_log"])==12 and all(z["step"]==i+1 and z["mass_rel"]<=1e-10 and z["outside_exact"] and z["finite"] for i,z in enumerate(e["step_log"]))
assert not list(p.glob("*.glb")) and not list(p.glob("*.png"))
print("shape",h0.shape,"support",int(active.sum()),int(treated.sum()),int(halo.sum()),int(body.sum()),"changed",e["changed_texels"],"mass0",mass,"mass_error_rel",abs(diff)/den,"extrema",h0.min(),h0.max(),h1.min(),h1.max(),"dt",dt)
print("old",o,"new",n,"treated reduction",red,"direction reduction",dirred)
