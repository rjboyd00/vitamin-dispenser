#include <cmath>
#include <algorithm>
#include <cstdint>
#include <vector>
using namespace std;
// columns per triangle: 9 xyz, 3 rgb, 1 part
extern "C" void paint(int w,int h,int n,const float* xyz,uint8_t*out) {
 vector<float>depth(w*h,-10000);vector<int>id(w*h,-1);
 for(int i=0;i<n;i++){
  auto a=xyz+i*13,b=a+3,c=a+6;
  float ux=b[0]-a[0],uy=b[1]-a[1],vx=c[0]-a[0],vy=c[1]-a[1],D=ux*vy-uy*vx;
  if(fabs(D)<.00001)continue;
  int l=max(0,(int)floor(min({a[0],b[0],c[0]}))),r=min(w-1,(int)ceil(max({a[0],b[0],c[0]})));
  int t=max(0,(int)floor(min({a[1],b[1],c[1]}))),bot=min(h-1,(int)ceil(max({a[1],b[1],c[1]})));
  for(int y=t;y<=bot;y++)for(int x=l;x<=r;x++){
   float u=((x-a[0])*vy-(y-a[1])*vx)/D, v=((y-a[1])*ux-(x-a[0])*uy)/D;
   if(u<-.00001||v<-.00001||u+v>1.00001)continue;
   int j=y*w+x;float z=a[2]+u*(b[2]-a[2])+v*(c[2]-a[2]);
   if(z<=depth[j])continue;
   depth[j]=z;id[j]=int(a[12]);for(int k=0;k<3;k++)out[j*3+k]=uint8_t(a[9+k]);
  }
 }
 for(int j=w+1;j<w*(h-1)-1;j++)if(id[j]>=0){
    bool edge=false;
    for(int dc:{-1,1,-w,w})if(id[j+dc]!=id[j] || fabs(depth[j]-depth[j+dc])>1.4f){edge=true;break;}
    if(edge)for(int c=0;c<3;c++)out[j*3+c]=out[j*3+c]*.58f;
 }
}
