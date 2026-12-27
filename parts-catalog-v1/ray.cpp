// A metre-normalised turntable with the same lens and three lighting setups.
#include <embree4/rtcore.h>
#include <cmath>
#include <algorithm>
#include <cstdint>
using namespace std;
struct V{
 float x,y,z;
 V operator+(V v)const{return {x+v.x,y+v.y,z+v.z};}
 V operator-(V v)const{return {x-v.x,y-v.y,z-v.z};}
 V operator*(V v)const{return {x*v.x,y*v.y,z*v.z};}
 V operator*(float s)const{return {x*s,y*s,z*s};}
};
V mix(V a,V b,float q){return a+(b-a)*q;}
float dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;}
V cross(V a,V b){return {a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};}
V unit(V a){return a*(1/sqrtf(max(1.e-20f,dot(a,a))));}
float sat(float a){return clamp(a,0.f,1.f);}
float noise(unsigned i){i^=i>>15;i*=0xd168aaad;i^=i>>13;i*=0xaf723597;i^=i>>16;return (i&0xffff)/65536.f;}
struct Vertex{V p,n,rgb;float u,v,kind;};
struct Tri{int a,b,c;};
RTCDevice dev;
RTCScene sc;
Vertex *vs;Tri *fs;
extern "C" int setup(Vertex* v,int nv,Tri* f,int nf){
 if(!dev)dev=rtcNewDevice("threads=3");
 if(!dev)return 0;
 if(sc)rtcReleaseScene(sc);
 sc=rtcNewScene(dev);
 auto geom=rtcNewGeometry(dev,RTC_GEOMETRY_TYPE_TRIANGLE);
 rtcSetSharedGeometryBuffer(geom,RTC_BUFFER_TYPE_VERTEX,0,RTC_FORMAT_FLOAT3,v,0,sizeof(Vertex),nv);
 rtcSetSharedGeometryBuffer(geom,RTC_BUFFER_TYPE_INDEX,0,RTC_FORMAT_UINT3,f,0,sizeof(Tri),nf);
 rtcCommitGeometry(geom);rtcAttachGeometry(sc,geom);rtcReleaseGeometry(geom);
 rtcCommitScene(sc);vs=v;fs=f;
 return rtcGetDeviceError(dev)==RTC_ERROR_NONE;
}
bool open(V p,V d,float dist){
 RTCRay ray={p.x,p.y,p.z,.00006f,d.x,d.y,d.z,0,dist,~0u,0,0};
 rtcOccluded1(sc,&ray);
 return ray.tfar>0;
}
const V Z={0,0,1},W={1,1,1};
int mode;
V floorDye,sky,key,source;
V trace(V o,V d,float seed,int samples){
 RTCRayHit h={};h.ray={o.x,o.y,o.z,.0001f,d.x,d.y,d.z,0,100,~0u,0,0};
 h.hit.geomID=RTC_INVALID_GEOMETRY_ID;rtcIntersect1(sc,&h);
 V n,c,p;
 int kind;
 if(h.hit.geomID==RTC_INVALID_GEOMETRY_ID){
   p=o+d*(-o.z/min(-.001f,d.z));n=Z;kind=-1;
   c=floorDye;
 }else{
   auto tri=fs[h.hit.primID];auto &a=vs[tri.a],&b=vs[tri.b],&l=vs[tri.c];
   float u=h.hit.u,v=h.hit.v,t=1-u-v;
   p=o+d*h.ray.tfar;n=unit(a.n*t+b.n*u+l.n*v);
   if(dot(n,d)>0)n=n*(-1);
   c=a.rgb*t+b.rgb*u+l.rgb*v;kind=int(a.kind);
   float s=t*a.u+u*b.u+v*l.u,q=t*a.v+u*b.v+v*l.v;
   if(kind==1){
      float m=q*263+4*sinf(21*s+sin(q*16))+sinf(q*45-9*s);
      c=c*(.96f+.11f*sinf(m)+.09f*sinf(1.8f*m)+.066f*cosf(q*62)+.147f*(seed-.48f));
   }else if(kind==2){
      c=c*(.97f+.065f*sin(60*s+2*sin(62*q))+.23f*(seed-.5f));
   }else if(kind==3)c=c*(.94f+.125f*(seed-.6f)+.06f*sinf(299*s));
   else if(kind==6)return V{2.7f,1.35f,.23f};
 }
 V A=unit(cross(n,abs(n.z)>.84f?V{1,0,0}:Z)),B=cross(n,A);
 V base=p+n*.00018f;
 float shadow=0,ao=0,shine=0;
 V dir=mode==2?source-p:source;
 float falloff=mode==2?1.02f/(.13f+dot(dir,dir)):1.f;
 float dist=mode==2?sqrtf(dot(dir,dir)):7;
 V sun=unit(dir);
 if(kind<0&&dot(p,p)>3.61f){
   ao=1;shadow=max(dot(n,sun),0.f);
 }else{
   for(int i=0;i<samples;i++){
      float r=(i+.5f)/samples,t=6.2831853f*seed+2.39996f*i;
      float x=sqrtf(r)*cosf(t),y=sqrtf(r)*sinf(t);
      V b=A*x+B*y;
      V l=unit(sun+V{x,y,x*.46f}*(mode==1?.126f:.22f));
      float e=max(dot(n,l),0.f);
      if(e>0&&open(base,l,dist)){
        shadow+=e/samples;
        if(kind>=0){
          float spec=max(0.f,dot(unit(l-d),n));
          shine+=powf(spec,kind==4?48:kind==5?31:15)/samples;
        }
      }
      if(open(base,b+n*sqrtf(1-r),.066f+.247f*r))ao+=1.f/samples;
   }
 }
 float f=.162f+.838f*ao,up=.58f+.42f*n.z;
 V ambient=(sky*up+V{.23f,.125f,.073f}*(1-up))*f;
 V light=ambient+key*(shadow*falloff);
 V col=c*light;
 if(kind<0){
    float r=dot(p,p);
    col=col*(.78f+.26f*expf(-1.5f*r)+.023f*(seed-.5f));
    float depth=sat(d.z*1.47f+1.14f);
    col=col*(1.f-.31f*depth);
    if(mode==2)col=col+V{.012f,.014f,.022f}*depth;
    return col;
 }
 if(kind==4){
    V r=d-n*(2*dot(n,d));
    float window=sat(1-abs(r.y+.37f)*9)+sat(1-abs(r.z-.62f)*9);
    col=col+c*(.94f*window+.21f*sat(r.z)+.25f)*f;
    col=col+key*mix(W,c,.53f)*(2.65f*shine*falloff);
 }else{
    float gl=kind==5?.52f:.023f;
    col=col+key*(gl*shine*falloff);
 }
 float rim=powf(sat(1+dot(n,d)),3);
 return col+sky*(rim*(kind==5?.72f:.19f)*f);
}
extern "C" void image(int w,int h,int view,int aa,int ns,float *cfg,unsigned char *out){
 mode=view==3?0:view;
 V eye={cfg[0],cfg[1],cfg[2]},target={cfg[3],cfg[4],cfg[5]};
 float scale=cfg[6];
 V front=unit(target-eye),right=unit(cross(front,Z)),up=cross(right,front);
 floorDye={cfg[7],cfg[8],cfg[9]};
 sky={.49f,.567f,.685f};key={1.55f,1.38f,1.135f};source={-.74f,-.52f,1.065f};
 if(mode==1){sky={.418f,.365f,.46f};key={2.15f,1.12f,.46f};source={-.72f,.45f,.39f};}
 if(mode==2){sky={.104f,.116f,.205f};key={1.05f,.52f,.161f};source={-.465f,-.466f,.737f};}
 #pragma omp parallel for schedule(dynamic,4)
 for(int j=0;j<h;j++)for(int i=0;i<w;i++){
    V v={};
    for(int s=0;s<aa;s++){
       float x=(i+(s+.5f)/aa)/w-.5f,y=(h*.5f-j-fmodf(.5f+.618f*(s-(aa-1)*.5f)+10,1.f))/w;
       V d=unit(front+(right*x+up*y)*scale);
       v=v+trace(eye,d,noise(i*27491+j*473217+s*61063),ns);
    }
    for(int k=0;k<3;k++){
       float q=(&v.x)[k]/aa;
       float t=q<.535f?q:.535f+.465f*(1-expf((.535f-q)/.465f));
       out[(j*w+i)*3+k]=(unsigned char)(.5f+255*powf(sat(t),1/2.2f));
    }
 }
}
