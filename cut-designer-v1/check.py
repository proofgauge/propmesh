"""Regressions, timings, blinded two-choice evaluation and manual tally."""
from pathlib import Path
import argparse, csv, json, random, statistics, time
from tempfile import TemporaryDirectory
from examples import bench,clean,triptychs,HERE
from cuts import analyse,save

def read(name):return json.loads((HERE/name).read_text(encoding='utf-8'))

def pairs():
    rows=read('trial.json')
    predictions=analyse(rows)['issues']
    # Use the same option bank on both sides, no method labels in the ballot.
    # Mix within each diagnosis before sampling four examples per class.
    rng=random.Random(731)
    pool=[a for p in predictions for a in p['proposals']]
    candidates=[]
    for key in ('hold','gaze','scale','axis','light'):
        candidates.extend(rng.sample([p for p in predictions if key in p['reasons']],4))
    rng.shuffle(candidates)
    questions=[];key=[]
    sides=list("AB"*10)
    rng.shuffle(sides)
    for i,p in enumerate(candidates):
        idx=next(j for j,r in enumerate(rows) if r['id']==p['id'])
        lean=p['proposals'][0]
        alt=rng.choice([a for a in pool if a['description']!=lean['description']])
        def label(a):return a['description']+f"（+{a['added_shots']}枚）"
        choices=list(map(label,[lean,alt]))
        if sides[i]=='B':choices.reverse()
        q=f'Q{i+1:02d}'
        questions.append(dict(id=q,sequence=rows[idx-2:idx+1],A=choices[0],B=choices[1]))
        key.append('AB'[choices.index(label(lean))])
    return questions,key

def tally(path):
    _,answers=pairs()
    votes=path.read_text(encoding='utf-8').split()
    if len(votes)!=20 or set(votes)-set('AB='):raise ValueError('20 votes: A B or =')
    score=sum(a==b for a,b in zip(votes,answers))
    print('tool',score,'tie',votes.count('='),'random',20-score-votes.count('='),'passed',score>=16)

def compare(data,truth):
    before=json.dumps(data)
    report=analyse(data)
    assert report==analyse(data) and json.dumps(data)==before
    actual={(a['id'],k) for a in report['issues'] for k in a['reasons']}
    expected=set(map(tuple,truth))
    assert actual==expected,actual^expected
    for note in report['issues']:
        x,y=note['proposals']
        assert x['change']!=y['change'] and x['description']!=y['description']
        assert all(isinstance(a['added_shots'],int) and a['added_shots']>=0 for a in (x,y))
    return len(expected&actual),len(actual-expected)

def edges():
    from PIL import Image,ImageDraw
    a,b=clean(2,4)
    a.update(angle=357,scale='wide',light=.12)
    b.update(angle=2,scale='medium',light=.47)
    compare([a,b],[(b['id'],'axis'),(b['id'],'light')])
    a['seconds']=10
    compare([a],[])
    a['seconds']=20
    a['events']=[10]
    compare([a],[])
    a['events']=[9]
    r=analyse([a])['issues'][0]
    assert r['proposals'][0]['change']['at_s']>9
    a.update(seconds=6,events=[])
    compare([a,dict(a,id='S2')],[('S2','hold'),('S2','axis')])
    a.update(light=.23)
    b.update(light=.25,angle=45,person=a['person'],action=a['action'],gaze=-a['gaze'])
    compare([a,b],[(b['id'],'gaze')])
    # Head turns, axis crossings and deliberate rests are distinct exceptions.
    b['cross']=True
    compare([a,b],[])
    for bad in (dict(a,seconds=-1),dict(a,light=float('nan')),dict(a,events=[2,1]),dict(a,gaze=True)):
        try:analyse([bad])
        except ValueError:pass
        else:raise AssertionError('bad row accepted')
    with TemporaryDirectory() as f:
        im=Image.new('RGB',(120,80),'#212021')
        ImageDraw.Draw(im).rectangle((30,18,70,66),fill='white')
        im.save(Path(f)/'a.png')
        Image.new('RGB',(12,8),'white').save(Path(f)/'b.png')
        r=analyse([dict(a,thumb='a.png'),dict(b,thumb='b.png')],f)
        assert 'light' in r['issues'][0]['reasons']
        r=analyse([dict(a,thumb='a.png'),dict(b,angle=358,thumb='a.png')],f)
        assert r['issues'][0]['proposals'][1]['method']=='shape-match'
    for t in triptychs():
        result=analyse(t)['issues']
        assert len(result)==1 and result[0]['id']==t[2]['id']
        op=result[0]['proposals'][0]['change']
        if 'in_luma' in op:
            t[1]['light']=op['out_luma'];t[2]['light']=op['in_luma']
        else:t[2].update(op)
        compare(t,[])

def run():
    tests=[]
    data=read('trial.json')
    assert data==bench()[0]
    for label,table,truth in [('trial',data,read('truth.json')),('reserve',*bench(27)),
            *[(f'good{i}',read(f'good{i}.json'),[]) for i in [1,2,3]]]:
        hits,fp=compare(table,truth)
        tests.append((label,len(table),len(truth),hits,fp))
    edges()
    with (HERE/'results.csv').open('w',newline='',encoding='utf-8') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['table','shots','planted','found','unexpected']);w.writerows(tests)
    q,sides=pairs()
    assert len(q)==20 and sides.count('A')==sides.count('B')==10
    save(HERE/'ballot.json',q)
    elapsed=[]
    for i in range(51):
        t=time.process_time()
        json.dumps(analyse(read('trial.json')),ensure_ascii=False)
        elapsed.append(time.process_time()-t)
    assert max(elapsed)<10
    print(tests,'median and max CPU seconds',statistics.median(elapsed),max(elapsed))

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--votes',type=Path)
    a=p.parse_args()
    if a.votes:tally(a.votes)
    else:run()
