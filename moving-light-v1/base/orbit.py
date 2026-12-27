"""Apparent topocentric positions in airless horizontal coordinates."""
import math

import astronomy as astro
import numpy as np
import erfa



def midnight(date, calendar='auto'):
    """JD at UT midnight. Positive years, astronomical month numbering."""
    y, m, d = map(int, date.split('-'))
    if calendar == 'auto':
        if (1582, 10, 4) < (y, m, d) < (1582, 10, 15):
            raise ValueError('Calendar reform gap. Set --calendar explicitly.')
        calendar = 'julian' if (y, m, d) < (1582, 10, 15) else 'gregorian'
    leap = y % 4 == 0 and (calendar == 'julian' or y % 100 != 0 or y % 400 == 0)
    if not (1 <= y <= 9999 and 1 <= m <= 12 and
            1 <= d <= (31, 28+leap, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31)[m-1]):
        raise ValueError('Invalid calendar date')
    if m <= 2:
        y -= 1
        m += 12
    b = 0 if calendar == 'julian' else 2-y//100+y//400
    return (36525*(y+4716))//100+(306001*(m+1))//10000+d+b-1524.5


def direction(azimuth, elevation):
    a, e = np.radians([azimuth, elevation])
    return np.array([np.sin(a)*np.cos(e), np.sin(e), np.cos(a)*np.cos(e)])


def at(jd, lat, lon):
    t = astro.Time(jd-2451545.)
    obs = astro.Observer(lat, lon, 0.)
    def position(body, radius):
        eq = astro.Equator(body, t, obs, True, True)
        p = astro.Horizon(t, obs, eq.ra, eq.dec, astro.Refraction.Airless)
        return dict(az_deg=p.azimuth, alt_deg=p.altitude, distance_au=eq.dist,
                    diameter_deg=math.degrees(2*math.asin(radius/(eq.dist*149597870.7))),
                    toward=direction(p.azimuth, p.altitude).tolist())
    sun = position(astro.Body.Sun, 695700.)
    # Keep the long-baseline lunar series in GCRS until after subtracting
    # the observing site's vector. At rising, parallax can approach 1 deg.
    loc = astro.ObserverVector(t, obs, False)
    lunar = erfa.moon98(2451545., t.tt)['p']
    ray = lunar-np.array([loc.x, loc.y, loc.z])
    n, w, up = ray @ astro.Rotation_EQJ_HOR(t, obs).rot
    dist = np.linalg.norm(ray)
    moon = dict(az_deg=np.degrees(np.arctan2(-w, n)) % 360,
                alt_deg=np.degrees(np.arctan2(up, np.hypot(n, w))), distance_au=dist,
                diameter_deg=math.degrees(2*math.asin(1737.4/(dist*149597870.7))),
                toward=(np.array([-w, up, n])/dist).tolist())
    solar = astro.GeoVector(astro.Body.Sun, t, True)
    to_sun = np.array([solar.x, solar.y, solar.z])-lunar
    cosine = -lunar@to_sun / (np.linalg.norm(lunar)*np.linalg.norm(to_sun))
    phase = math.degrees(math.acos(np.clip(cosine, -1., 1.)))
    ill = astro.Illumination(astro.Body.Moon, t)
    moon.update(phase_deg=astro.MoonPhase(t), lit_fraction=(1+cosine)*.5,
                magnitude=ill.mag, phase_angle_deg=phase)
    return dict(jd_ut=jd, delta_t_seconds=(t.tt-t.ut)*86400, sun=sun, moon=moon)
