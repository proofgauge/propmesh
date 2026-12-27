"""Build an offline comparison archive with a strict decimal 25 MB ceiling."""
from pathlib import Path
import zipfile
import csv
import json
import os
import numpy as np
import fusion
from report import SHOTS,audit

def worst_details(target):
    """For each shot, show the worst RMSE ratio frame and its highest-MSE tile."""
    rows=[]
    for record in csv.DictReader(Path('qa/summary.csv').open()):
        key=record['shot']
        frame=int(record['worst_rmse'])
        path=Path('build')/key
        images=[np.load(path/part/f'{frame:03}.npy') for part in ['hq','ordinary','recon']]
        ref,_,current=images
        error=np.square(ref.astype('f')-current)
        grid=error.reshape(6,180,6,320,3).mean(axis=(1,3,4))
        j,i=np.unravel_index(grid.argmax(),grid.shape)
        tile=np.s_[j*180:(j+1)*180,i*320:(i+1)*320]
        row=np.hstack([x[tile] for x in images])
        rows.append(row.repeat(2,0).repeat(2,1))
    fusion.png(target,np.vstack(rows))


def build():
    audit()
    media=Path('build/exhibit')
    worst_details(media/'peaks.png')
    metrics={}
    worst=[]
    for r in csv.DictReader(Path('qa/summary.csv').open()):
        worst.append(r['worst_rmse'])
        metrics[r['shot']]=[f"{float(r[k]):.2f}" for k in ('ordinary_mae','mae')]
        metrics[r['shot']].append(f"{float(r['ratio_mae'])*100:.1f}")
    html=Path('gallery.html').read_text().replace('/*METRICS*/{}',json.dumps(metrics))
    html=html.replace('/*PEAKS*/','、'.join(worst))
    dest=Path('preview/steady-render-v1.zip')
    dest.parent.mkdir(exist_ok=True)
    draft=Path('build/preview.part')
    with zipfile.ZipFile(draft,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        z.writestr('index.html',html)
        z.write(media/'peaks.png','peaks.png')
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
