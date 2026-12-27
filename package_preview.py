"""Build an offline comparison archive with a strict decimal 25 MB ceiling."""
from pathlib import Path
import zipfile
import csv
import json
import os
from report import SHOTS,audit

def build():
    audit()
    media=Path('build/exhibit')
    metrics={}
    for r in csv.DictReader(Path('qa/summary.csv').open()):
        metrics[r['shot']]=[f"{float(r[k]):.2f}" for k in ('ordinary_mae','mae')]
        metrics[r['shot']].append(f"{float(r['ratio_mae'])*100:.1f}")
    html=Path('gallery.html').read_text().replace('/*METRICS*/{}',json.dumps(metrics))
    dest=Path('preview/steady-render-v1.zip')
    dest.parent.mkdir(exist_ok=True)
    draft=Path('build/preview.part')
    with zipfile.ZipFile(draft,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        z.writestr('index.html',html)
        for key in SHOTS:
            for suffix in ['.mp4','-2x.png']:
                src=media/(key+suffix)
                if src.stat().st_size<1000:
                    raise ValueError('Empty media')
                z.write(src,src.name)
        for n in ['QA.ja.md','SOURCES.ja.md','LIMITS.ja.md','直し方.md','REPRODUCE.ja.md',
                  'qa/summary.csv','qa/bench.csv','qa/errors.csv']:
            z.write(n,n)
        for key in SHOTS:
            for suffix in ('.csv','.json','-decoded.json'):
                n=f'qa/{key}{suffix}'
                z.write(n,n)
    with zipfile.ZipFile(draft) as z:
        if z.testzip() is not None:
            raise OSError('Archive integrity check failed')
    if draft.stat().st_size>25_000_000:
        raise ValueError('Over 25 MB. Use a lower exhibit.py --rate')
    os.replace(draft,dest)
    print(dest,dest.stat().st_size)


if __name__=='__main__':
    build()
