#include <vector>
#include <algorithm>
#include <numeric>
#include <random>
#include <cmath>
using namespace std;
struct Pool {
 vector<int> active,where;
 Pool(int n):where(n,-1){}
 void add(int v){where[v]=active.size();active.push_back(v);}
 void del(int v){int u=active.back();active[where[v]]=u;where[u]=where[v];where[v]=-1;active.pop_back();}
};
extern "C" int improve(const int n,const int m,int *idx,int *offset,int *best,int steps,int seed,double *prior){
 mt19937 rnd(seed);
 Pool chosen(n),free(m);
 vector<int> cnt(m),who(m),last(n,-1);
 vector<double> cost(m),gain(n),loss(n);
 vector<vector<int>> cols(m);
 for(int j=0;j<n;j++)for(int h=offset[j];h<offset[j+1];h++)cols[idx[h]].push_back(j);
 for(int i=0;i<m;i++){
   free.add(i); cost[i]=0.4+3.0/sqrt(cols[i].size());
   for(int j:cols[i])gain[j]+=cost[i];
 }
 auto pick=[&](int j,int turn){
  chosen.add(j);last[j]=turn;
  for(int h=offset[j];h<offset[j+1];h++){
   int i=idx[h];
   if(cnt[i]==0){
    free.del(i);
    for(int q:cols[i])gain[q]-=cost[i];
    loss[j]+=cost[i];
   }else if(cnt[i]==1)loss[who[i]]-=cost[i];
   who[i]^=j;cnt[i]++;
  }
 };
 auto unpick=[&](int j,int turn){
  chosen.del(j);last[j]=turn;
  for(int h=offset[j];h<offset[j+1];h++){
   int i=idx[h];
   who[i]^=j;cnt[i]--;
   if(cnt[i]==0){
    free.add(i);
    for(int q:cols[i])gain[q]+=cost[i];
    loss[j]-=cost[i];
   }else if(cnt[i]==1)loss[who[i]]+=cost[i];
  }
 };
 auto drop=[&](int turn,int avoid){
  int low=-1;
  for(int j:chosen.active)if(j!=avoid && (low<0||loss[j]<loss[low]-1e-8||(abs(loss[j]-loss[low])<1e-8 && last[j]<last[low])))low=j;
  unpick(low,turn);
  return low;
 };
 if(best[0]>=0){
  for(int j=0;j<n;j++)if(best[j])pick(j,0);
 }else{
  while(!free.active.empty()){
   int high=-1;double point=0.;
   for(int j=0;j<n;j++)if(chosen.where[j]<0){
    double q=gain[j]*(1.+.09*(rnd()%100)/100.+prior[j]);
    if(q>point){point=q;high=j;}
   }
   pick(high,0);
  }
 }
 int opt=n+1,lastpick=-1;
 for(int turn=1;turn<=steps;turn++){
  if(free.active.empty()){
   opt=chosen.active.size();
   fill(best,best+n,0);for(int j:chosen.active)best[j]=1;
   drop(turn,-1);lastpick=-1;
   continue;
  }
  int skip=drop(turn,lastpick);
  int r=free.active[rnd()%free.active.size()];
  int high=-1;double mx=-1;
  for(int j:cols[r])if(j!=skip){
   double score=gain[j]*(1+.04*prior[j]);
   if(score>mx+1e-7||(abs(score-mx)<1e-7&&last[j]<last[high]))high=j,mx=score;
  }
  if(high==-1)high=skip;
  if(turn%37==0)high=cols[r][rnd()%cols[r].size()];
  pick(high,turn);lastpick=high;
  for(int i:free.active){
   cost[i]+=1;
   for(int j:cols[i])gain[j]+=1;
  }
  if(turn%5000==0){
   for(int i=0;i<m;i++){
    double dw=1.-.5*cost[i];cost[i]+=dw;
    if(cnt[i]==1)loss[who[i]]+=dw;
    if(!cnt[i])for(int j:cols[i])gain[j]+=dw;
   }
  }
 }
 return opt;
}
