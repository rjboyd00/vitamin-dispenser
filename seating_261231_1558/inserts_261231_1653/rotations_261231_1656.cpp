// Sufficient single-object test for any orientation of an inscribed ellipsoid.
// Dimensions are full widths throughout. Unfinished branches always reject.
#include <algorithm>
#include <array>
#include <cmath>
#include <vector>
#include <cstdint>
using namespace std;
constexpr double eps=1e-10;
struct Range{
 double l,h;
 double mn()const{return min(abs(l),abs(h))*(l*h>0);}
 double mx()const{return max(abs(l),abs(h));}
 Range operator-()const{return {-h,-l};}
 Range operator*(Range b)const{
  double a=l*b.l,c=l*b.h,d=h*b.l,e=h*b.h;
  return {min(min(a,c),min(d,e)),max(max(a,c),max(d,e))};
 }
 Range operator+(Range b)const{return {l+b.l,h+b.h};}
 Range operator*(double x)const{return x>=0?Range{l*x,h*x}:Range{h*x,l*x};}
};
inline double sq(double x){return x*x;}
inline double down(double a,int b){return b==0?sin(a):cos(a);}
Range trig(double a,double b,int cosflag){
 // All angles lie in [0,pi].
 double l=down(a,cosflag),h=down(b,cosflag);
 return {min(l,h)-eps,(!cosflag&&a<=M_PI/2&&b>=M_PI/2?1.:max(l,h))+eps};
}
struct Cell{
 double l[3],h[3];
 Cell sub(int k,int part)const{
  auto child=*this;
  if(part)child.l[k]=.5*(l[k]+h[k]);else child.h[k]=.5*(l[k]+h[k]);
  return child;
 }
};
struct Frame{
 Range r[3][3];
 double mid[3][3];
 Frame(const Cell&c){
  for(int k=0;k<2;k++){
   Range s[3],t[3];
   for(int j=0;j<3;j++){
    double a=k?(c.l[j]+c.h[j])*.5:c.l[j],b=k?a:c.h[j];
    s[j]=trig(a,b,0);t[j]=trig(a,b,1);
   }
   // Column one of the rotation is in the positive octant. Independent
   // sign flips of the box and principal axes cover all other frames.
   Range tmp[3][3]={{t[0]*t[1],-s[0]*t[2]+(-t[0])*s[1]*s[2],s[0]*s[2]+(-t[0])*s[1]*t[2]},
                     {s[0]*t[1],t[0]*t[2]+(-s[0])*s[1]*s[2],-t[0]*s[2]+(-s[0])*s[1]*t[2]},
                     {s[1],t[1]*s[2],t[1]*t[2]}};
   for(int i=0;i<3;i++)for(int j=0;j<3;j++){
    if(k)mid[i][j]=(tmp[i][j].l+tmp[i][j].h)*.5;
    else r[i][j]={max(-1.,tmp[i][j].l),min(1.,tmp[i][j].h)};
   }
  }
 }
};
static const Cell base={{0,0,0},{M_PI/2,M_PI/2,M_PI}};
static const int layers=13;
static vector<Frame> cache;
int split(int depth){return (depth+2)%3;}
void init(){
 if(!cache.empty())return;
 cache.reserve(1<<layers);
 vector<Cell> cells={base,base};
 cache.emplace_back(base);
 for(int i=1;i<(1<<layers);i++){
  int j=split(31-__builtin_clz((unsigned)i));
  cache.emplace_back(cells[i]);
  cells.push_back(cells[i].sub(j,0));cells.push_back(cells[i].sub(j,1));
 }
}
struct Test{
 double a[3],ia[3],box[3];int left,limit;
 bool atcenter(const Frame& f){
  double d[3];
  for(int i=0;i<3;i++){
   double w=0;
   for(int j=0;j<3;j++)w+=a[j]*sq(f.mid[i][j]);
   d[i]=box[i]-sqrt(w);
   if(d[i]<0)return false;
  }
  for(int k=0;k<4;k++){
   double q=0;
   for(int j=0;j<3;j++)q+=ia[j]*sq(d[0]*f.mid[0][j]+(k&1?1:-1)*d[1]*f.mid[1][j]+(k&2?1:-1)*d[2]*f.mid[2][j]);
   if(q>=1.)return true;
  }
  return false;
 }
 int test(const Frame&f,int depth){
  double x[3],high[3];
  for(int i=0;i<3;i++){
   auto p=f.r[i];
   x[i]=max(a[2]+(a[0]-a[2])*sq(p[0].mn())+(a[1]-a[2])*sq(p[1].mn()),
            a[1]+(a[0]-a[1])*sq(p[0].mn())-(a[1]-a[2])*sq(p[2].mx()));
   high[i]=min({sq(box[i]),a[0]-(a[0]-a[1])*sq(p[1].mn())-(a[0]-a[2])*sq(p[2].mn()),
                a[1]+(a[0]-a[1])*sq(p[0].mx())-(a[1]-a[2])*sq(p[2].mn())});
   if(x[i]>high[i]+eps)return 1;
  }
  double d[3],norm2=0;
  for(int i=0;i<3;i++){
   x[i]=max(x[i],a[0]+a[1]+a[2]-high[(i+1)%3]-high[(i+2)%3]);
   if(x[i]>high[i]+eps)return 1;
   d[i]=max(0.,box[i]-sqrt(x[i]))+eps;
   norm2+=d[i]*d[i];
  }
  if(norm2*ia[2]<1-eps)return 1;
  bool safe=true;
  for(int k=0;k<4;k++){
   double mi[3],ma[3];
   for(int j=0;j<3;j++){
    auto p=f.r[0][j]*d[0]+f.r[1][j]*(k&1?d[1]:-d[1])+f.r[2][j]*(k&2?d[2]:-d[2]);
    mi[j]=sq(p.mn());ma[j]=sq(p.mx());
   }
   double bound=min({ia[2]*norm2-(ia[2]-ia[0])*mi[0]-(ia[2]-ia[1])*mi[1],
     ia[1]*norm2-(ia[1]-ia[0])*mi[0]+(ia[2]-ia[1])*ma[2],
     ia[0]*norm2+(ia[1]-ia[0])*ma[1]+(ia[2]-ia[0])*ma[2]});
   if(bound>=1-eps){safe=false;break;}
  }
  if(safe)return 1;
  if(depth>=limit || atcenter(f))return -1;
  return 0;
 }
 bool go(Cell cell,int id,int depth){
  if(--left<0)return false;
  int ok=depth<layers?test(cache[id],depth):test(Frame(cell),depth);
  if(ok!=0)return ok==1;
  int j=split(depth);
  return go(cell.sub(j,0),id*2,depth+1)&&go(cell.sub(j,1),id*2+1,depth+1);
 }
 bool covered(const double*e,const double*b,int n,int depth){
  left=n;limit=depth;
  for(int i=0;i<3;i++){box[i]=b[i]+1.e-6;a[i]=sq(e[i]);ia[i]=1/a[i];}
  // If an offset of one normalized radius were possible, using unit
  // normals as rows of U gives sum(gaps)>=|det(U)| by Cramer's rule.
  if(box[0]*box[1]*box[2]<2*e[0]*e[1]*e[2]*(1-eps))return true;
  for(int i=0;i<3;i++)if(box[i]>=2*e[i])return false;
  return go(base,1,0);
 }
};
extern "C" void check(int n,const double* e,const double*b,int maxnodes,int depth,int* count){
 init();
 for(int k=0;k<n;k++){
  Test test;
  bool result=test.covered(e+3*k,b+3*k,maxnodes,depth);
  count[k]=(1+maxnodes-test.left)*(result?1:-1);
 }
}
