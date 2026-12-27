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
static RTCScene scene=nullptr;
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

enum {MEADOW,SHORE,TILES};
enum {SKY,SOLID,FIELD,GRASS,CROWN,WOOD,TREE,SEA,HOUSE,MOUNTAIN,FLOWER};
struct Track{
 V d,energy,shade,low,mid,high;
 float front,width,advance,time,original;
};
struct Camera{V eye,forward,right,up;};
struct Hit{
 V p,n,dye,indirect,d;
 float depth,area;
 int tag;
};
static int mode,W,H;
static int oldGap=-1;
extern "C" void gap_index(int id){oldGap=id;}
static Camera cam;
static V along,across,lift;
static float cloudDistance;
static Hit first(V dir,int ao,unsigned& seed){
 Hit q{};
 q.d=dir;
 RTCRayHit hit{};
 hit.ray=ray(cam.eye,dir,2500);
 hit.hit.geomID=RTC_INVALID_GEOMETRY_ID;
 rtcIntersect1(scene,&hit);
 q.depth=hit.ray.tfar;
 if(hit.hit.geomID==RTC_INVALID_GEOMETRY_ID)return q;
 auto f=tris[hit.hit.primID];
 auto& a=verts[f.a];auto& b=verts[f.b];auto& c=verts[f.c];auto& m=mats[f.m];
 float B=hit.hit.u,C=hit.hit.v,A=1-B-C;
 V face=(b.p-a.p).cross(c.p-a.p).unit();
 if(face.dot(dir)>0)face=face*(-1.f);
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
 q.tag=m.tag;q.n=n;q.dye=albedo;
 q.p=cam.eye+dir*q.depth+face*(mode==SHORE?.0071f:.00059f);
 V x=face.cross(fabs(face.z)>.8f?V{0,1,0}:V{0,0,1}).unit();
 V y=face.cross(x);
 float off=rng(seed),start=6.2831853f*rng(seed);
 float sum=0,open=0;
 float scale=mode==SHORE?9.f:1.f;
 for(int i=0;i<ao;i++){
  float r=(i+off)/ao,phi=i*2.3999632f+start;
  V v=face*sqrt(1-r)+(x*cosf(phi)+y*sinf(phi))*sqrt(r);
  RTCRayHit probe{};
  probe.ray=ray(q.p,v,2.6f*scale);
  probe.hit.geomID=RTC_INVALID_GEOMETRY_ID;
  rtcIntersect1(scene,&probe);
  float z=probe.ray.tfar/scale;
  sum+=z/(.153f+z);
  open+=sat(.65f*z)*sat(v.z);
 }
 q.area=sum/ao;
 float shade=(.59f+.792f*open/ao+.151f*sat(n.z))*q.area*q.area;
 if(m.tag==GRASS || m.tag==CROWN)shade=.22f+shade*.76f;
 q.indirect=albedo*shade;
 return q;
}
static bool thin(int tag){return tag==CROWN||tag==GRASS||tag==FLOWER||tag==TREE;}
static float light(Hit& q,V d,V across,V up,int rays){
 float cos=q.n.dot(d);
 if(!thin(q.tag) && cos<-.014f)return 0;
 float vis=0;
 for(int i=0;i<rays;i++){
  float a=i*2.39996323f;
  float r=sqrtf((i+.5f)/rays);
  vis+=clear(scene,q.p,d+(across*cosf(a)+up*sinf(a))*r,1975);
 }
 vis*=1.f/rays;
 if(thin(q.tag))return (.46f+.81f*fabsf(cos))*(.38f+.62f*vis);
 if(q.tag==SEA)return vis;
 return max(0.f,cos)*vis;
}
struct Sample{
 Hit hit;
 V beam,fill;
 float mist,field,sky,radius;
 V water;
};
static std::vector<Sample> cache;
struct Plate{V dark,clear,rim;float radius;};
static std::vector<Plate> skies;
static float aperture(V rel){float x=rel.dot(across),y=rel.dot(lift);return sqrtf(x*x+3.0625f*y*y);}
static float gate(V p,float pitch){
 return p.y+pitch*p.z;
}
static V fromsky(const Track& a,V v){
 float el=max(0.f,v.z);
 V sky=mix(a.low,a.mid,ramp(.017f,.216f,el));
 sky=mix(sky,a.high,ramp(.216f,.48f,el));
 float h=sat(v.dot(a.d));
 return sky+a.energy*(.355f*h*h*h*h*h*h*h*h*h*h*h*h);
}
extern "C" void prepare(int width,int height,int room,Camera *camera,int nv,Vertex *v,int nt,
                        Triangle *f,Mat *m,Track *track,int spp,int ao,int taps,float distance,float pitch,
                        float *xyz,int *tags,float *geometry){
 W=width;H=height;mode=room;cam=*camera;
 if(!device)device=rtcNewDevice("threads=4");
 if(scene)rtcReleaseScene(scene);
 verts=v;tris=f;mats=m;
 scene=attach(nv,v,sizeof(Vertex),nt,f);
 cache.resize(W*H);
 skies.assign(W*H,Plate{});
 along=track->d;
 across=along.cross(V{0,0,1}).unit();
 lift=across.cross(along);
 cloudDistance=distance;
 #pragma omp parallel for schedule(dynamic,3)
 for(int y=0;y<H;y++)for(int x=0;x<W;x++){
  int id=y*W+x;
  unsigned seed=(id+14651u)*2654435761u;
  Sample accum{};
  Hit center{};
  float fraction=0;
  for(int k=0;k<spp;k++){
   float a=k?((k-1)+rng(seed))/(spp-1):.5f;
   float b=k?fmodf(.618034f*k+.211f+.21f*rng(seed),1.f):.5f;
   V d=(cam.forward+cam.right*((x+a-W*.5f)/W)+cam.up*((H*.5f-y-b)/W)).unit();
   Hit h=first(d,ao,seed);
   if(!k)center=h;
   if(h.tag==SKY){fraction+=1;continue;}
   if(!center.tag)center=h;
   accum.fill=accum.fill+h.indirect;
   if(mode!=TILES){
    float vis=light(h,along,across*.0058f,lift*.0058f,taps);
    if(mode==MEADOW){
     float low=h.tag==FIELD?.181f:h.tag==WOOD?.296f:.081f;
     float power=(low+vis)*(h.tag==FIELD?2.79f:1.f);
     accum.beam=accum.beam+h.dye*power;
    }else{
     float glint=powf(sat(h.n.dot((along-d).unit())),168.f);
     if(h.tag==SEA){
      float x=h.p.x,y=h.p.y;
      float first=sinf(y*7.231f+x*.817f+2*sinf(x*.538f))+.51f*cosf(y*14.f-x*1.11f);
      float second=cosf(x*3.21f+y*4.91f+first)+.51f*sinf(x*1.61f-y*13.f);
      float ripple=.74f+.139f*first+.135f*second;
      V rippleN=(h.n+V{.073f*second,.129f*first,0.f}).unit();
      V hr=(along-d).unit();
      glint=powf(sat(rippleN.dot(hr)),443.f)+.081f*powf(sat(rippleN.dot(hr)),37.f);
      accum.water=accum.water+V{.025f,.074f,.156f}*(.41f+powf(sat(1+d.dot(rippleN)),4.f))*ripple;
      accum.beam=accum.beam+(V{.117f,.173f,.213f}*(.17f+max(0.f,rippleN.dot(along)))*ripple+white*(glint*2.09f))*(.28f+.72f*vis);
     }else{
      accum.beam=accum.beam+h.dye*((h.tag==HOUSE?.268f:.175f)+vis);
      if(h.tag==HOUSE && h.dye.x<.12f)
       accum.water=accum.water+V{.91f,.466f,.145f}*sat(sinf(floorf(h.p.x*.485f)*17.03f+h.p.z*.021f));
     }
    }
   }
  }
  float inv=1.f/max(1.f,spp-fraction);
  accum.beam=accum.beam*inv;accum.fill=accum.fill*inv;
  accum.water=accum.water*inv;
  accum.hit=center;
  accum.sky=fraction/spp;
  float depth=max(0.f,center.depth-(mode==SHORE?120.f:9.f));
  accum.mist=1-expf(-depth*(mode==SHORE?.00182f:mode==TILES?.018f:.0176f));
  accum.field=gate(center.p,pitch);
  accum.radius=aperture(center.p-cam.eye);
  tags[id]=center.tag;
  xyz[3*id]=center.p.x;xyz[3*id+1]=center.p.y;xyz[3*id+2]=center.p.z;
  geometry[2*id]=mode==MEADOW?accum.field:accum.radius;
  geometry[2*id+1]=accum.beam.dot(V{.2126f,.7152f,.0722f});
  cache[id]=accum;
 }
}
extern "C" void set_plates(Plate* src){std::copy(src,src+W*H,skies.begin());}
static V sky_study(const Plate &p,const Track &a){
 float gap=ramp(-53,63,a.advance-p.radius);
 float edge=ramp(-163,-52,a.advance-p.radius);
 return mix(p.dark+p.rim*edge,p.clear,gap);
}
extern "C" void view(Track* track,V* out,float *exposure){
 const Track& a=*track;
 V u=a.d.cross(V{0,0,1}).unit()*.016f;
 V v=u.cross(a.d);
 #pragma omp parallel for schedule(dynamic,5)
 for(int y=0;y<H;y++)for(int x=0;x<W;x++){
  int i=x+y*W;
  auto &s=cache[i];auto& h=s.hit;
  float t=0;
  V surface{};
  if(h.tag){
   if(mode==MEADOW){
    t=a.original?ramp(1.905f,2.805f,a.time):ramp(-.5f,.5f,(s.field-a.front)/a.width);
    surface=s.fill*a.shade+s.beam*a.energy*t;
   }else if(mode==SHORE){
    if(a.original){
     float at=a.time/4.9166667f,scale=970.f*(.26f+1.7f*ramp(0,1,at));
     float x=h.p.x-h.p.z*a.d.x/a.d.z-22.f-970.f*(.5f-at)*.45f*.27f;
     float y=h.p.y-h.p.z*a.d.y/a.d.z-39.f;
     auto clamp=[](float u){return min(.9994f,max(.0006f,u));};
     t=1-tex[oldGap](clamp(.5f+x/scale),clamp(.5f-y/scale)).x;
    }else t=ramp(-53.f,63.f,a.advance-s.radius);
    surface=s.fill*a.shade+s.water+s.beam*a.energy*t;
   }else{
    t=light(h,a.d,u,v,12);
    surface=s.fill*a.shade+h.dye*a.energy*t;
   }
   if(mode==SHORE)surface=mix(surface,V{.044f,.085f,.173f},s.mist*.557f);
   else surface=mix(surface,fromsky(a,h.d),s.mist*.65f);
  }
  if(s.sky>0){
   V sky=mode==SHORE?sky_study(skies[i],a):fromsky(a,h.d);
   surface=mix(surface,sky,s.sky);
  }
  exposure[i]=t;
  out[i]=surface;
 }
}
