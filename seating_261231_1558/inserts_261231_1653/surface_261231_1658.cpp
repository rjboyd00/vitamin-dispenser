// Arbitrary convex mesh, symmetric under reflections in local coordinates 0 and 2.
#include "rotations_261231_1656.cpp"
struct Hull {
 double box[3];const double *vertices,*planes;int nv,nf,left,maxdepth;
 int test(const Frame& f,int depth){
  Range pos[3];double ml[3],mh[3];bool mids=true;
  for(int i=0;i<3;i++){
   double l=-box[i],h=box[i];ml[i]=l;mh[i]=h;
   const auto *q=f.r[i]; const double *r=f.mid[i];
   for(int k=0;k<3*nv;k+=3){
    auto p=vertices+k;
    auto z=q[0]*p[0]+q[1]*p[1]+q[2]*p[2];
    h=min(h,box[i]-z.l);l=max(l,-box[i]-z.h);
    double exact=r[0]*p[0]+r[1]*p[1]+r[2]*p[2];
    mh[i]=min(mh[i],box[i]-exact);ml[i]=max(ml[i],-box[i]-exact);
    if(l>h+eps)return 1;
   }
   mids=mids && mh[i]>=ml[i];
   pos[i]={l-eps,h+eps};
  }
  bool safe=true;
  for(int k=0;k<3*nf;k+=3){
   auto p=planes+k;
   double upper=0,nominal=0;
   for(int i=0;i<3;i++){
    const auto *q=f.r[i]; const double *r=f.mid[i];
    auto z=q[0]*p[0]+q[1]*p[1]+q[2]*p[2];
    upper-=(z*pos[i]).l;
    if(mids){
     double coeff=-(r[0]*p[0]+r[1]*p[1]+r[2]*p[2]);
     nominal+=max(ml[i]*coeff,mh[i]*coeff);
    }
   }
   if(upper>1-1e-7){
    safe=false;
    if(mids && nominal>=1)return -1;
    if(!mids)break;
   }
  }
  if(safe)return 1;
  if(depth>=maxdepth)return -1;
  return 0;
 }
 bool go(Cell cell,int id,int depth){
  if(--left<0)return false;
  int result=depth<layers?test(cache[id],depth):test(Frame(cell),depth);
  if(result!=0)return result==1;
  int k=split(depth);
  return go(cell.sub(k,0),id*2,depth+1)&&go(cell.sub(k,1),id*2+1,depth+1);
 }
};
extern "C" void poly(int n,const double* b,const double* vertices,int nv,const double* normals,int nf,int nodes,int depth,int* out){
 init();
 for(int i=0;i<n;i++){
  Hull h;h.vertices=vertices;h.planes=normals;h.nv=nv;h.nf=nf;h.left=nodes;h.maxdepth=depth;
  for(int k=0;k<3;k++)h.box[k]=b[3*i+k]/2+1e-6;
  bool ok=h.go(base,1,0);
  out[i]=(nodes+1-h.left)*(ok?1:-1);
 }
}
