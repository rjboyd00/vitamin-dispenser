#include <cmath>
#include <vector>
#include <algorithm>
using namespace std;
extern "C" void paint(int w,int h,int n,double* triangles, unsigned char* image,float unit,int quality){
 vector<float> z(w*h,-1e8); vector<int> face(w*h,-1);
 for(int k=0;k<n;k++){
    auto t=triangles+12*k;
    double ax=t[0],ay=t[1],az=t[2],bx=t[3]-ax,by=t[4]-ay,bz=t[5]-az,cx=t[6]-ax,cy=t[7]-ay,cz=t[8]-az;
    double den=bx*cy-by*cx;
    if(abs(den)<1e-7)continue;
    int x0=max(0,(int)floor(ax+min(0.,min(bx,cx)))),x1=min(w-1,(int)ceil(ax+max(0.,max(bx,cx))));
    int y0=max(0,(int)floor(ay+min(0.,min(by,cy)))),y1=min(h-1,(int)ceil(ay+max(0.,max(by,cy))));
    for(int y=y0;y<=y1;y++)for(int x=x0;x<=x1;x++){
       double b=((x-ax)*cy-(y-ay)*cx)/den,c=(bx*(y-ay)-by*(x-ax))/den;
       if(b<-.000001||c<-.000001||b+c>1.000001)continue;
       int j=x+y*w;double d=az+b*bz+c*cz;
       if(d>z[j]){z[j]=d;face[j]=k;}
    }
 }
 vector<int> ox,oy; vector<float> rad;
 for(int i=0;i<quality;i++){
    float r=.6+unit*3.2f*pow((i+.5)/quality,1.7);
    ox.push_back(round(cos(i*2.39996)*r));oy.push_back(round(sin(i*2.39996)*r));rad.push_back(r);
 }
 for(int y=1;y<h-1;y++)for(int x=1;x<w-1;x++){
    int j=x+y*w,k=face[j]; if(k<0)continue;
    auto t=triangles+12*k;
    float oc=0;int edge=0;
    for(int i=0;i<quality;i++){
        int u=x+ox[i],v=y+oy[i]; if(u<0||u>=w||v<0||v>=h)continue;
        float d=z[u+w*v]-z[j]; if(d>rad[i]*.55f)oc+=min(1.f,(d/rad[i]-.55f))*max(0.f,1-d/(unit*10));
    }
    if(abs(z[j+1]-z[j])>unit*.6f||abs(z[j-1]-z[j])>unit*.6f||abs(z[j+w]-z[j])>unit*.6f||abs(z[j-w]-z[j])>unit*.6f)edge=1;
    float f=(1.-.9*oc/quality)*(edge?.65:1.);
    for(int c=0;c<3;c++)image[4*j+c]=clamp(t[c+9]*f,0.,255.);
    image[4*j+3]=255;
 }
}
