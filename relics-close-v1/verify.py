"""Validate the API, rebuild the GLBs, check evidence characters, mounts, view frusta and film."""
import ast,importlib.util,zipfile,subprocess
from cards import *
from poses import place as attach
import export

def test_cards():
    letters=json.loads((ROOT/'readings.json').read_text())
    lens=[];counts=[];holds=[]
    assert {f.name for f in ROOT.glob('*.part.json')}=={n+'.part.json' for n in names}
    for k in names:
        c=json.loads((ROOT/(k+'.part.json')).read_text())
        assert c['kind']=='prop' and c['name']==k and c['words']
        assert c['module']=='build.py'
        ref=importlib.util.spec_from_file_location('piece',ROOT/c['module'])
        m=importlib.util.module_from_spec(ref)
        ref.loader.exec_module(m)
        call=ast.parse(c['call'],mode='eval').body
        assert call.func.id=='make'
        s=getattr(m,call.func.id)(*[ast.literal_eval(n) for n in call.args],
            **{x.arg:ast.literal_eval(x.value) for x in call.keywords})
        assert not c.get('stand') and not c.get('seat'), 'Props carry no human platforms'
        original=ROOT/'models'/(k+'.glb')
        check=ROOT/'work'/(k+'.glb')
        export.save(s,check)
        glb=original.read_bytes()
        assert check.read_bytes()==glb,k
        d=json.loads(glb[20:20+struct.unpack_from('<I',glb,12)[0]])
        ins=d['asset']['extras']['reading']
        if k in letters:
            obj,line=letters[k];line=line.replace(' ','')
            assert len(line)==len(s.letters) and ins.replace(' ','')==line
            for i,ch in enumerate(line):
                counts.append([k,obj,i+1,ch,s.letters[i],int(ch!=s.letters[i])])
                assert ch==s.letters[i]
        else:assert not s.letters and not ins
        parts=load(k)
        p=np.vstack([v for v,f in parts])
        assert all(np.isfinite(v).all() and f.min()>=0 and f.max()<len(v) for v,f in parts)
        assert abs(np.ptp(p,0)-c['size_m']).max()<1e-6
        assert abs(np.ptp(p,0)*1000-spec[names.index(k)][2]).max()<.001
        for j,shot in enumerate(c['views']):
            eye=V(shot['eye']);axis=unit(V(shot['look'])-eye)
            right=unit(np.cross(axis,Z));up=np.cross(right,axis)
            v=p-eye;dist=v@axis
            assert dist.min()>1.8*np.ptp(p,0).max()
            xy=(v@V([right,up]).T)/dist[:,None]*shot['lens']/36*[1.,1.2]
            margins=.5-abs(xy)
            fill=np.ptp(xy,axis=0)
            assert margins.min()>.02,(k,j,margins.min())
            if j==0:assert fill[1]>=.8,(k,j,fill)
            assert len(np.unique(np.floor(xy*24),axis=0))>10
            # Only the free-standing prop is in the viewer. No occluder is allowed
            # inside the camera near zone, even if the view passes through a ring.
            lens.append([k,j,len(glb),round(fill[1]*100,3),round(100*margins.min(),3),float(dist.min())])
        stored=json.loads((ROOT/'poses.json').read_text())[k]
        assert stored==define(k,parts)
        for mode in ('rest','grasp','palm'):
            T,q=attach(k,mode)
            assert np.allclose(T[:3,:3].T@T[:3,:3],np.eye(3))
            if mode=='grasp':
                gaps=np.linalg.norm(q[::2]-q[1::2],axis=1)
                assert np.all((gaps>.0002)&(gaps<.095))
                gap=max(gaps)
            else:
                heights=p@T[2,:3]+T[2,3]
                assert abs(heights.min())<.00001 and np.max(abs(q[:,2]))<.001
                gap=max(abs(q[:,2]))
            holds.append([k,mode,len(q),round(1000*gap,6)])
        print(k,'identical GLB',len(s.letters),'letters',flush=True)
    write('views','model frame bytes height_pct margin_pct nearest_m',lens)
    write('contacts','model pose pads span_or_support_error_mm',holds)
    write('text','model accession position source cut mismatch',counts)
def write(name,header,rows):
    with (ROOT/(name+'.csv')).open('w',newline='') as f:
        w=csv.writer(f,lineterminator='\n');w.writerow(header.split());w.writerows(rows)
def test_films():
    rows=[]
    for k in ['arc-chalice','arc-solidus','arc-sherd','arc-denarius','kindle']:
        f=ROOT/'work/movies'/(k+'.mp4')
        w,h,n=(736,480,120) if k=='kindle' else (704,560,72)
        proc=subprocess.Popen(['ffmpeg','-loglevel','error','-i',str(f),'-an','-f','rawvideo','-pix_fmt','gray','pipe:1'],stdout=subprocess.PIPE)
        dy=[];flash=[];frames=[];i=0
        while True:
            b=proc.stdout.read(w*h)
            if not b:break
            a=np.frombuffer(b,dtype='B').reshape(h,w).astype('i')
            if not i:first=a
            else:
                diff=np.abs(a-last)
                dy.append(diff.mean());flash.append((diff>85).mean())
            if k=='kindle':frames.append([(a[:206,:w//2]>215).sum(),(a[:206,w//2:]>215).sum()])
            last=a;i+=1
        assert proc.wait()==0 and i==n
        assert max(flash)<.005,(k,max(flash))
        if k=='kindle':
            A=np.array(frames)
            lit=(A>200).astype(int)
            assert lit[0].sum()==lit[-1].sum()==0 and lit[58].sum()==2
            assert np.all(np.abs(np.diff(lit,axis=0)).sum(0)==2)
            angle=0.
        else:
            a=np.deg2rad([-62,-32]);d=unit(xyz(sin(a),-.74*cos(a),.67260687*cos(a)))
            angle=np.rad2deg(np.arccos(d[0]@d[1]))
            assert abs(angle-30)<.001 and np.abs(last-first).mean()>1.
        rows.append([k,n,round(angle,5),round(max(dy),4),round(max(flash)*100,5)])
    write('motion','clip frames degrees peak_mean_step peak_over_85_pct',rows)
if __name__=='__main__':
    if not sys.argv[1:] or 'cards' in sys.argv:test_cards()
    if not sys.argv[1:] or 'films' in sys.argv:test_films()
