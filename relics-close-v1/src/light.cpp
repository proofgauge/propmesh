// Deterministic daylight and point-source study of the exported glTF geometry.
#include <embree4/rtcore.h>
#include <cmath>
#include <algorithm>
#include <vector>
#include <cstdint>
using namespace std;
struct V{
 float x,y,z;
 V operator+(V b)const{return {x+b.x,y+b.y,z+b.z};}
 V operator-(V b)const{return {x-b.x,y-b.y,z-b.z};}
 V operator*(V b)const{return {x*b.x,y*b.y,z*b.z};}
 V operator*(float b)const{return {x*b,y*b,z*b};}
 V operator/(float b)const{return (*this)*(1/b);}
};
V cross(V a,V b){return {a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};}
float dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;}
float length(V a){return sqrtf(dot(a,a));}
V unit(V a){return a/max(1.e-12f,length(a));}
V mix(V a,V b,float t){return a+(b-a)*t;}
float sat(float x){return clamp(x,0.f,1.f);}
float sq(float x){return x*x;}
float fract(float x){return x-floorf(x);}
constexpr V WHITE={1,1,1};
struct Texture{
 int n; unsigned char *p;
 V pixel(int x,int y){
   int i=3*((x%n)+(y%n)*n);return V{float(p[i]),float(p[i+1]),float(p[i+2])}/255.f;
 }
 V get(float u,float v){
   float x=fract(u)*n+n-.5f,y=fract(v)*n+n-.5f;
   return mix(mix(pixel(x,y),pixel(x+1,y),fract(x)),mix(pixel(x,y+1),pixel(x+1,y+1),fract(x)),fract(y));
 }
} maps[28];
struct Vert{V p,n;float u,v; V c;V t;float s;};
struct Tri{int i,j,k;};
struct Shape{Vert* v;Tri* f;int kind;};
RTCDevice device;
RTCScene scene;
vector<Shape> objects;
extern "C" void start(){
 if(!device)device=rtcNewDevice("threads=4");
 if(scene)rtcReleaseScene(scene);
 scene=rtcNewScene(device);objects.clear();
}
extern "C" void texture(int index,int n,unsigned char* p){maps[index]={n,p};}
extern "C" void geometry(int nv,int nf,int kind,Vert *v,Tri *f){
 auto g=rtcNewGeometry(device,RTC_GEOMETRY_TYPE_TRIANGLE);
 rtcSetSharedGeometryBuffer(g,RTC_BUFFER_TYPE_VERTEX,0,RTC_FORMAT_FLOAT3,v,0,sizeof(Vert),nv);
 rtcSetSharedGeometryBuffer(g,RTC_BUFFER_TYPE_INDEX,0,RTC_FORMAT_UINT3,f,0,sizeof(Tri),nf);
 rtcCommitGeometry(g);rtcAttachGeometry(scene,g);rtcReleaseGeometry(g);
 objects.push_back({v,f,kind});
}
extern "C" void commit(){rtcCommitScene(scene);}
unsigned hash32(unsigned x){
 x^=x>>16;x*=0x7feb352dU;x^=x>>15;x*=0x846ca68bU;x^=x>>16;return x;
}
float rnd(int i){return (hash32(i)&0xffffff)/16777216.f;}
const float PI=3.14159265f;
float tone(float x){
 x=max(0.f,x);
 return sat((x*(2.51f*x+.03f))/(x*(2.43f*x+.59f)+.14f));
}
float S; int lamps,quality;
const V sky={.601f,.753f,.991f},warm={1.0,.584f,.28f};
V points[4];V eye,key;float glow[2]={1,1};
extern "C" void keylight(float angle,float l,float r){
  key=V{sinf(angle),-.74f*cosf(angle),.67260687f*cosf(angle)};
  glow[0]=l;glow[1]=r;
}
bool open(V p,V d,float t){
 RTCRay ray={p.x,p.y,p.z,.000022f*S,d.x,d.y,d.z,0,t,~0U,0,0};
 rtcOccluded1(scene,&ray);return ray.tfar>=0;
}
const float rough[]={.873,.715,.84,.852,.953,.361,.643,.974,.814,.97,.561,.275,.534,.417,1.,.801,.254,.874,.981,.164};
const int tex[]={0,1,2,3,4,5,6,7,8,9,10,1,5,0,0,11,5,12,13,10};
V hemi(V n,V a,V b,int j,float r,float t){
 float angle=2*PI*(t+.618034f*j);
 return n*sqrtf(1-r)+(a*cosf(angle)+b*sinf(angle))*sqrtf(r);
}
V trace(V o,V d,int id,int count,int depth=0){
 RTCRayHit hit={};hit.ray={o.x,o.y,o.z,S*.000037f,d.x,d.y,d.z,0,S*80,~0U,0,0};
 hit.hit.geomID=RTC_INVALID_GEOMETRY_ID;
 rtcIntersect1(scene,&hit);
 V n,c;int k;float dist;
 float t=rnd(id),seed=rnd(id+71331);
 if(hit.hit.geomID==RTC_INVALID_GEOMETRY_ID){
    if(quality)return quality==1?mix(V{1.113f,1.31f,1.573f},V{.208f,.572f,.956f},sat(d.z*1.45f+.241f)):V{.027f,.043f,.094f};
    n={0,0,1};k=-1;dist=-o.z/min(-.0001f,d.z);
    float v=1.f/(1.f+.47f*dot(o+d*dist,o+d*dist)/sq(S));
    c=mix(V{.013f,.015f,.022f},V{.041f,.036f,.035f},v);
 }else{
    Shape s=objects[hit.hit.geomID];Tri face=s.f[hit.hit.primID];
    Vert a=s.v[face.i],b=s.v[face.j],c0=s.v[face.k];
    float u=hit.hit.u,v=hit.hit.v,w=1-u-v;
    n=unit(a.n*w+b.n*u+c0.n*v);
    V T=unit(a.t*w+b.t*u+c0.t*v);
    V B=unit(cross(n,T));T=cross(B,n);B=B*a.s;
    dist=hit.ray.tfar;k=s.kind;
    c=a.c*w+b.c*u+c0.c*v;
    if(k==14){
        float v0=sat(a.v*w+b.v*u+c0.v*v);
        float q=powf(abs(dot(n,d)),.48f);
        return mix(V{1.33f,.114f,.006f},V{10.f,4.1f,1.14f},q*sat(1.4f-1.31f*v0));
    }
    float x=a.u*w+b.u*u+c0.u*v,y=a.v*w+b.v*u+c0.v*v;
    V base=maps[tex[k]*2].get(x,y),g=maps[tex[k]*2+1].get(x,y)*2.f-WHITE;
    c=c*base*base;
    if(dot(n,d)>0)n=n*(-1);
    V a1=n*g.z+(T*g.x+B*g.y)*((k==11||k==13)?.52f:.91f);
    if(k==16)a1=n*g.z+(T*g.x+B*g.y)*.52f;
    if(dot(a1,d)<0)n=unit(a1);
 }
 V p=o+d*dist;
 V A=unit(cross(n,abs(n.z)<.8f?V{0,0,1}:V{1,0,0})),B=cross(n,A);
 float ao=0;
 V origin=p+n*(.000032f*S);
 for(int i=0;i<count;i++){
   V l=hemi(n,A,B,i,(i+.5f)/count,t);
   if(open(origin,l,S*(quality?.223f:.164f)))ao+=1.f/count;
 }
 float roughness=k<0?1:rough[k];
 bool metal=k==5||k==12||k==16;
 float diffuse=metal?.137f:1.f,specular=metal?.645f:(k<0?.001f:((k==7||k==2||k==4||k==3)?.009f:.047f));
 float gloss=1-roughness;
 float exp=8+gloss*gloss*476;
 float ambient=(quality==2?.359f:.545f)*(.121f+.879f*ao);
 if(metal)ambient*=(k==5?.75f:.524f);
 V color=c*(sky*(ambient*(.68f+sat(n.z)*.41f))+V{.141f,.093f,.055f}*(ambient*(1-n.z)));
 int sources=quality==2?lamps:2+lamps;
 for(int m=0;m<sources;m++){
   bool lamp=quality==2||m>=2;int ix=quality==2?m:m-2;
   V light=lamp?points[ix]-p:(m==0?(quality?V{-.493f,-.36f,1.363f}:key):V{.17f,1.f,.697f});
   float range=length(light);
   V direct=light/range;
   float radius=lamp?.052f*max(S,.098f)/range:(m?.28f:(quality?.069f:.14f));
   V bright=lamp?warm*(glow[ix]*.104f/(.026f+range*range/sq(max(S,.098f)))):(m?V{.407f,.562f,.802f}:V{2.279f,2.092f,1.769f});
   if(dot(direct,n)<-radius)continue;
   int ns=max(1,(count+1)/2);float ndl=0,highlight=0;
   for(int j=0;j<ns;j++){
      float a=(j*.61803399f+seed)*2*PI;
      V l=unit(direct+V{cosf(a),sinf(a),.33f*sinf(3*a)}*(radius*sqrtf((j+.5f)/ns)));
      float dotp=dot(n,l);
      if(dotp<=0 || !open(origin,l,lamp?max(.0001f,range-.031f*max(S,.098f)):10*S))continue;
      ndl+=dotp;
      float facing=sat(dot(unit(l-d),n));
      highlight+=powf(facing,exp)*(exp+2)*.073f*dotp;
   }
   color=color+bright*(c*(diffuse*ndl/ns)+(metal?c:WHITE)*(specular*highlight/ns));
 }
 if(metal){
    V refl=d-n*(2*dot(d,n));
    float f=sq(1.f-sat(-dot(n,d)));
    float smooth=k==16?.102f:.184f;
    float card=abs(dot(refl,key)-.88f);
    float band=1-sat((card-.038f)/smooth);
    float field=sat((refl.x+.452f)/smooth)*sat((.19f-refl.x)/smooth);
    float sheen=.713f*band+.184f*field*sat(2*refl.z+.3f)+.26f*sat((.23f-abs(refl.z+.5f))/smooth);
    color=color+c*((.719f*sheen+.49f*f+.055f*sat(refl.z))*ao*(quality==2?.31f:1.f));
 }
 if(k==19&&depth<5){
    V behind=trace(p+d*(S*.00012f),d,id,max(count/2,1),depth+1);
    color=mix(behind,color,.449f);
 }
 return color;
}
extern "C" void frame(int W,int H,int aa,int samples,int mode,int lights,float *cfg,unsigned char* out){
 quality=mode;lamps=lights;
 eye=V{cfg[0],cfg[1],cfg[2]};V focus={cfg[3],cfg[4],cfg[5]};
 S=cfg[7];float exposure=cfg[8];
 for(int i=0;i<lights;i++)points[i]=V{cfg[9+3*i],cfg[10+3*i],cfg[11+3*i]};
 V L=unit(focus-eye),R=unit(cross(L,V{0,0,1})),U=cross(R,L);
 float scale=2*tanf(cfg[6]*PI/360.f)/W;
 #pragma omp parallel for schedule(dynamic,4)
 for(int j=0;j<H;j++)for(int i=0;i<W;i++){
   int id=i+j*W;V c={};
   for(int u=0;u<aa;u++){
      float a=(u+.5f)/aa,b=fract(.61803399f*(u-.5f*(aa-1))+.5f);
      V d=unit(L+R*((i+a-W*.5f)*scale)+U*((H*.5f-j-b)*scale));
      c=c+trace(eye,d,id*aa+u,samples);
   }
   c=c*(exposure/aa);
   for(int h=0;h<3;h++)out[id*3+h]=(uint8_t)(255*powf(tone((&c.x)[h]),1.f/2.2f)+.5f);
 }
}
