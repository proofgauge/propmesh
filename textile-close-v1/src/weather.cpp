#include <algorithm>
#include <cmath>
#include <cstdint>
using namespace std;
struct Grain{
    unsigned seed;
    static float ease(float x){x=clamp(x,0.f,1.f);return x*x*(3-2*x);}
    static float square(float x){return x*x;}
    float cell(int a,int b)const{
        unsigned p=unsigned(a)*786433U+unsigned(b)*941179U+seed*297967U;
        p^=p>>16;p*=0x7feb352dU;p^=p>>15;p*=0x846ca68bU;p^=p>>16;
        return float(p>>8)*(1.f/16777216.f);
    }
    float noise(float x,float y)const{
        int a=floorf(x),b=floorf(y);float s=ease(x-a),t=ease(y-b);
        return (1-t)*((1-s)*cell(a,b)+s*cell(a+1,b))+t*((1-s)*cell(a,b+1)+s*cell(a+1,b+1));
    }
    float spot(float x,float y,float a,float b,float r,float s)const{
        return expf(-square((x-a)/r)-square((y-b)/s));
    }
};
extern "C" void weather(int w,int mode,int seed,float age,float pitch,const uint8_t *original,uint8_t *color,uint8_t *mask){
    int h=w/2;Grain g{unsigned(seed)};
    #pragma omp parallel for schedule(dynamic,16)
    for(int j=0;j<h;j++)for(int i=0;i<w;i++){
        float x=(i+.5f)*2000/w,y=(h-j-.5f)*2000/w;
        int p=(j*w+i)*3;
        float broad=g.noise(x*.0035f,y*.0048f),glaze=g.noise(x*.017f,y*.019f);
        float fibre=g.noise(x*.88f,y*.989f),bite=g.noise(x*.13f,y*.074f);
        float net=g.noise(x*.006f,y*1.331f),warp=g.noise(x*.894f,y*.008f);
        float u=x+6.1f*(glaze-.5f)+1.57f*(bite-.5f)+.664f*(fibre-.5f)+8.4f*(broad-.5f);
        float v=y+5.3f*(g.noise(x*.011f,y*.02f)-.5f)+1.82f*(bite-.5f)+.625f*(fibre-.5f);
        int ix=clamp(int((u+.181f*pitch*roundf(u/pitch)-.181f*u)*w/2000.f),0,w-1);
        int iy=clamp(h-1-int((v+.231f*pitch*roundf(v/pitch)-.231f*v)*w/2000.f),0,h-1);
        int k=(iy*w+ix)*3;
        float imperfection=(.049f+.042f*age)*(warp+net-1)+.125f*(broad-.5f)+.08f*(glaze-.5f)+.116f*(fibre-.5f);
        float sun=age*(.33f+.2f*glaze)*g.ease((y-676+132*(broad-.5f))/295);
        float elbow=g.spot(u,v,957,538,121,99);
        float knee=g.spot(u,v,1148,301,187,101);
        float hem=g.ease((161-v+87*(bite-.4f))/191);
        float rub=clamp(age*max(elbow,max(knee*.715f,hem*.537f))*(.74f+.68f*bite),0.f,1.f);
        float dust=(.044f*age+.337f*age*hem)*(.37f+fibre);
        float stain=age*(.29f*g.spot(u,v,1294,578,69,107)+.25f*g.spot(u,v,746,322,67,62));
        stain*=.56f+.68f*glaze+.46f*bite;
        float pill=g.ease((fibre+.17f*glaze-.955f)*11)*rub;
        float defect=clamp((rub-.38f)*1.39f,0.f,1.f);
        float thread=g.ease((net+.193f*warp-.825f)*8)*defect;
        float dx=u-956,dy=v-544;
        float mx=fabsf(dx+dy*.124f),my=fabsf(dy-dx*.089f);
        float outside=max(mx-76,my-57);
        bool patched=mode==1 || age>.885f;
        bool stitch=patched&&abs(outside+6.3f)<.927f&&fmodf(mx+my,8.8f)<6.32f;
        bool edge=patched&&fabsf(outside)<1.41f;
        float bleed=g.ease((.48f+.456f*bite)*rub);
        float value[3]={221,194,151}, dirt[3]={173,137,89};
        float height=.19f+.067f*warp+.047f*bite+.58f*pill-.185f*thread;
        if(mode==11)height+=g.ease((original[k]-219.f)/26.f)*.62f;
        if(mode==7||mode==8||mode==9)height+=.113f*original[k]/255;
        for(int z=0;z<3;z++){
            float base=original[k+z];
            float c=(1+imperfection-stain)*base;
            c+=(value[z]-c)*(sun+.272f*bleed);
            c+=(dirt[z]-c)*dust;
            c+=pill*39-52*thread;
            if(patched&&outside<=0){
                c=(value[z]-(z==0?37:42))*(.919f+.152f*fibre+.23f*(glaze-.5f)+.095f*(warp-.6f));
                height=.636f+.061f*bite;
            }
            if(edge){height=.459f;c*=.71f;}
            if(stitch){height=.966f;c=value[z];}
            color[p+z]=uint8_t(clamp(c,0.f,255.f)+.49f);
        }
        mask[p]=uint8_t(clamp(height,0.f,1.f)*255);
        mask[p+1]=uint8_t(clamp(rub,0.f,1.f)*255);
        mask[p+2]=uint8_t(clamp(.184f+.47f*pill+.114f*bleed+.212f*dust,0.f,1.f)*255);
    }
}
