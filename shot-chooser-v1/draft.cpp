#include <embree4/rtcore.h>

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <vector>
using namespace std;
namespace {
struct V {
  float x, y, z;
  V operator+(V v) const { return {x + v.x, y + v.y, z + v.z}; }
  V operator-(V v) const { return {x - v.x, y - v.y, z - v.z}; }
  V operator*(float k) const { return {x * k, y * k, z * k}; }
  V operator*(V v) const { return {x * v.x, y * v.y, z * v.z}; }
  float dot(V v) const { return x * v.x + y * v.y + z * v.z; }
  V cross(V v) const {
    return {y * v.z - z * v.y, z * v.x - x * v.z, x * v.y - y * v.x};
  }
  float len() const { return sqrtf(dot(*this)); }
  V unit() const { return *this * (1.f / max(1e-12f, len())); }
};
// All coordinates are world-space metres. No auxiliary beauty or object passes are needed.
struct Vertex {V p,n,col;float u,v,texture,actor,emit;};
struct Face {int v[3];};
static_assert(sizeof(Vertex)==14*sizeof(float));
static constexpr V up{0,0,1}, white{1,1,1};
float clip(float a){return clamp(a,0.f,1.f);}
float encode(float a){return sqrtf(clip(a*(1.f+.002f*a)/(1.f+1.021f*a)));}
V mix(V a,V b,float t){return a*(1-t)+b*t;}
float fract(float f){return f-floorf(f);}

struct Frame {
    const V eye,forward,dx,dy,key,center,source,control;
};
struct Draft {
    RTCDevice device;
    RTCScene scene;
    const Vertex *v;
    const Face *faces;
    const unsigned char* maps;
    ~Draft(){if(scene)rtcReleaseScene(scene);if(device)rtcReleaseDevice(device);}
    float lit(V p,V d,float length) const {
        RTCRay r{};
        r.org_x=p.x;r.org_y=p.y;r.org_z=p.z;
        r.dir_x=d.x;r.dir_y=d.y;r.dir_z=d.z;
        r.tnear=.0009f;r.tfar=length;r.mask=1;
        rtcOccluded1(scene,&r);
        return r.tfar>0?1.f:0.f;
    }
    RTCRayHit ray(V p,V d) const {
        RTCRayHit r{};
        r.ray.org_x=p.x;r.ray.org_y=p.y;r.ray.org_z=p.z;
        r.ray.dir_x=d.x;r.ray.dir_y=d.y;r.ray.dir_z=d.z;
        r.ray.tnear=.015f;r.ray.tfar=2500;r.ray.mask=1;
        r.hit.geomID=RTC_INVALID_GEOMETRY_ID;
        rtcIntersect1(scene,&r);
        return r;
    }
    V sample(const Frame &cam,V d,const RTCRayHit& r,bool quick) const {
        float mo=cam.control.x;
        const V sky=mix(V{1.383f,1.273f,1.13f},V{.208f,.394f,.691f},sqrtf(clip(d.z*1.8f)));
        if(r.hit.geomID==RTC_INVALID_GEOMETRY_ID)return sky;
        auto &f=faces[r.hit.primID];
        auto &a=v[f.v[0]],&b=v[f.v[1]],&c=v[f.v[2]];
        float l=r.hit.u,k=r.hit.v,q=1-l-k;
        V col=a.col*q+b.col*l+c.col*k;
        V n=(a.n*q+b.n*l+c.n*k).unit();
        if(n.dot(d)>0)n=n*(-1.f);
        if(a.texture>=0){
            const int i=static_cast<int>(fract(a.u*q+b.u*l+c.u*k)*256)&255;
            const int j=static_cast<int>(fract(a.v*q+b.v*l+c.v*k)*256)&255;
            const auto *px=&maps[(int(a.texture)*65536+i+j*256)*3];
            V rgb=V{float(px[0]),float(px[1]),float(px[2])}*(1/255.f);
            col=col*rgb*rgb;
        }
        float depth=r.ray.tfar;
        V p=cam.eye+d*depth+n*.00143f;
        float sun=clip(n.dot(cam.key));
        if(sun>0)sun*=lit(p,cam.key,125.f);
        V to=cam.source-p;
        float dist=to.len();
        V dir=to.unit();
        float lamp=clip(n.dot(dir));
        if(lamp>0)lamp*=lit(p,dir,max(.001f,dist-.007f));
        float fill=.6f+.4f*clip(.45f+n.z);
        if(!quick){
            V t=n.cross(fabsf(n.z)<.95f?up:V{1,0,0}).unit();
            V s=n.cross(t);
            fill*=.342f+.21933f*(
             lit(p,n*.72f+s*.69f,2.63f)+
             lit(p,n*.54f-s*.61f+t*.576f,.61f)+
             lit(p,n*.51f-s*.592f-t*.624f,1.24f));
        }
        const V cool{.277,.362,.474};
        const V warm{1.,.792,.573};
        const V sunTint=mix(warm,white,.48f*clip(cam.key.z));
        // Barn doors restrict the positive key in space, independent of object identifiers.
        V axis=(cam.center-cam.source).unit();
        float spot=clip((axis.dot(dir*(-1.f))-.826f)/.129f);
        float intensity=mo>0?12.1f*(.05f+.95f*spot*spot):5.21f;
        if(cam.control.y>1.f){
            float beam=clip((axis.dot(dir*(-1.f))-.865f)/.096f);
            intensity=12.1f*cam.control.y*(.002f+.998f*beam*beam);
            sun*=.29f;
            fill*=.74f;
        }
        float decay=1.f/(.25f+dist*dist*.27f);
        V light=cool*(fill*(mo>0?.618f:.643f))+sunTint*(sun*(mo>0?1.071f:2.98f))+warm*(lamp*intensity*decay);
        V litColor=col*(light+white*a.emit);
        float haze=1.f-expf(-.0039f*max(depth-3,0.f));
        return mix(litColor,sky*.496f,haze);
    }
};
}
extern "C" void* prepare(const Vertex *v,int nv,const Face*f,int nf,const unsigned char *tex) {
    auto *d=new Draft{rtcNewDevice("threads=4"),nullptr,v,f,tex};
    if(!d->device){delete d;return nullptr;}
    d->scene=rtcNewScene(d->device);
    rtcSetSceneBuildQuality(d->scene,RTC_BUILD_QUALITY_LOW);
    auto g=rtcNewGeometry(d->device,RTC_GEOMETRY_TYPE_TRIANGLE);
    rtcSetSharedGeometryBuffer(g,RTC_BUFFER_TYPE_VERTEX,0,RTC_FORMAT_FLOAT3,v,0,sizeof(Vertex),nv);
    rtcSetSharedGeometryBuffer(g,RTC_BUFFER_TYPE_INDEX,0,RTC_FORMAT_UINT3,f,0,sizeof(Face),nf);
    rtcCommitGeometry(g);rtcAttachGeometry(d->scene,g);rtcReleaseGeometry(g);
    rtcCommitScene(d->scene);
    if(rtcGetDeviceError(d->device)!=RTC_ERROR_NONE){delete d;return nullptr;}
    return d;
}
extern "C" void release(Draft *d){delete d;}
extern "C" void probe(const Draft*d,const V*lines,int count,float*out) {
    for(int i=0;i<count;i++){
        auto r=d->ray(lines[i*2],lines[i*2+1].unit());
        out[i*2]=r.ray.tfar;
        out[i*2+1]=r.hit.geomID==RTC_INVALID_GEOMETRY_ID?-1:d->v[d->faces[r.hit.primID].v[0]].actor;
    }
}
extern "C" void render(const Draft*d,const Frame*frames,int count,int W,int H,int aa,int quick,unsigned char*image,unsigned char*ids,float*z){
#pragma omp parallel for schedule(dynamic,4) num_threads(4)
    for(int line=0;line<count*H;line++){
        const auto &cam=frames[line/H];
        float y=H*.5f-line%H;
        for(int x=0;x<W;x++){
            V color{};
            int index=line*W+x;
            for(int j=0;j<aa;j++)for(int i=0;i<aa;i++){
                V dir=(cam.forward+cam.dx*(x+(i+.5f)/aa-W*.5f)+cam.dy*(y-(j+.5f)/aa)).unit();
                auto hit=d->ray(cam.eye,dir);
                if(i==0&&j==0){
                    bool sky=hit.hit.geomID==RTC_INVALID_GEOMETRY_ID;
                    z[index]=sky?2500:hit.ray.tfar;
                    ids[index]=sky?255:static_cast<unsigned char>(d->v[d->faces[hit.hit.primID].v[0]].actor);
                }
                color=color+d->sample(cam,dir,hit,quick);
            }
            color=color*(1.147f/(aa*aa));
            image[index*3]=encode(color.x)*255+.5f;
            image[index*3+1]=encode(color.y)*255+.5f;
            image[index*3+2]=encode(color.z)*255+.5f;
        }
    }
}
