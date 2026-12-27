from continuity import *
out=Path('work/out')
files=sorted(out.glob('check-*.exr'))
assert len(files)==6
rows=[]
for f in files:
    key=f.stem.split('-')[1]
    source=next(Path('work/inputs').glob(key+'.*'))
    settings=json.loads((out/'blender'/(key+'.json')).read_text())
    expected=grade(read(source)[0],[settings[s] for s in ('ev','shadows','warmth')])
    output=read(f)[0]
    maximum=float(np.max(np.abs(expected-output)))
    assert maximum<.00001
    rows.append([key,source.suffix,maximum,float(np.mean(delta(expected,output)))])
table('blender.csv','id input max_linear_difference mean_dE76'.split(),rows)
print('peak',max(r[2] for r in rows))
