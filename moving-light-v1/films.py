"""Render 8 s plates with time-invariant sampling. Save raw frames for inspection."""
import argparse,csv,time
from quick import View,WORK,ROOT,MOVIES,np,Image
WIDTH=864
DEST=WORK/'show'
QA=ROOT/'numeric'


def movie(name):
    start=time.perf_counter()
    view=View(name,WIDTH,spp=5,ao=12,taps=24)
    print(name,'prepared in',round(time.perf_counter()-start,2),flush=True)
    np.save(WORK/(name+'-regions.npy'),view.tags)
    with (WORK/(name+'.rgb')).open('wb') as f,(QA/(name+'-lights.csv')).open('w') as fd:
        csvout=csv.writer(fd,lineterminator='\n')
        csvout.writerow('frame seconds hour sun_alt sun_az sun_lux moon_alt moon_az moon_lux shadow_mean seconds_per_frame'.split()+
            [l['kind']+'_'+str(i)+'_cd' for i,l in enumerate(view.frames[0]['lamps'])])
        for i,entry in enumerate(view.frames):
            t=time.perf_counter()
            rgb=view.frame(entry)
            elapsed=time.perf_counter()-t
            f.write(rgb)
            if i in (0,48,96,144,191):
                Image.fromarray(rgb).save(WORK/(name+'-sample'+str(i)+'.jpg'),quality=95,subsampling=0)
            sun,moon=entry['sun'],entry['moon']
            assert np.isfinite(view.pixels).all()
            csvout.writerow([i,i/24,entry['hour'],sun['altitude'],sun['azimuth'],sun['lux'],
                moon['altitude'],moon['azimuth'],moon['lux'],float(view.direct.mean()),elapsed,
                *(x['cd'] for x in entry['lamps'])])
            if i%48==47:print(name,i+1,round(time.perf_counter()-start,2),flush=True)


def hours():
    DEST.mkdir(exist_ok=True)
    for i in range(5):
        view=View('clock'+str(i),1440,spp=7,ao=15,taps=28)
        rgb=view.frame(view.frames[0])
        Image.fromarray(rgb).save(DEST/('court-'+str(i+1)+'.jpg'),quality=95,subsampling=0)
        print('clock',i,flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('names',nargs='*')
    for name in p.parse_args().names or MOVIES+['clock']:
        if name=='clock':hours()
        else:movie(name)
