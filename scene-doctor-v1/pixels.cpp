// Diagnostic pinhole rasterizer. Perspective-correct linear depth in metres.
// Store the first four crossings of each pixel ray for solid intersection tests.
#include <algorithm>
#include <cmath>
#include <vector>
using namespace std;
namespace {
struct V {
    float x,y,z;
    V operator+(V b)const{return {x+b.x,y+b.y,z+b.z};}
    V operator-(V b)const{return {x-b.x,y-b.y,z-b.z};}
    V operator*(float q)const{return {x*q,y*q,z*q};}
    float dot(V b)const{return x*b.x+y*b.y+z*b.z;}
    V cross(V b)const{return {y*b.z-z*b.y,z*b.x-x*b.z,x*b.y-y*b.x};}
    V unit()const{return *this*(1/sqrtf(max(1e-15f,dot(*this))));}
};
struct Face { int ids[3]; };
struct Hit { float z[4]; };
struct Frame {
    int w,h,ox,oy,mode;
    float focal,near;
    const V *camera;
    Hit *a;
    float *brightness;
    void project(V q, V r, V s, float shade) const {
        V t[3]={q,r,s};
        for(V& p:t){
            p.x=focal*p.x/p.z+camera[4].x-ox;
            p.y=-focal*p.y/p.z+camera[4].y-oy;
            p.z=1/p.z;
        }
        auto [A,B,C]=t;
        float x0=max(.0f,min({A.x,B.x,C.x})),x1=min((float)w,max({A.x,B.x,C.x}));
        float y0=max(.0f,min({A.y,B.y,C.y})),y1=min((float)h,max({A.y,B.y,C.y}));
        if(x0>=x1||y0>=y1)return;
        V e=B-A,f=C-A;
        float det=e.x*f.y-e.y*f.x;
        if(fabsf(det)<1e-7f)return;
        float inv=1/det;
        for(int y=int(y0);y<y1;y++){
            float dy=y+.5f-A.y;
            for(int x=int(x0);x<x1;x++){
                float dx=x+.5f-A.x;
                float u=(dx*f.y-dy*f.x)*inv;
                if(u<0||u>1)continue;
                float v=(dy*e.x-dx*e.y)*inv;
                if(v<0||u+v>1)continue;
                float d=1/(A.z+u*e.z+v*f.z);
                int i=y*w+x;
                auto &hit=a[i];
                if(d<hit.z[0])brightness[i]=shade;
                if(!mode){hit.z[0]=min(hit.z[0],d);continue;}
                for(int k=0;k<4;k++){
                    if(fabsf(hit.z[k]-d)<.000045f)break;
                    if(d<hit.z[k])swap(d,hit.z[k]);
                }
            }
        }
    }
    void tri(V a0,V b,V c,float value)const {
        if(a0.z>=near&&b.z>=near&&c.z>=near){project(a0,b,c,value);return;}
        if(a0.z<near&&b.z<near&&c.z<near)return;
        V p[3]={a0,b,c},o[4];
        int n=0;
        for(int i=0;i<3;i++){
            V u=p[i],v=p[(i+1)%3];
            if(u.z>=near)o[n++]=u;
            if((u.z>=near)!=(v.z>=near))
                o[n++]=u+(v-u)*((near-u.z)/(v.z-u.z));
        }
        for(int i=2;i<n;i++)project(o[0],o[i-1],o[i],value);
    }
};
}
extern "C" void paint(const V *p,int n,const Face *f,int m,const V *camera,int w,int h,
                      int ox,int oy,int mode,Hit *hits,float *shades) {
    vector<V> screen(n);
    for(int i=0;i<n;i++){
        V q=p[i]-camera[0];
        screen[i]={q.dot(camera[1]),q.dot(camera[2]),q.dot(camera[3])};
    }
    Frame frm{w,h,ox,oy,mode,camera[4].z,camera[5].x,camera,hits,shades};
    for(int i=0;i<m;i++){
        auto [a,b,c]=f[i].ids;
        V normal=(p[b]-p[a]).cross(p[c]-p[a]).unit();
        if(normal.dot(p[a]-camera[0])>0)normal=normal*(-1);
        float diffuse=max(0.f,normal.dot(camera[6]));
        float light=camera[5].y*(.91f+.16f*normal.z)+camera[5].z*diffuse;
        frm.tri(screen[a],screen[b],screen[c],light);
    }
}
