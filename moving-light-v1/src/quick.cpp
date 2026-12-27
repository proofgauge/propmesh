// Linear RGB renderer for cached procedural geometry. Embree 4, CPU, no filters.
#include <embree4/rtcore.h>
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <vector>

using std::min;
using std::max;
using std::sqrt;
struct V {
    float x,y,z;
    V operator+(V b) const {return {x+b.x,y+b.y,z+b.z};}
    V operator-(V b) const {return {x-b.x,y-b.y,z-b.z};}
    V operator*(float b) const {return {x*b,y*b,z*b};}
    V operator*(V b) const {return {x*b.x,y*b.y,z*b.z};}
    float dot(V b) const {return x*b.x+y*b.y+z*b.z;}
    V cross(V b) const {return {y*b.z-z*b.y,z*b.x-x*b.z,x*b.y-y*b.x};}
    float len2() const {return dot(*this);}
    V unit() const {return *this*(1/sqrt(max(1.e-22f,len2())));}
};
struct Vertex {V p,n,t; float w,u,v; V color;};
struct Triangle {unsigned a,b,c,m;};
struct Light {V p; float power;};
struct Tex {
    int n;
    unsigned char* data;
    V operator()(float x,float y) const {
        x=(x-floorf(x))*n-.5f;
        y=(y-floorf(y))*n-.5f;
        int a=floorf(x),b=floorf(y);
        x-=a; y-=b;
        int i=a<0?n-1:a,j=b<0?n-1:b;
        int I=a+1==n?0:a+1,J=b+1==n?0:b+1;
        auto read=[&](int u,int v) {
            auto p=data+(u+v*n)*3;
            return V{float(p[0]),float(p[1]),float(p[2])};
        };
        return ((read(i,j)*(1-x)+read(I,j)*x)*(1-y)+(read(i,J)*(1-x)+read(I,J)*x)*y)*(1.f/255);
    }
};
struct Mat {int base,normal,tag;float rough,metal;};
static std::vector<Tex> tex;
static RTCDevice device=nullptr;
static RTCScene scene=nullptr,leaves=nullptr;
static Vertex* verts;
static Triangle* tris;
static Mat* mats;
extern "C" void reset_textures(){tex.clear();}
extern "C" void texture(int n,unsigned char* data){tex.push_back({n,data});}
static RTCScene attach(int nv,void* buf,size_t step,int n,Triangle* f){
    auto s=rtcNewScene(device);
    auto g=rtcNewGeometry(device,RTC_GEOMETRY_TYPE_TRIANGLE);
    rtcSetSharedGeometryBuffer(g,RTC_BUFFER_TYPE_VERTEX,0,RTC_FORMAT_FLOAT3,buf,0,step,nv);
    rtcSetSharedGeometryBuffer(g,RTC_BUFFER_TYPE_INDEX,0,RTC_FORMAT_UINT3,f,0,sizeof(Triangle),n);
    rtcCommitGeometry(g);
    rtcAttachGeometry(s,g);
    rtcReleaseGeometry(g);
    rtcCommitScene(s);
    return s;
}
static RTCRay ray(V p,V d,float limit){
    return {p.x,p.y,p.z,.00015f,d.x,d.y,d.z,0,limit,~0u,0,0};
}
static bool clear(RTCScene s,V p,V d,float limit){
    RTCRay r=ray(p,d,limit);
    rtcOccluded1(s,&r);
    return r.tfar>=0;
}
extern "C" int visible(V* p,V* d,float limit){return clear(scene,*p,*d,limit);}
static float rng(unsigned& seed){
    seed^=seed<<13; seed^=seed>>17; seed^=seed<<5;
    return (seed>>8)*(1.f/16777216.f);
}
static V randomBall(unsigned& s){return {rng(s)-.5f,rng(s)-.5f,rng(s)-.5f};}
static V linear(V c){return c*c*(V{.77f,.77f,.77f}+c*.23f);}

constexpr V white{1,1,1};
static float sat(float x){return min(1.f,max(0.f,x));}
static float ramp(float a,float b,float x){float q=sat((x-a)/(b-a));return q*q*(3-2*q);}
static V mix(V a,V b,float m){return a*(1-m)+b*m;}

// The geometry, camera, angular diameter and card space all match the Cycles rig.
struct Card{V center,n,u,v;float width,id,mode;};
struct Params{
    V sun,sd,moon,md,ambient;
    float radius,mradius,seconds,count,ns;
    V lamp[4],source[4];
    float widths[4];
    Card cards[2];
};
struct Camera{V eye,fwd,right,up;};
struct Cached{
    V p,n,diff,indirect,emission,point[4];
    V dir;
    float depth,metal,spec,open,sky;
    int tag;
};
static std::vector<Cached> cache;
static Camera cam;
static int W,H,mode;
static int samples=7;
static V offsets[64];
enum {SKY=0,PLAIN,SKIN,FACE,HAND,SEA,FLAME,COAL,HOUSE,ROCK,LEAF,INK};
enum {COURT=0,TABLE,BAY,WINDOW,LAMPS,STEPS};

static V brdf(const Cached& p,V source){
    float diff=max(0.f,p.n.dot(source));
    float h=sat(p.n.dot((source-p.dir).unit()));
    float spec=powf(h,p.spec)*(.024f+.22f*p.metal)*(.18f*p.spec+.25f);
    return (p.diff+white*spec)*diff;
}
static float canopy(const Params& s,V p,V d){
    float amount=1;
    for(int j=0;j<(int)s.ns;j++){
        const Card &a=s.cards[j];
        float denom=d.dot(a.n);
        if(fabs(denom)<1.e-6f)continue;
        float len=(a.center-p).dot(a.n)/denom;
        if(len<=0)continue;
        V delta=p+d*len-a.center;
        float X=.5f+delta.dot(a.u)/a.width;
        float Y=.5f-delta.dot(a.v)/a.width;
        bool outside=X<0||Y<0||X>1||Y>1;
        if(outside&&a.mode==0)continue;
        X=min(.9994f,max(.0006f,X));
        Y=min(.9994f,max(.0006f,Y));
        amount*=1-tex[(int)a.id](X,Y).x;
    }
    return amount;
}

static Cached sample(V view,unsigned& seed,const Params& s,int ao){
    Cached q{};
    q.dir=view;
    RTCRayHit hit{};
    hit.ray=ray(cam.eye,view,2000);
    hit.hit.geomID=RTC_INVALID_GEOMETRY_ID;
    rtcIntersect1(scene,&hit);
    q.depth=hit.ray.tfar;
    if(hit.hit.geomID==RTC_INVALID_GEOMETRY_ID)return q;
    auto f=tris[hit.hit.primID];
    auto& a=verts[f.a];auto& b=verts[f.b];auto& c=verts[f.c];auto& m=mats[f.m];
    float B=hit.hit.u,C=hit.hit.v,A=1-B-C;
    V face=(b.p-a.p).cross(c.p-a.p).unit();
    if(face.dot(view)>0)face=face*(-1.f);
    V n=(a.n*A+b.n*B+c.n*C).unit();
    V albedo=a.color*A+b.color*B+c.color*C;
    if(m.base>=0){
        float u=a.u*A+b.u*B+c.u*C,v=a.v*A+b.v*B+c.v*C;
        albedo=albedo*linear(tex[m.base](u,v));
        V t=a.t*A+b.t*B+c.t*C;
        t=(t-n*n.dot(t)).unit();
        V delta=tex[m.normal](u,v)*2.f-white;
        n=(n*delta.z+(t*delta.x+n.cross(t)*(delta.y*a.w))*.66f).unit();
    }
    if(n.dot(face)<0)n=n*(-1.f);
    if(n.dot(face)<.48f)n=(n+face*.71f).unit();
    q.tag=m.tag;q.n=n;q.diff=albedo;
    q.metal=m.metal;q.spec=2.45f/(m.rough*m.rough);
    float bias=mode==BAY?.0055f:.00039f;
    q.p=cam.eye+view*q.depth+face*bias;
    V x=face.cross(fabs(face.z)>.8f?V{0,1,0}:V{0,0,1}).unit();
    V y=face.cross(x);
    float jitter=rng(seed),start=6.2831853f*rng(seed);
    float sum=0,open=0;
    float scale=mode==BAY?9.f:1.f;
    for(int i=0;i<ao;i++){
        float r=(i+jitter)/ao,phi=i*2.3999632f+start;
        V v=face*sqrt(1-r)+(x*cosf(phi)+y*sinf(phi))*sqrt(r);
        RTCRayHit probe{};
        probe.ray=ray(q.p,v,2.6f*scale);
        probe.hit.geomID=RTC_INVALID_GEOMETRY_ID;
        rtcIntersect1(scene,&probe);
        float z=probe.ray.tfar/scale;
        sum+=z/(.153f+z);
        open+=sat(.65f*z)*sat(v.z);
    }
    q.open=(sum/ao)*(sum/ao);
    q.sky=open/ao;
    float shade=(.58f+.72f*q.sky+.14f*sat(n.z))*q.open;
    if(mode==WINDOW)shade*=.42f+.22f*sat(-n.x);
    q.indirect=albedo*shade;
    if(q.tag==COAL){
        float heat=sat((albedo.x+albedo.y)*13-.03f);
        q.emission=V{1.16f,.123f,.011f}*heat;
    }
    if(q.tag==FLAME)q.emission=V{5.79f,2.01f,.381f}*(.9f+.45f*sat(-n.dot(view)));
    if(q.tag==HOUSE&&albedo.x<.12f&&mode==BAY)
        q.emission=V{1,.537f,.207f}*sat(sinf(floorf(q.p.x*.485f)*17.03f+q.p.z*.021f));
    for(int i=0;i<(int)s.count;i++){
        V delta=s.source[i]-q.p;
        float rad=s.widths[i];
        float r2=delta.len2()+rad*rad;
        V dir=delta.unit();
        float light=0;
        if(n.dot(dir)>-.06f){
            float reach=max(.001f,sqrt(delta.len2())-rad*.8f);
            for(int j=0;j<12;j++)
                light+=clear(scene,q.p,(delta+randomBall(seed)*(1.48f*rad)).unit(),reach);
        }
        q.point[i]=(brdf(q,dir)*(light/12.f)+albedo*(.111f*q.open))*(1/r2);
    }
    return q;
}

extern "C" void prepare(int width,int height,int room,Camera* camera,int nv,Vertex* v,int nt,
                        Triangle* f,Mat* m,Params* l,int spp,int ao,int taps,float* z,int* tags){
    W=width;H=height;mode=room;cam=*camera;
    if(!device)device=rtcNewDevice("threads=4");
    if(scene)rtcReleaseScene(scene);
    verts=v;tris=f;mats=m;
    scene=attach(nv,v,sizeof(Vertex),nt,f);
    cache.resize(W*H);
    samples=min(64,taps);
    for(int k=0;k<samples;k++){
        float r=sqrtf((k+.5f)/samples),angle=2.39996323f*k;
        // Interleave annuli. The first four samples cover the whole source.
        if(taps>=8 && k<4){r=.79f;angle=1.57079632f*k+.361f;}
        offsets[k]={r*cosf(angle),r*sinf(angle),0};
    }
    #pragma omp parallel for schedule(dynamic,4)
    for(int y=0;y<H;y++)for(int x=0;x<W;x++){
        unsigned seed=(x+y*W+2311u)*2654435761u;
        Cached center{};
        V avg{},amb{},em{},point[4]{};
        float inv=1.f/spp;
        for(int k=0;k<spp;k++){
            float a=k?((k-1)+rng(seed))/(spp-1):.5f;
            float b=k?fmodf(.618034f*k+.211f+.21f*rng(seed),1.f):.5f;
            V d=(cam.fwd+cam.right*((x+a-W*.5f)/W)+cam.up*((H*.5f-y-b)/W)).unit();
            auto q=sample(d,seed,*l,ao);
            if(!k)center=q;
            avg=avg+q.diff*inv;
            amb=amb+q.indirect*inv;
            em=em+q.emission*inv;
            for(int j=0;j<(int)l->count;j++)point[j]=point[j]+q.point[j]*inv;
        }
        center.diff=avg;center.indirect=amb;center.emission=em;
        for(int j=0;j<(int)l->count;j++)center.point[j]=point[j];
        int id=y*W+x;
        z[id]=center.depth;tags[id]=center.tag;
        cache[id]=center;
    }
}


static float visibility(const Params& s,const Cached& q,V d,V dx,V dy){
    if(q.n.dot(d)<-.014f)return 0;
    float sum=0;
    // Follow the same disc points each frame. Early exit only on opaque uniform samples.
    int count=mode==BAY?3:samples;
    for(int k=0;k<count;k++){
        V line=d+dx*offsets[k].x+dy*offsets[k].y;
        if(clear(scene,q.p,line,1800))sum+=canopy(s,q.p,line);
        if(k==3 && mode!=TABLE && (sum==0||sum==4))return sum*.25f;
    }
    return sum/count;
}

static float aperture(V p,V d){
    if(d.x>=-.01f)return 0;
    float l=(-2.411f-p.x)/d.x;
    V a=p+d*l;
    float r=.0048f*l+.0032f;
    auto inside=[&](float x,float low,float high){return ramp(low-r,low+r,x)*ramp(high+r,high-r,x);};
    float door=inside(a.y,.378f,1.67f)*inside(a.z,0,2.35f);
    float bar=inside(a.y,-.7725f,-.6875f)+inside(a.z,1.681f,1.773f);
    return door+inside(a.y,-1.288f,-.166f)*inside(a.z,.89f,2.36f)*sat(1-bar);
}

static V skycolor(const Params& s,V d){
    bool dark=s.sd.z<-.1f;
    float tint=ramp(.45f,-.01f,d.z);
    V sky=s.ambient*V{.71f,1.24f,2.17f}*(1.53f+tint*.64f);
    V low=dark?V{.139f,.212f,.312f}:V{1.46f,1.48f,1.69f};
    if(s.sd.z<.245f && s.sd.z>-.15f){
        float amt=ramp(.245f,.07f,s.sd.z);
        low=mix(low,s.sd.x<0?V{2.15f,.74f,.317f}:V{1.74f,.773f,.506f},amt);
    }
    V sun=s.sun*powf(sat(d.dot(s.sd)),12)*.7f;
    V moon=s.moon*powf(sat(d.dot(s.md)),10)*.8f;
    return mix(sky,low*sat(sky.x*1.12f+.051f),tint*.625f)+sun+moon;
}

extern "C" void view(const Params* par,V* out,float* strength){
    const auto &s=*par;
    bool sun=s.sun.len2()>.000001f;
    V d=sun?s.sd:s.md;
    V ux=d.cross(V{0,0,1}).unit()*(sun?s.radius:s.mradius);
    V uy=d.cross(ux);
    V energy=sun?s.sun:s.moon;
    float night=ramp(-.065f,-.25f,s.sd.z);
    #pragma omp parallel for schedule(dynamic,6)
    for(int y=0;y<H;y++)for(int x=0;x<W;x++){
        int i=x+y*W;
        auto& q=cache[i];
        V v=q.dir;
        if(q.tag==SKY){out[i]=skycolor(s,v);strength[i]=0;continue;}
        float light=0;
        if(energy.len2()>1.e-10f && mode!=LAMPS)light=visibility(s,q,d,ux,uy);
        strength[i]=light;
        float bounce=mode==WINDOW?.007f:mode==BAY?.037f:.049f;
        V sunlit=brdf(q,d)*energy*light;
        V color=q.indirect*s.ambient+q.diff*energy*(q.open*bounce*(.36f+sat(d.z)))+sunlit;
        if(q.tag==SEA){
            float fresnel=powf(sat(1+v.dot(q.n)),4);
            float crest=powf(sat(q.n.dot((d-v).unit())),195);
            V reflect=v-q.n*(2*v.dot(q.n));
            V sky=skycolor(s,reflect);
            color=mix(color,sky,.055f+.232f*fresnel)+energy*(light*crest*.87f);
        }
        if(mode==BAY || mode==COURT){
            float a=mode==BAY?.00082f:.011f;
            float far=mode==BAY?146.f:12.f;
            float haze=1-expf(-max(0.f,q.depth-far)*a*(.8f+.6f*night));
            color=mix(color,skycolor(s,v),haze*(mode==BAY?.58f:.61f));
            if(mode==COURT){
                color=color*mix(white,V{.489f,.697f,1.16f},night);
                float blue=ramp(-.025f,-.085f,s.sd.z)*(1-night);
                color=color*mix(white,V{.68f,.973f,1.24f},blue);
            }
        }
        if(mode==WINDOW && sun){
            // Homogeneous scattering along a true camera ray up to the first surface.
            float dl=q.depth/44,amount=0;
            V step=v*dl;
            V p=cam.eye+step*.5f;
            for(int k=0;k<44;k++,p=p+step)amount+=aperture(p,d);
            color=color+energy*(dl*amount*.0136f);
        }
        if(mode==LAMPS || mode==COURT){
            for(int j=0;j<(int)s.count;j++)color=color+q.point[j]*s.lamp[j];
            if(q.tag==COAL)color=color+q.emission*(s.lamp[2].x*10.5f);
            else if(q.tag==FLAME){
                int j=0;
                float r2=1.e5f;
                for(int k=0;k<(int)s.count;k++){
                    V c=s.source[k]-q.p;
                    if(c.len2()<r2){j=k;r2=c.len2();}
                }
                float gain=.97f+.05f*s.lamp[j].x;
                if(mode==LAMPS && j==3){
                    float a=sat((q.p.z-1.294f)/.24f);
                    // Low-frequency change along the vertical flame coordinate.
                    float breath=1+.032f*sinf(3.27f*s.seconds-7*a)+.012f*sinf(4.939f*s.seconds-13*a);
                    color=color+q.diff*V{1.77f,1.08f,.71f}*(gain*breath);
                }else color=color+q.emission*gain;
            }
        }
        if(mode==BAY)color=color+q.emission*(night*.759f);
        out[i]=color;
    }
}

extern "C" void specks(const Params* par,V* out,int n,float* particles){
    const auto& s=*par;
    for(int i=0;i<n;i++){
        float* a=particles+i*4;
        V p{a[0],a[1],a[2]};
        float bright=aperture(p,s.sd);
        V delta=p-cam.eye;
        float z=delta.dot(cam.fwd),dist=sqrtf(delta.len2());
        if(z<.1f || bright<1.e-3f)continue;
        float f=W/(z*cam.right.len2());
        float u=W*.5f+delta.dot(cam.right)*f;
        float v=H*.5f-delta.dot(cam.up)*f;
        float r=a[3]*W/(z*sqrtf(cam.right.len2()));
        for(int y=max(0,int(v-r-1));y<=min(H-1,int(v+r+1));y++){
            for(int x=max(0,int(u-r-1));x<=min(W-1,int(u+r+1));x++){
                if(cache[x+y*W].depth<=dist)continue;
                float dx=u-x-.5f,dy=v-y-.5f;
                float area=sat(r+.5f-sqrtf(dx*dx+dy*dy))*sat(3.14f*r*r);
                out[x+y*W]=out[x+y*W]+s.sun*(area*bright*.20f);
            }
        }
    }
}
