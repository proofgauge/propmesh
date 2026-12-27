"""Two independent controls. USNO solar formula for modern dates, JPL for antiquity."""
import csv,math
from pathlib import Path
import numpy as np
from base.orbit import at,midnight,direction
from schedule import ROOT,daylight


def usno(jd,lat,lon):
    # USNO 'Approximate Solar Coordinates', mean local time and spherical rotation.
    d=jd-2451545.
    q=280.459+.98564736*d
    g=math.radians(357.529+.98560028*d)
    lam=math.radians(q+1.915*math.sin(g)+.020*math.sin(2*g))
    e=math.radians(23.439-.00000036*d)
    ra=math.degrees(math.atan2(math.cos(e)*math.sin(lam),math.cos(lam)))
    dec=math.asin(math.sin(e)*math.sin(lam))
    angle=math.radians(360*((jd%1.0)-1)+lon+(q-ra)%360)
    phi=math.radians(lat)
    east=-math.sin(angle)*math.cos(dec)
    north=math.sin(dec)*math.cos(phi)-math.cos(dec)*math.sin(phi)*math.cos(angle)
    up=math.sin(phi)*math.sin(dec)+math.cos(phi)*math.cos(dec)*math.cos(angle)
    return math.degrees(math.atan2(east,north))%360,math.degrees(math.asin(up))


def check():
    rows=[]
    def add(source,date,hour,jd,lat,lon,body,az,alt):
        src=daylight(lat,lon,jd,.18)[body]
        da=abs((az-src['azimuth']+180)%360-180)
        dh=abs(alt-src['altitude'])
        error=math.degrees(math.acos(np.clip(direction(az,alt)[[0,2,1]]@src['dir'],-1,1)))
        rows.append([source,date,hour,jd,lat,lon,body,az,alt,src['azimuth'],src['altitude'],da,dh,error])
    with (ROOT/'tests/horizons.csv').open() as fh:
        for i,row in enumerate(csv.DictReader(fh)):
            jd=midnight('0030-04-07')+(i*.5-35.2/15)/24
            assert abs(jd-float(row['jd_ut']))<1.e-8
            for body in ('sun','moon'):
                add('DE441','0030-04-07',i/2,jd,31.8,35.2,body,float(row[body+'_az']),float(row[body+'_alt']))
    assert len(rows)==96
    for lat,lon,date in [(31.8,35.2,'2024-03-21'),(51.5,-.1,'2006-06-21'),(-33.9,151.2,'2021-12-17'),(40.,-105.,'1999-09-26')]:
        for hour in [6.,8.,10.,12.,14.,16.,18.]:
            jd=midnight(date)+(hour-lon/15)/24
            add('USNO',date,hour,jd,lat,lon,'sun',*usno(jd,lat,lon))
    with (ROOT/'numeric/angles.csv').open('w',newline='') as fp:
        csvout=csv.writer(fp,lineterminator='\n')
        csvout.writerow('ref,date,mean_hour,jd_ut,lat,lon,body,az_ref,alt_ref,az,alt,err_az_deg,err_alt_deg,sep_deg'.split(','))
        for row in rows:csvout.writerow([round(x,9) if isinstance(x,float) else x for x in row])
    for ref,body in [('DE441','sun'),('DE441','moon'),('USNO','sun')]:
        errors=np.array([r[-3:] for r in rows if r[0]==ref and r[6]==body])
        print(ref,body,len(errors),errors.max(0),flush=True)
        assert errors.max()<(.2 if ref=='DE441' else .5)


if __name__=='__main__':check()
