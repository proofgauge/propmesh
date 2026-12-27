// All input distances are metric. Positive plane equation means inside.
#include <cmath>
#include <algorithm>
using namespace std;
struct V {
    float x,y,z;
    V operator+(V b)const{return {x+b.x,y+b.y,z+b.z};}
    V operator-(V b)const{return {x-b.x,y-b.y,z-b.z};}
    V operator*(float q)const{return {x*q,y*q,z*q};}
};
static float dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;}
static float length(V a){return sqrtf(dot(a,a));}
static float ramp(float x){x=clamp(x,0.f,1.f);return x*x*(3-2*x);}
struct Plane {V n; float d;};
struct Lamp {V p;float r;V color;};
struct Field {float beam,floor,wx,wy; V point;};
static bool cut(V a,V ray,const Plane* planes,int count,float &lo,float &hi){
    for(int i=0;i<count;++i){
        Plane p=planes[i];
        float u=dot(a,p.n)+p.d,v=dot(ray,p.n);
        if(fabsf(v)<1.e-7f){if(u<0)return false;}
        else if(v>0) lo=max(lo,-u/v);
        else hi=min(hi,-u/v);
        if(hi<=lo) return false;
    }
    return true;
}
static float visible(V p,int size,const V* frame,const float* dep){
    V q=p-frame[0];
    float u=dot(q,frame[1])-.5f, v=dot(q,frame[2])-.5f, t=dot(q,frame[3]);
    if(u<0||v<0||u>=size-1||v>=size-1)return 0.f;
    int x=int(u),y=int(v);
    float a=u-x,b=v-y;
    auto at=[=](int i,int j){return ramp(.5f+(dep[j*size+i]-t)*12.5f);};
    return (1-b)*((1-a)*at(x,y)+a*at(x+1,y))+b*((1-a)*at(x,y+1)+a*at(x+1,y+1));
}
extern "C" void shine(int n,const V* p,int size,const V* frame,const float* dep,float* out){
    for(int i=0;i<n;i++)out[i]=visible(p[i],size,frame,dep);
}
// Alternative: equal intervals of thin sheets parallel to the camera sensor.
// Each hit contributes its per-ray cell length, including partial opacity at Z.
static float sheets(float lo,float hi,float cosView,float dz){
    if(dz<=0)return hi-lo;
    float a=lo*cosView/dz,b=hi*cosView/dz;
    return (floorf(b+.5f)-floorf(a+.5f))*dz/cosView;
}
extern "C" void trace(int w,int h,const V* cam,float lens,const float* z,const Plane* planes,int n,const int* counts,int lamps,const Lamp* lights,int mist,float spacing,int size,const V* frame,const float* dep,Field *out){
    const V eye=cam[0],forward=cam[1],right=cam[2],up=cam[3];
    const float unit=36.f/(lens*w);
    #pragma omp parallel for schedule(static)
    for(int y=0;y<h;y++)for(int x=0;x<w;x++){
        int i=y*w+x;
        V d=forward+right*((x+.5f-w*.5f)*unit)+up*((h*.5f-y-.5f)*unit);
        float cosView=1/length(d); d=d*cosView;
        float near=.001f,far=z[i];
        if(!cut(eye,d,planes,6,near,far)){out[i]={};continue;}
        float path=0;
        auto pp=planes+6;
        for(int j=0;j<n;j++){
            float a=near,b=far;
            if(cut(eye,d,pp,counts[j],a,b)){
                float cell=sheets(a,b,cosView,spacing);
                float vis=1;
                if(size&&spacing<=0){
                    int steps=clamp(int((b-a)*109.f)+1,5,128);
                    float sum=0;
                    for(int s=0;s<steps;s++)sum+=visible(eye+d*(a+(b-a)*(s+.5f)/steps),size,frame,dep);
                    vis=sum/steps;
                }
                if(size&&spacing>0){
                    float sum=0;
                    for(float s=(floorf(a*cosView/spacing+.5f)+.5f)*spacing/cosView;s<b;s+=spacing/cosView)
                        if(s>=a)sum+=visible(eye+d*s,size,frame,dep);
                    cell=sum*spacing/cosView;
                }
                path+=cell*vis*expf(-.048f*(a+b));
            }
            pp+=counts[j];
        }
        float bank=0;
        // The optical depth of fog decays exponentially above the floor.
        if(mist){
            float za=(eye.z+d.z*near)+planes[4].d, zb=(eye.z+d.z*far)+planes[4].d;
            constexpr float H=.298f;
            bank=fabsf(za-zb)>.0001f ? (expf(-za/H)-expf(-zb/H))*H*(far-near)/(zb-za) : expf(-za/H)*(far-near);
        }
        V glow={};
        for(int j=0;j<lamps;j++){
            V rel=lights[j].p-eye;
            float t=dot(d,rel),radius=lights[j].r;
            float d2=max(0.f,dot(rel,rel)-t*t), R2=radius*radius;
            if(d2>R2*4)continue;
            float edge=ramp(1.5f-d2*.375f/R2);
            // Analytic single scattering of a softened inverse-square point.
            float s=sqrtf(d2+.0196f*R2);
            float flux=radius/s*(atanf((far-t)/s)-atanf((near-t)/s));
            if(spacing>0){
                float sum=0;
                for(float u=(floorf(near*cosView/spacing)+.5f)*spacing/cosView;u<far;u+=spacing/cosView)
                    sum+=spacing/cosView/((u-t)*(u-t)+s*s);
                flux=radius*sum;
            }
            glow=glow+lights[j].color*(edge*flux*expf(-d2*1.81f/R2));
        }
        auto p=eye+d*far;
        out[i]={path,bank,p.x,p.y,glow};
    }
}
extern "C" void apply_air(int w,int h,const Field* field,const V* rgb,const float* guard,float strength,float intensity,float time,float pulse,V* output){
    #pragma omp parallel for schedule(static)
    for(int i=0;i<w*h;i++){
        const auto& f=field[i]; V C=rgb[i];
        float q=strength*guard[i];
        float mist=f.floor;
        if(mist>1.e-4f)mist*=.89f+.18f*sinf(f.wx*3.2f+f.wy*1.7f-time*.34f)+.11f*sinf(f.wy*3.72f-f.wx*2.8f+time*.49f);
        float ext=1.f/(1.f+q*(mist*.187f+f.beam*.039f));
        output[i]=(C+(V{1.f,.791f,.495f}*(f.beam*intensity)+V{.49f,.58f,.69f}*(mist*.111f)+f.point*(pulse*.019f))*q)*ext;
    }
}
// Finite compact radial footprints. Occlusion, beam boundaries and pressure
// all change opacity continuously. No respawning, trails or image filters.
extern "C" void grains(int w,int h,const float* z,const float* protect,int n,const float* p,V* rgb){
    for(int i=0;i<n;i++,p+=8){
        float x=p[0],y=p[1],t=p[2],rad=p[3];
        if(p[4]<=0||x< -rad||x>w+rad||y< -rad||y>h+rad)continue;
        for(int v=max(0,int(y-rad));v<=min(h-1,int(y+rad));v++)
        for(int u=max(0,int(x-rad));u<=min(w-1,int(x+rad));u++){
            float dx=u+.5f-x,dy=v+.5f-y;
            float weight=max(0.f,1-(dx*dx+dy*dy)/(rad*rad));
            int k=v*w+u;
            float fade=ramp((z[k]-t)/.083f)*protect[k];
            rgb[k]=rgb[k]+V{p[5],p[6],p[7]}*(weight*weight*p[4]*fade);
        }
    }
}
