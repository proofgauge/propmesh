"""Evaluate predeclared apparent row width gate; do not change threshold."""
from pathlib import Path
import json
p=Path(__file__).resolve().parent
d=json.load(open(p/'contour-metrics.json'))
out={}
for sign in ('+1','-1'):
 cases=[]
 for i,t in enumerate((24,30,36)):
  a=d['axial-'+sign][i]['width_by_H'];b=d['lower-'+sign][i]['width_by_H']
  rows={}
  for q in ('0.05','0.1','0.2'):
   targets=[d[r][i]['width_by_H'][q] for r in ('reference1','reference2')]
   A=a[q];B=b[q];errsA=[abs(A-v) for v in targets];errsB=[abs(B-v) for v in targets]
   rows[q]={'A':A,'B':B,'ref':targets,'err_A':errsA,'err_B':errsB,'both_closer':all(x<y for x,y in zip(errsB,errsA))}
  cases.append({'threshold':t,'rows':rows,'pass':sum(r['both_closer'] for r in rows.values())>=2})
 out[sign]=cases
print(json.dumps(out,indent=2))
(p/'contour-evaluation.json').write_text(json.dumps(out,indent=2))
print('ALL_NUMERIC_GATES',all(r['pass'] for rows in out.values() for r in rows))
