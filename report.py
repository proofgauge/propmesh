"""Read all images from disk, measure uncompressed RGB errors and validate timings."""
from pathlib import Path
import numpy as np
import csv
import math
import json
import sys
from analyze import errors
import passes


SHOTS=('chamber','folio','grove','letter')
ROOT=Path('build')
DIR=Path('qa')


def meta(path):
    return json.loads(path.with_suffix('.json').read_text())


def numbers(folder,i,bench):
    file=f'{i:03}.npy'
    ref,ordinary,steady=[folder/k/file for k in ['hq','ordinary','recon']]
    cost=meta(ordinary)
    timing=meta(ref)
    if timing['seconds']<=120 or cost['spp']!=bench['ordinary_spp']:
        raise ArithmeticError(f'{folder.name} {i} invalid reference duration or ordinary sample count')
    if i!=49 and timing['spp']<12:
        raise ArithmeticError('Reference sample count')
    h,b,s=[np.load(p) for p in [ref,ordinary,steady]]
    if not all(x.shape==(1080,1920,3) and x.dtype==np.uint8 for x in (h,b,s)):
        raise ValueError('need full-sized byte RGB')
    mae,rmse=errors(s,h)
    maeb,rmseb=errors(b,h)
    return dict(shot=folder.name,frame=i,reference_wall=timing['seconds'],
                reference_spp=timing['spp'] or 'time-limit',
                plain_cpu=cost['cpu'],plain_wall=cost['wall'],plain_spp=cost['spp'],
                mae=mae,ordinary_mae=maeb,ratio_mae=mae/maeb,
                rmse=rmse,ordinary_rmse=rmseb,ratio_rmse=rmse/rmseb)


def write(path,rows):
    with path.open('w',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def aggregate(rows):
    def get(key):
        return np.array([x[key] for x in rows])
    def rms(key):
        return float(np.sqrt(np.mean(get(key)**2)))
    rmse=rms('rmse')
    ordinary=rms('ordinary_rmse')
    mae=get('mae').mean()
    plain=get('ordinary_mae').mean()
    return dict(shot=rows[0]['shot'],frames=len(rows),min_reference_s=float(get('reference_wall').min()),
            mean_plain_cpu=float(get('plain_cpu').mean()),mae=mae,ordinary_mae=plain,
            ratio_mae=mae/plain,rmse=rmse,ordinary_rmse=ordinary,ratio_rmse=rmse/ordinary,
            peak_mae_ratio=get('ratio_mae').max(),peak_rmse_ratio=get('ratio_rmse').max(),
            worst_mae=int(get('frame')[get('ratio_mae').argmax()]),
            worst_rmse=int(get('frame')[get('ratio_rmse').argmax()]))


def audit():
    DIR.mkdir(exist_ok=True)
    calibration=[]
    by_shot=[]
    per_frame=[]
    problems=[]
    for key in SHOTS:
        d=ROOT/key
        bench=meta(d/'bench')
        calibration.append(bench)
        if bench['ordinary_cpu']<bench['budget_cpu']:
            problems.append((key,'ordinary CPU below budget'))
        if max(bench['ratio_mae'],bench['ratio_rmse'])>=.5:
            problems.append((key,'frame 49 comparison'))
        rows=[numbers(d,i,bench) for i in range(1,97)]
        per_frame+=rows
        for field in ['mae','ordinary_mae','rmse','ordinary_rmse']:
            if abs(rows[48][field]-bench[field])>.01:
                problems.append((key,'different calibration / sequence',field))
        summary=aggregate(rows)
        by_shot.append(summary)
        print(summary,flush=True)
        if max(summary['ratio_mae'],summary['ratio_rmse'])>=.5:
            problems.append((key,'sequence comparison'))
        if max(summary['peak_mae_ratio'],summary['peak_rmse_ratio'])>=.5:
            problems.append((key,'one or more frames exceed the ratio limit'))
        motion=meta(DIR/key)
        if motion['frames']!=96 or motion['stale'] or motion['peaks'] or motion['flashes']:
            problems.append((key,'motion'))
        if key=='chamber':
            for region in ['wall','upper']:
                for suffix in ['mean_std','pixel_std_mean','pixel_std_p95']:
                    if motion[region+'_'+suffix]>.5:
                        problems.append((key,region,suffix))
    write(DIR/'bench.csv',calibration)
    write(DIR/'errors.csv',per_frame)
    write(DIR/'summary.csv',by_shot)
    if problems:
        raise SystemExit(problems)


if __name__=='__main__':
    audit()
