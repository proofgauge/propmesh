from pathlib import Path
import numpy as np,json,hashlib,time,resource
from scipy.fft import dstn,idstn
root=Path(__file__).resolve().parent; start=time.monotonic()
N=513; W=.020; dx=W/(N-1); border=32; act=N-2*border; L=dx*(act-1); K=act-2; TH=.004
seed=20261225;rng=np.random.default_rng(seed)
ky,kx=np.meshgrid(np.arange(1,K+1),np.arange(1,K+1),indexing='ij'); allow=(kx%2==0)|(ky%2==0); rad=kx*kx+ky*ky
z=rng.standard_normal((K,K));z[~allow]=0.
Bcoeff=z*np.exp(-.5*((np.pi*kx*.0006/L)**2+(np.pi*ky*.00015/L)**2))
ringP=np.bincount(rad[allow],weights=Bcoeff[allow]**2);ringN=np.bincount(rad[allow],minlength=len(ringP));pavg=np.divide(ringP,ringN,out=np.zeros_like(ringP),where=ringN>0)
Acoeff=np.zeros_like(z);Acoeff[allow]=np.sign(z[allow])*np.sqrt(pavg[rad[allow]])
def embed(c):
 h=np.zeros((N,N)); h[border+1:-border-1,border+1:-border-1]=idstn(c,type=1,norm='ortho');return h
def depth(h):
 H=h[int(.1*(N-1)):int(.9*(N-1))+1,int(.1*(N-1)):int(.9*(N-1))+1]; ds=[]
 for col in H.T:
  maxima=np.flatnonzero((col[1:-1]>col[:-2])&(col[1:-1]>col[2:]))+1
  minima=np.flatnonzero((col[1:-1]<col[:-2])&(col[1:-1]<col[2:]))+1
  for j in minima:
   m=np.searchsorted(maxima,j)
   if 0<m<len(maxima):ds.append(float((col[maxima[m-1]]+col[maxima[m]])*.5-col[j]))
 assert ds and min(ds)>0
 return dict(count=len(ds),mean=float(np.mean(ds)),p10=float(np.quantile(ds,.1)),p90=float(np.quantile(ds,.9)))
hA,hB=embed(Acoeff),embed(Bcoeff);cal=.0000175/depth(hB)['mean'];h=np.stack((hA,hB))*cal
u=np.linspace(-W/2,W/2,N,dtype=np.float64);X,Y=np.meshgrid(u,u);xy=np.stack((X,Y),-1).reshape(-1,2).astype(np.float32)
vid=np.arange(N*N,dtype=np.int32).reshape(N,N);a=vid[:-1,:-1].ravel();b=vid[:-1,1:].ravel();c=vid[1:,:-1].ravel();d=vid[1:,1:].ravel()
front=np.stack((np.stack((a,b,d),1),np.stack((a,d,c),1)),1).reshape(-1,3)
ib=np.r_[vid[0,:],vid[1:,-1],vid[-1,-2::-1],vid[-2:0:-1,0]];jb=np.roll(ib,-1);nb=np.arange(N*N,N*N+len(ib),dtype=np.int32);mb=np.roll(nb,-1);center=N*N+len(ib)
side=np.stack((np.stack((jb,ib,nb),1),np.stack((jb,nb,mb),1)),1).reshape(-1,3)
back=np.stack((mb,nb,np.full_like(nb,center)),1);F=np.vstack((front,side,back)).astype(np.int32)
backP=np.c_[np.vstack((xy[ib],np.zeros((1,2),np.float32))),np.full(len(ib)+1,-TH,np.float32)]
E=np.vstack((F[:,[0,1]],F[:,[1,2]],F[:,[2,0]])); UE,Inv,C=np.unique(np.sort(E,axis=1),axis=0,return_inverse=True,return_counts=True)
ori=np.bincount(Inv,weights=np.where(E[:,0]>E[:,1],1.,-1.));Nvert=len(xy)+len(backP);topo=bool(np.all(C==2)&np.all(ori==0)&(Nvert-len(UE)+len(F)==2))
del E,UE,Inv,C,ori
# Exact area-weighted PL norms and derivative moments over the full graph.
P=[];stats=[];rp=[]
for label,Z0 in zip(('A','B'),h):
 Z=Z0.astype(np.float32);Q=np.vstack((np.c_[xy,Z.ravel()],backP)).astype(np.float32);P.append(Q)
 t=Q[F].astype(np.float64);edges1=t[:,1]-t[:,0];edges2=t[:,2]-t[:,0];nn=np.cross(edges1,edges2);area=.5*np.linalg.norm(nn,axis=1);vol=float(np.einsum('ij,ij->i',t[:,0],nn).sum()/6.)
 nfront=len(front);pr=nn[:nfront,2];ar=pr*.5;z3=t[:nfront,:,2];area_sum=ar.sum();means=z3.mean(1);mean=float(np.dot(ar,means)/area_sum);s_sq=(np.sum(z3*z3,axis=1)+z3[:,0]*z3[:,1]+z3[:,1]*z3[:,2]+z3[:,2]*z3[:,0])/6.;sq=float(np.sqrt(max(0,np.dot(ar,s_sq)/area_sum-mean**2)))
 grad=-nn[:nfront,:2]/pr[:,None];gm=(ar[:,None]*grad).sum(0)/area_sum;cov=((grad-gm).T*ar)@(grad-gm)/area_sum;ev=np.linalg.eigvalsh(cov);ratio=float(ev[-1]/ev[0]);G2=float(np.dot(ar,np.sum(grad**2,axis=1))/area_sum)
 coeff=dstn(Z[border+1:-border-1,border+1:-border-1].astype(float),type=1,norm='ortho');RP=np.bincount(rad.ravel(),weights=(coeff**2).ravel(),minlength=int(rad.max())+1);rp.append(RP)
 dep=depth(Z.astype(float));gap=float(Z.min()+TH);boundary=np.all(Z[[0,-1]]==0)&np.all(Z[:,[0,-1]]==0)
 stats.append(dict(name=label,min_face_area_m2=float(area.min()),min_front_proj_double_area_m2=float(pr.min()),min_gap_m=gap,positive_volume_m3=vol,front_xy_area_m2=float(area_sum),mean_m=mean,Sq_m=sq,grad_mean=gm.tolist(),grad_cov=cov.tolist(),grad_eig_ratio=ratio,grad_sq=G2,depth=dep,full_xy_partition=bool(np.all(pr>0)&np.all(np.diff(Q[:N*N,0].reshape(N,N),axis=1)>0)&np.all(np.diff(Q[:N*N,1].reshape(N,N),axis=0)>0)),zero_boundary=bool(boundary),pos_sha256=hashlib.sha256(Q.tobytes()).hexdigest()))
 del t,nn,area,edges1,edges2,grad,coeff
P=np.stack(P); rp=np.stack(rp); high=np.arange(rp.shape[1])>=(2*L/.0005)**2
rel=lambda x,y:abs(x-y)/max(abs(x),abs(y),1e-300)
err=dict(Sq=rel(stats[0]['Sq_m'],stats[1]['Sq_m']),gradient_sq=rel(stats[0]['grad_sq'],stats[1]['grad_sq']),powerL1=float(np.abs(rp[0]-rp[1]).sum()/max(rp.sum(1))),high_powerL1=float(np.abs(rp[0,high]-rp[1,high]).sum()/max(rp[:,high].sum(1))),volume=rel(stats[0]['positive_volume_m3'],stats[1]['positive_volume_m3']))
# Height graph (PL) and flat back partition XY exactly; vertical side strips disjoint
# except intended shared boundary. Positive gap means no cross-layer crossings.
gates=dict(topology=topo,all_area=all(s['min_face_area_m2']>0 and s['min_front_proj_double_area_m2']>0 for s in stats),graph=all(s['full_xy_partition'] for s in stats),thickness=all(s['min_gap_m']>=.0039 for s in stats),volume=all(s['positive_volume_m3']>0 for s in stats) and err['volume']<=1e-6,same_back_boundary=bool(np.array_equal(P[0,N*N:],P[1,N*N:]) and np.array_equal(P[0,ib],P[1,ib]) and np.array_equal(P[0,:N*N,:2],P[1,:N*N,:2]) and all(s['zero_boundary'] for s in stats)),Sq=err['Sq']<=.02,grad_sq=err['gradient_sq']<=.02,power=err['powerL1']<=.02,highpower=err['high_powerL1']<=.02,depth=all(.000015<=s['depth']['mean']<=.000020 for s in stats),orient_A=stats[0]['grad_eig_ratio']<=1.10,orient_B=stats[1]['grad_eig_ratio']>=2 and stats[1]['grad_cov'][1][1]>stats[1]['grad_cov'][0][0])
np.savez_compressed(root/'fields.npz',height=P[:,:N*N,2].reshape(2,N,N),positions=P,faces=F,front_faces=front,boundary=ib,radial_power=rp)
r=dict(source='own fixed sine-spectrum smoothing proxy',seed=seed,n=N,active_n=act,dx_m=dx,width_m=W,thickness_m=TH,active_width_m=L,border_cells=border,sigma_ours_m=[.0006,.00015],shared_calibration=cal,vertices=Nvert,faces=len(F),fields_sha256=hashlib.sha256((root/'fields.npz').read_bytes()).hexdigest(),stats=stats,errors=err,gates={k:bool(v) for k,v in gates.items()},pass_all=bool(all(gates.values())),cpu_s=time.process_time(),wall_s=time.monotonic()-start,rss_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
(root/'preflight.json').write_text(json.dumps(r,indent=2,allow_nan=False));print(json.dumps(r,indent=2,allow_nan=False),flush=True)
raise SystemExit(0 if r['pass_all'] else 2)
