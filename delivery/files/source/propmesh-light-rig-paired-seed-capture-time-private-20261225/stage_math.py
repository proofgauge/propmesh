"""L1-C fixed physical sweep/card/light + geometric mask. No external assets."""
from pathlib import Path
import json
import numpy as np
CAMERA=Path(__file__).resolve().parent.parent/"propmesh-shoulder-private-20261225"/"camera.json"
def normalize(x):
 x=np.asarray(x,dtype=float);return x/np.linalg.norm(x,axis=-1,keepdims=True)
from scipy.ndimage import distance_transform_edt,gaussian_filter
H=.2390013188123703
RADIUS=1.5
SWEEP_R=.24
CARD_R=.85
CARD_X=.90
CARD_Y=-.35
CARD_W=2.
CARD_H=.90
KEY_C=np.array([-1.4,-1.8,1.75])
KEY_SIZE=2.4
KEY_POWER=135.
N_ARC=128
N_RAMP=64
BANDS=((.12,.24),(.30,.42),(.48,.60),(.70,.80))
def source_bounds():
 c=json.loads(CAMERA.read_text());mi,ma=np.array(c['base_bounds'],np.float32);t=(mi+ma)*np.float32(.5)
 assert float(np.max(ma-mi))==H
 return c,t.astype(float)
def stage(sign,t,h=H,roll=True):
 assert sign in (1,-1) and np.isfinite(t).all() and h==H
 th=np.linspace(0,np.pi/2,N_ARC+1)
 # Exact unchanged back arc and wall; one limited foreground continuous slope.
 back=np.vstack((np.stack((1+RADIUS*np.sin(th),RADIUS*(1-np.cos(th))),axis=1),[2.5,4.]))
 back[0]=[1.,0.];back[-2]=[2.5,1.5]
 nb=np.vstack((np.stack((np.zeros_like(th),-sign*np.sin(th),np.cos(th)),axis=1),[0,-sign,0]))
 nb[0]=[0,0,1];nb[-2]=[0,-sign,0]
 if roll:
  r=np.linspace(0,1,N_RAMP+1);f=r**3*(10-15*r+6*r*r);der=(.1/1.5)*30*r*r*(1-r)*(1-r)
  front=np.vstack(([-6.,-.1],np.stack((-2.5+1.5*r,-.1+.1*f),axis=1)));front[-1]=[-1.,0.]
  nf=np.vstack(([0,0,1],normalize(np.stack((np.zeros_like(r),-sign*der,np.ones_like(r)),axis=1))))
 else:
  front=np.array([[-6.,0.]])
  nf=np.array([[0.,0.,1.]])
 p=np.vstack((front,back));norm=np.vstack((nf,nb))
 v=np.empty((2*len(p),3),np.float32)
 v[:,0]=np.tile(t[0]+h*np.array([-4.,4.]),len(p));v[:,1]=np.repeat(t[1]+h*sign*p[:,0],2);v[:,2]=np.repeat(h*p[:,1],2)
 f=np.array([[2*i,2*i+1,2*i+3,2*i+2] for i in range(len(p)-1)],dtype=np.int32)
 if sign<0:f=f[:,::-1].copy()
 vn=np.repeat(norm,2,axis=0).astype(np.float32)
 # Passive one-sided card face: N = (-sign, 0, 0), true finite plane.
 cp=np.array([[CARD_X,CARD_Y-CARD_W/2,-CARD_H/2],[CARD_X,CARD_Y-CARD_W/2,CARD_H/2],[CARD_X,CARD_Y+CARD_W/2,CARD_H/2],[CARD_X,CARD_Y+CARD_W/2,-CARD_H/2]],float)
 cp[:,0:2]*=sign;card=(t[None,:]+h*cp).astype(np.float32)
 cf=np.array([[0,1,2,3]],np.int32)
 return dict(sweep_v=v,sweep_f=f,sweep_normals=vn,card_v=card,card_f=cf,key_center=(t+h*KEY_C*np.array([sign,sign,1])).astype(np.float32),key_size=h*KEY_SIZE,key_power=h*h*KEY_POWER)
