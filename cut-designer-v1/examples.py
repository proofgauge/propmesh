"""All input tables are synthetic. No names, productions or real dialogue."""
import random
from pathlib import Path
from cuts import save

HERE=Path(__file__).resolve().parent
PLACES=['庭','浜','丘','小屋','水場','木立','橋']
PITCH=['wide','medium','close','detail']
ITEM=['輪','器','布','灯り','石','手元']
def clean(n,seed):
    rng=random.Random(seed)
    seq=[]
    for i in range(n):
        j=i%6
        a=PLACES[(i//6+seed)%len(PLACES)]
        size=PITCH[(i+seed)%4]
        seq.append(dict(id=f'R{i+1:03d}',place=a,person='AB'[i%2],scale=size,
          angle=(49*j+seed*91+rng.randint(-8,8))%360,gaze=1 if i%2==0 else -1,
          light=round(rng.uniform(.346,.644),3),seconds=round(rng.uniform(1.2,7.2),2),
          words='語句'+str(i%7) if j in (2,3) else '',
          action=['置く','振り向く','見る','持つ','渡す','置く'][j],
          prop=ITEM[(i//2)%len(ITEM)],looks_at='BA'[i%2]))
    return seq

def bench(seed=14):
    rng=random.Random(seed)
    # Thirty disjoint locations, each with its own planned failure.
    seq=clean(190,seed)
    expected=[]
    order=['scale','axis','gaze','light','hold']*6
    rng.shuffle(order)
    for b,k in enumerate(order):
        i=6*b+3
        a,r,c=seq[i-1:i+2]
        if k=='scale':
            label=seq[i-2]['scale']
            a['scale']=label;r['scale']=label
            if c['scale']==label:c['scale']=PITCH[(PITCH.index(label)+1)%4]
        if k=='axis':
            if a['scale']=='detail' and r['scale']=='wide':a['scale']='medium'
            r['angle']=(a['angle']+rng.randint(-9,9))%360
        if k=='gaze':r['gaze']=a['gaze'];c['cross']=True
        if k=='light':
            a['light']=.26;r['light']=.83;c['light']=.58
            seq[i-2]['light']=.42
        if k=='hold':r['seconds']=round(rng.uniform(10.2,15.),2)
        expected.append([r['id'],k])
    return seq,expected

def controls(n):
    # Distinct clean sequences with long observations, looks and deliberate cuts.
    rows=clean(100,n)
    for i in range(7,99,10):
        r=rows[i]
        if n==1:r.update(seconds=18,events=[6,11.5])
        if n==2:r.update(seconds=13,deliberate=True)
        if n==3:
            r['angle']=rows[i-1]['angle']
            r['scale']=PITCH[(PITCH.index(rows[i-1]['scale'])+2)%4]
    return rows

def triptychs():
    rows=clean(3,9)
    for i,r in enumerate(rows):
        r.update(place='庭',scale='medium',prop='器',words='',angle=[10,50,95][i],
          light=.53,action=['持つ','渡す','置く'][i],seconds=3)
    pair=clean(3,4)
    for i,r in enumerate(pair):
        r.update(place='浜',scale=['wide','medium','close'][i],light=.64,words='',
           action='見る',gaze=[1,-1,-1][i],prop='布')
    lamps=clean(3,4)
    for i,r in enumerate(lamps):
        r.update(place=['小屋','小屋','橋'][i],prop='輪',motif='輪',words='',
          light=[.31,.21,.87][i],action='見る',angle=i*90)
    return [rows,pair,lamps]

if __name__=='__main__':
    data,truth=bench()
    save(HERE/'trial.json',data)
    save(HERE/'truth.json',truth)
    for i in (1,2,3):save(HERE/f'good{i}.json',controls(i))
    save(HERE/'examples.json',triptychs())
