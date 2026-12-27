// Adapted from sky-v1/daylight.cpp. The atmosphere is reused until dust changes.
// External arrays are in east, up, north order, matching orbit.py.
#include "air.hpp"
#include <memory>

extern "C" void sky_sources(float *c, V *out){
    static thread_local unique_ptr<Air> air;
    if (!air || air->dust != c[10]) air=make_unique<Air>(c[10]);
    Source sun,moon;
    sun.init(*air,{c[0],c[1],c[2]},c[6],c[8],V{1.035f,1,.972f});
    moon.init(*air,{c[3],c[4],c[5]},c[7],c[9],V{1.02f,1,.92f});
    V night{.00014f,.00021f,.00040f};
    V fill{};
    for(int i=0;i<32;i++){
        float x=(i+.5f)/32,az=2.39996f*i;
        V v{sqrtf(1-x*x)*sinf(az),x,sqrtf(1-x*x)*cosf(az)};
        V clear=sun.sample(v)+moon.sample(v)+night*(1+.47f*expf(-v.y*7));
        fill=fill+clear*(x/16);
    }
    out[0]=sun.beam;
    out[1]=moon.beam;
    out[2]=fill;
}
