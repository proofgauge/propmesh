// CPU triangle rasterizer for transparent-mask, base color and directional shadow tests.
#include <cmath>
#include <algorithm>
#include <vector>
#include <cstdint>
#include <chrono>

using namespace std;
struct V{
    float x,y,z;
    V operator+(V b)const{return {x+b.x,y+b.y,z+b.z};}
    V operator-(V b)const{return {x-b.x,y-b.y,z-b.z};}
    V operator*(float s)const{return {x*s,y*s,z*s};}
    V operator*(V b)const{return {x*b.x,y*b.y,z*b.z};}
    float dot(V b)const{return x*b.x+y*b.y+z*b.z;}
    V unit()const{return *this*(1.f/sqrtf(max(1e-20f,dot(*this))));}
};
static float sat(float x){return max(0.f,min(1.f,x));}
static V mix(V a,V b,float k){return a+(b-a)*k;}
struct Tex{
    int w,h;
    unsigned char* px;
    V at(int x,int y)const{
        int i=x<0?w-1:(x==w?0:x);
        int j=y<0?h-1:(y==h?0:y);
        auto p=px+(i+w*j)*3;
        return V{float(*p),float(p[1]),float(p[2])};
    }
    V color(float u,float v)const{
        u=(u-floorf(u))*w-.5f;
        v=(v-floorf(v))*h-.5f;
        int x=floorf(u),y=floorf(v);
        V q=mix(mix(at(x,y),at(x+1,y),u-x),mix(at(x,y+1),at(x+1,y+1),u-x),v-y)*(1.f/255);
        return q*q*(V{.77f,.77f,.77f}+q*.23f);
    }
};
struct Basis{V x,y,z;
    V operator*(V p)const{return {p.dot(x),p.dot(y),p.dot(z)};}
};
struct Instance{Basis mat;V origin;Basis normal;};
struct Vertex{V p,n,c;float a,u,v;};
struct Tri{unsigned i,j,k;};
struct Draw{
    int node,material,n,f,tex,both,water,mirror;
    float cutoff;
    Vertex* data;
    Tri* indices;
};
struct Params{
    V eye;
    Basis camera;
    V center;
    Basis sun;
    float focal,scale,near,far,fill;
};
struct Projected{V s,n,c;float a,u,v;};
struct Pixel{V color;float z;int owner;};
static vector<Tex> textures;
static vector<Draw> draws;
static vector<Instance> objects;
static vector<Projected> vertices;
static vector<float> depth;
static vector<Pixel> screen;
static Params scene;
static int W,H,S;
static unsigned char gammaLut[65536];
static V white{1,1,1};

extern "C" void reset(){
    draws.clear();objects.clear();textures.clear();
    for(int i=0;i<65536;i++){
        float x=i/6720.f;
        gammaLut[i]=roundf(255*powf(x/(.84f+x),1/2.2f));
    }
}
extern "C" void addTexture(int w,int h,unsigned char* data){
    textures.push_back({w,h,data});
}
extern "C" void addObject(Instance* x){objects.push_back(*x);}
extern "C" void addBatch(int node,int material,int n,int f,int texture,int both,int water,
                         int mirror,float threshold,Vertex* v,Tri* t){
    draws.push_back({node,material,n,f,texture,both,water,mirror,threshold,v,t});
}

static V reflectSky(V dir){
    float y=sat(dir.y*3);
    return mix({1.69f,1.712f,1.788f},{.373f,.786f,1.38f},sqrtf(y));
}
static float lit(V q,V n){
    V uv=scene.sun*(q-scene.center);
    float x=S*.5f+uv.x*scene.scale,y=S*.5f+uv.y*scene.scale;
    if(x<1||x>S-1||y<1||y>S-1)return 1;
    // Compensate one shadow texel of surface slope and depth roundoff.
    float c=fabsf(n.dot(scene.sun.z));
    float b=(.42f+min(3.4f,.82f*sqrtf(sat(1-c*c))/(c+.01f)))/scene.scale;
    return uv.z-b<=depth[int(y)*S+int(x)];
}

static V shade(const Draw& item,V c,V n,V p,V ray,float z){
    V beam=scene.sun.z*(-1);
    float ndotl=sat(n.dot(beam)),direct=lit(p,n);
    V ambient=V{.615f,.697f,.883f}*((.49f+.261f*n.y)*scene.fill);
    V key=V{1.811f,1.44f,1.003f}*(ndotl*direct);
    float glint=sat(n.dot((beam-ray).unit()));
    V base=c*(ambient+key);
    if(item.water){
        V refl=ray-n*(2*n.dot(ray));
        float f=sat(1+ray.dot(n));
        base=mix(base,reflectSky(refl),.047f+.46f*f*f*f*f);
        base=base+key*(1.54f*powf(glint,227.f));
    }
    float t=max(0.f,z-8)/scene.far;
    return mix(base,V{1.07f,1.32f,1.61f},sat(t*(.113f+.24f*t)));
}

static Projected intersection(const Projected& a,const Projected& b,float plane){
    float t=(plane-a.s.z)/(b.s.z-a.s.z);
    auto p=mix(a.s,b.s,t);
    p.z=plane;
    return {p,mix(a.n,b.n,t),mix(a.c,b.c,t),a.a+t*(b.a-a.a),a.u+t*(b.u-a.u),a.v+t*(b.v-a.v)};
}
static V perspective(V v){
    float iz=1.f/v.z;
    return {W*.5f+scene.focal*v.x*iz,H*.5f+scene.focal*v.y*iz,iz};
}
template<bool shadow>
static void fillTri(const Draw& item,const Projected& a,const Projected& b,const Projected& c){
    V A=a.s,B=b.s,C=c.s;
    if(!shadow){A=perspective(A);B=perspective(B);C=perspective(C);}
    V u=B-A,v=C-A;
    float area=u.x*v.y-u.y*v.x;
    if(fabsf(area)<1.e-9f || (!item.both && (area>0)!=bool(item.mirror)))return;
    int width=shadow?S:W,height=shadow?S:H;
    int x0=max(0,int(ceilf(min({A.x,B.x,C.x})-.5f)));
    int y0=max(0,int(ceilf(min({A.y,B.y,C.y})-.5f)));
    int x1=min(width-1,int(floorf(max({A.x,B.x,C.x})-.5f)));
    int y1=min(height-1,int(floorf(max({A.y,B.y,C.y})-.5f)));
    if(x1<x0||y1<y0)return;
    float r=1/area;
    // Bound long thin faces such as roof beams by their row intersections.
    // Leave a conservative pixel margin. The edge tests remain authoritative.
    bool narrow=(x1-x0>16 && (x1-x0)*(y1-y0)>2.5f*fabsf(area));
    for(int y=y0;y<=y1;y++){
        int first=x0,last=x1;
        if(narrow){
            float lo=1e30f,hi=-1e30f;
            auto edge=[&](V start,V end){
                if(y+.5f<min(start.y,end.y)||y+.5f>max(start.y,end.y))return;
                float dy=end.y-start.y;
                if(fabsf(dy)<.0001f){
                    lo=min(lo,min(start.x,end.x));hi=max(hi,max(start.x,end.x));return;
                }
                float x=start.x+(end.x-start.x)*((y+.5f-start.y)/dy);
                hi=max(hi,x);lo=min(lo,x);
            };
            edge(A,B);edge(B,C);edge(C,A);
            if(lo<=hi){first=max(x0,int(floorf(lo))-1);last=min(x1,int(ceilf(hi))+1);}
        }
        for(int x=first;x<=last;x++){
        float dx=x+.5f-A.x,dy=y+.5f-A.y;
        float j=(dx*v.y-dy*v.x)*r,k=(dy*u.x-dx*u.y)*r,i=1-j-k;
        if(min({i,j,k})<-.000001f)continue;
        int id=y*width+x;
        float z=i*A.z+j*B.z+k*C.z;
        if(shadow){
            if(z<depth[id] && (item.cutoff==0||a.a*i+b.a*j+c.a*k>=item.cutoff))depth[id]=z;
        }else{
            z=1.f/z;
            if(z>=screen[id].z)continue;
            i*=z*A.z;j*=z*B.z;k*=z*C.z;
            if(item.cutoff>0 && a.a*i+b.a*j+c.a*k<item.cutoff)continue;
            V color=a.c*i+b.c*j+c.c*k;
            if(item.tex>=0)color=color*textures[item.tex].color(a.u*i+b.u*j+c.u*k,a.v*i+b.v*j+c.v*k);
            V normal=(a.n*i+b.n*j+c.n*k).unit();
            V d=scene.camera.z+scene.camera.x*((x+.5f-W*.5f)/scene.focal)+scene.camera.y*((y+.5f-H*.5f)/scene.focal);
            if(item.both && d.dot(normal)>0)normal=normal*(-1);
            screen[id]={shade(item,color,normal,scene.eye+d*z,d.unit(),z),z,item.node};
        }
        }
    }
}

template<bool shadow>
static void draw(const Draw& item){
    auto& obj=objects[item.node];
    const Basis& basis=shadow?scene.sun:scene.camera;
    V rel=obj.origin-(shadow?scene.center:scene.eye);
    vertices.resize(item.n);
    for(int i=0;i<item.n;i++){
        auto& a=item.data[i];
        V p=basis*(obj.mat*a.p+rel);
        auto& dest=vertices[i];
        if(shadow){
            p.x=S*.5f+scene.scale*p.x;p.y=S*.5f+scene.scale*p.y;
        }else{
            dest.n=(obj.normal*a.n).unit();
            dest.c=a.c;dest.u=a.u;dest.v=a.v;
        }
        dest.s=p;dest.a=a.a;
    }
    for(int i=0;i<item.f;i++){
        auto t=item.indices[i];
        auto& a=vertices[t.i];
        auto& b=vertices[t.j];
        auto& c=vertices[t.k];
        if(shadow){
            if(max({a.s.x,b.s.x,c.s.x})<0 || min({a.s.x,b.s.x,c.s.x})>S ||
               max({a.s.y,b.s.y,c.s.y})<0 || min({a.s.y,b.s.y,c.s.y})>S)continue;
        }else if(min({a.s.z,b.s.z,c.s.z})<scene.near){
            if(max({a.s.z,b.s.z,c.s.z})<=scene.near)continue;
            const Projected *poly[4]={&c,&a,&b,&c};
            Projected clip[5];
            int count=0;
            for(int e=1;e<4;e++){
                bool h=poly[e-1]->s.z>=scene.near,q=poly[e]->s.z>=scene.near;
                if(q!=h)clip[count++]=intersection(*poly[e-1],*poly[e],scene.near);
                if(q)clip[count++]=*poly[e];
            }
            for(int k=2;k<count;k++)fillTri<false>(item,clip[0],clip[k-1],clip[k]);
            continue;
        }
        fillTri<shadow>(item,a,b,c);
    }
}

extern "C" void render(Params* params,int w,int h,int aa,int resolution,int reuse,
                       unsigned char* out,double* times,unsigned* ids){
    W=w*aa;H=h*aa;S=resolution;
    scene=*params;scene.focal*=aa;
    scene.scale=S/params->scale;
    using Clock=chrono::steady_clock;
    if(!reuse){
        depth.assign(S*S,1.e30f);
        for(auto& item:draws){
            auto t=Clock::now();
            draw<true>(item);
            times[2*item.node]+=chrono::duration<double>(Clock::now()-t).count();
        }
    }
    screen.assign(W*H,Pixel{{},scene.far,-1});
    for(auto& item:draws){
        auto t=Clock::now();
        draw<false>(item);
        times[2*item.node+1]+=chrono::duration<double>(Clock::now()-t).count();
    }
    #pragma omp parallel for schedule(static)
    for(int y=0;y<h;y++)for(int x=0;x<w;x++){
        int o=y*w+x;
        V sum{};
        for(int j=0;j<aa;j++)for(int i=0;i<aa;i++){
            int sx=x*aa+i,sy=y*aa+j,id=sx+sy*W;
            Pixel px=screen[id];
            if(i==aa/2&&j==aa/2)ids[o]=px.owner+1;
            if(px.owner<0){
                V d=scene.camera.z+scene.camera.x*((sx+.5f-W*.5f)/scene.focal)+scene.camera.y*((sy+.5f-H*.5f)/scene.focal);
                sum=sum+reflectSky(d.unit());
                continue;
            }
            // Screen-space contact in four opposed pairs; no image filter.
            float ao=0;
            for(int d: {3*aa,11*aa}){
                auto pair=[&](int advance){
                    float a=px.z-screen[id-advance].z;
                    float b=px.z-screen[id+advance].z;
                    float scale=scene.focal/(d*max(.05f,px.z));
                    return sat((a+b)*scale-.14f)*sat(1.38f-max(abs(a),abs(b))*scale*.18f);
                };
                if(sx>=d&&sx+d<W)ao+=pair(d);
                if(sy>=d&&sy+d<H)ao+=pair(d*W);
            }
            sum=sum+px.color*(1-.106f*ao);
        }
        auto write=[aa](float a){return gammaLut[int(max(0.f,min(65535.f,a*6720/(aa*aa))))];};
        out[3*o]=write(sum.x);out[3*o+1]=write(sum.y);out[3*o+2]=write(sum.z);
    }
}

extern "C" void shadowMap(Params* params,int resolution,float* result,double* timing){
    S=resolution;
    scene=*params;scene.scale=S/params->scale;
    depth.assign(S*S,1.e30f);
    using Clock=chrono::steady_clock;
    for(auto& item:draws){
        auto t=Clock::now();
        draw<true>(item);
        timing[item.node]+=chrono::duration<double>(Clock::now()-t).count();
    }
    copy(depth.begin(),depth.end(),result);
}

extern "C" void loadMap(int resolution,const float* data){
    S=resolution;
    depth.assign(data,data+S*S);
}
