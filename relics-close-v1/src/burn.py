import numpy as np
def smooth(v):
    v=np.clip(v,0,1)
    return v*v*(3-2*v)
def levels(t):
    starts=np.array([.16,1.06]);ends=np.array([3.21,4.11])
    return smooth((t-starts)/.64)*smooth((ends+.57-t)/.57)
def weights(t):
    h=levels(t)
    return np.r_[1-h,h*(.163+.124*np.sin(t*4.53+np.array([.31,-1.71])))]
def flames(p):
    out=[];tips=[]
    for side in (-1,1):
        v=p[:,0]*side>0
        section=p[v]
        pivot=section[section[:,2]<section[:,2].min()+.00005].mean(0)
        tips.append(pivot)
        out.append(np.where(v[:,None],pivot-p,0.))
    for i,side in enumerate((-1,1)):
        v=p[:,0]*side>0
        delta=np.zeros_like(p);z=p[v,2]-tips[i][2]
        delta[v,0]=z*z*3.2;delta[v,2]=-z*.33
        out.append(delta)
    return np.array(out),np.array(tips)
