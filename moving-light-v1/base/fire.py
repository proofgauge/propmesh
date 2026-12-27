"""Light animation and range measurement from fire-v1."""
import math
import numpy as np
FPS=24
def power(kind,t,seed):
    phase=seed*1.726
    if kind=='torch':
        return 1+.017*math.sin(5.214*t+phase)+.002*math.sin(math.tau*.31*t+phase*.523)
    if kind=='campfire':
        return 1+.017*math.sin(math.tau*.753*t+phase)+.002*math.sin(math.tau*.31*t+phase*.523)
    base=.203 if kind=='coals' else .473
    return 1+.016*math.sin(math.tau*t*base+phase)+.004*math.sin(math.tau*t*base*1.734+phase*.431)

def measure(values):
    a=np.asarray(values,dtype='d')
    d=np.diff(a)
    c=np.sign(d)
    for i in range(1,len(c)):
        if c[i]==0:c[i]=c[i-1]
    turn=np.r_[0.,(c[1:]*c[:-1]<0).astype(float)]
    cycles=np.r_[0.,np.convolve(turn,np.ones(FPS))[:len(c)]]*.5 if len(c) else np.zeros(1)
    return dict(range_pct=float(np.ptp(a)*100/a.min()),fastest_hz=float(cycles.max()),
                largest_step_pct=float(abs(d).max(initial=0)*100/a.min())),cycles
