// Small CPU renderer for the optional, anonymous layout plates.
#include <embree4/rtcore.h>
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <vector>

namespace {
using namespace std;
struct Vec {
    float x,y,z;
    Vec operator+(Vec b) const {return {x+b.x,y+b.y,z+b.z};}
    Vec operator-(Vec b) const {return {x-b.x,y-b.y,z-b.z};}
    Vec operator*(float f) const {return {x*f,y*f,z*f};}
    Vec operator*(Vec b) const {return {x*b.x,y*b.y,z*b.z};}
    float dot(Vec b)const{return x*b.x+y*b.y+z*b.z;}
    Vec cross(Vec b)const{return {y*b.z-z*b.y,z*b.x-x*b.z,x*b.y-y*b.x};}
    Vec unit()const{return *this*(1.f/sqrtf(max(dot(*this),1.e-12f)));}
};
struct Vertex {Vec p,n;};
struct Tri {Vertex a,b,c; Vec color;float tag;};
float rnd(unsigned &s) {
    s^=s<<13;s^=s>>17;s^=s<<5;
    return float(s>>8)/16777216.f;
}
float clamp01(float a){return min(1.f,max(0.f,a));}
Vec ring(Vec n,float a,float b) {
    Vec u=n.cross(fabsf(n.z)<.89f?Vec{0,0,1}:Vec{0,1,0}).unit();
    Vec v=n.cross(u);
    return u*(cosf(a)*b)+v*(sinf(a)*b)+n*sqrtf(max(0.f,1-b*b));
}
RTCRay ray(Vec o,Vec d,float l){
    RTCRay r{};
    r.org_x=o.x;r.org_y=o.y;r.org_z=o.z;
    r.dir_x=d.x;r.dir_y=d.y;r.dir_z=d.z;
    r.tnear=.00039f;r.tfar=l;r.mask=~0u;
    return r;
}
bool clear(RTCScene s,Vec p,Vec d,float l){
    auto x=ray(p,d,l);rtcOccluded1(s,&x);return x.tfar>0;
}
float surface(Vec p,int tag){
    if(tag==1){
        float k=p.x*89+p.y*87+p.z*11;
        return 1.f+.043f*sinf(k+1.8f*sinf(3.3f*k*.097f)+p.z*4)+.034f*sinf(k*4.1f+p.z);
    }
    if(tag==2){
        float u=p.x*1.35f,v=p.y*1.86f;
        u+=floorf(v)*.5f;
        float grain=sinf(floorf(u)*257+321.f*floorf(v));
        return 1.f+.053f*grain-.22f*(u-floorf(u)<.006f||v-floorf(v)<.009f);
    }
    if(tag==3)return 1.f+.025f*sinf(p.x*4+p.y*6+p.z*9)*sinf(p.x*9+p.y*12-p.z*5)+.016f*sinf(21*(p.x+p.y+p.z));
    return 1.f;
}
Vec shade(RTCScene scene,Tri *tri,Vec origin,Vec d,Vec sun,unsigned &state,int n,int &id){
    RTCRayHit q{};
    q.ray=ray(origin,d,70);q.hit.geomID=RTC_INVALID_GEOMETRY_ID;
    rtcIntersect1(scene,&q);
    if(q.hit.geomID==RTC_INVALID_GEOMETRY_ID){id=-1;return {1.13f,1.07f,.92f};}
    auto &t=tri[q.hit.primID];
    id=int(t.tag);
    Vec p=origin+d*q.ray.tfar;
    Vec a=t.a.n*(1-q.hit.u-q.hit.v)+t.b.n*q.hit.u+t.c.n*q.hit.v;
    Vec b=Vec{q.hit.Ng_x,q.hit.Ng_y,q.hit.Ng_z}.unit();
    if(b.dot(d)>0)b=b*(-1);
    a=a.unit();
    if(a.dot(b)<0)a=a*(-1);
    if(a.dot(b)<.3f)a=b;
    Vec offset=p+b*.00083f;
    float ao=0,key=0;
    float phase=rnd(state)*6.283185f;
    for(int i=0;i<n;i++){
        float th=phase+i*2.399963f;
        float r=sqrtf((i+rnd(state))/n);
        Vec sample=ring(a,th,r);
        ao+=clear(scene,offset,sample,.12f+rnd(state)*.85f);
        Vec light=ring(sun,th,r*.078f);
        if(a.dot(light)>0&&clear(scene,offset,light,60))key+=a.dot(light);
    }
    ao/=n;key/=n;
    float sky=.55f+.32f*a.z+.13f*a.dot(sun);
    float rim=powf(clamp01(1.f+a.dot(d)),3);
    float wrap=.5f+.5f*a.dot(sun);
    float ambient=(.33f+.54f*ao)*(.72f+sky*.21f+.26f*wrap);
    Vec light=Vec{.94f,.975f,1.03f}*ambient+Vec{.72f,.60f,.39f}*key+Vec{.13f,.1f,.06f}*(rim*ao);
    float pigment=surface(p,id);
    return t.color*light*pigment;
}
}
extern "C" int studio(Tri *tri,int count,float *camera,int w,int h,int samples,int spp,unsigned char *output,int *tags){
    RTCDevice device=rtcNewDevice(nullptr);
    if(!device)return -1;
    RTCScene scene=rtcNewScene(device);
    RTCGeometry geo=rtcNewGeometry(device,RTC_GEOMETRY_TYPE_TRIANGLE);
    Vec *p=(Vec*)rtcSetNewGeometryBuffer(geo,RTC_BUFFER_TYPE_VERTEX,0,RTC_FORMAT_FLOAT3,sizeof(Vec),3*count);
    unsigned *indices=(unsigned*)rtcSetNewGeometryBuffer(geo,RTC_BUFFER_TYPE_INDEX,0,RTC_FORMAT_UINT3,12,count);
    for(int i=0;i<count;i++){
        p[3*i]=tri[i].a.p;p[3*i+1]=tri[i].b.p;p[3*i+2]=tri[i].c.p;
        for(int j=0;j<3;j++)indices[3*i+j]=3*i+j;
    }
    rtcCommitGeometry(geo);rtcAttachGeometry(scene,geo);rtcReleaseGeometry(geo);rtcCommitScene(scene);
    Vec eye={camera[0],camera[1],camera[2]},look={camera[3],camera[4],camera[5]};
    Vec f=(look-eye).unit(),u=f.cross({0,0,1}).unit(),v=u.cross(f);
    Vec sun=(u*(-.72f)+f*(-.37f)+Vec{0,0,1.26f}).unit();
    float focal=w*camera[6]/36;
    #pragma omp parallel for schedule(dynamic,4)
    for(int y=0;y<h;y++){
        for(int x=0;x<w;x++){
            int i=x+y*w;
            unsigned state=(i+1)*747796405u+2891336453u;
            Vec sum{};
            int id=0;
            for(int s=0;s<spp;s++){
                float dx=spp==1?.5f:(s+.5f)/spp;
                float dy=spp==1?.5f:fmodf(s*.61803399f+.25f,1.f);
                Vec dir=(f*focal+u*(x+dx-w*.5f)+v*(h*.5f-y-dy)).unit();
                sum=sum+shade(scene,tri,eye,dir,sun,state,samples,id);
            }
            tags[i]=id;
            float vals[3]={sum.x,sum.y,sum.z};
            float grain=.013f*(rnd(state)-.5f);
            for(int j=0;j<3;j++){
                float z=vals[j]/spp;
                if(z>.88f)z=.88f+.12f*(1-expf(-8.333f*(z-.88f)));
                output[i*3+j]=uint8_t(255*clamp01(z+grain)+.5f);
            }
        }
    }
    rtcReleaseScene(scene);rtcReleaseDevice(device);return 0;
}
