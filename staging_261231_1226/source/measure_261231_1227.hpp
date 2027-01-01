// Cell counts sampled every 2.5 ms. A moving capsule can touch two regions.
// 'on' counts centers above the stairs, 'below' counts bodies entirely below the neck.
int sampleCount=0, peakOn=0, activeNow=0, stagedNow=0, passedNeck=0, sumOn=0, highCount=0;
unsigned stairVisitors=0,neckVisitors=0,isolatedMask=0;
int suspended=0,maxSuspended=0, emptyQueue=0,supplyGap=0;
V anchor[32];
void measure(){
    if(it%(25000/p.stepsUs))return;
    unsigned hi=0,lo=0; activeNow=stagedNow=passedNeck=0;
    for(int i=0;i<p.n;i++){
        auto& v=b[i]; if(v.out)continue;
        bool released=v.x.z+p.h*abs(v.u.z)+p.r<88;
        if(released){lo|=1u<<i;passedNeck++;neckVisitors|=1u<<i;}
        else hi|=1u<<i;
        if(v.x.y < -21.675 && v.x.z<44){
            activeNow++;stairVisitors|=1u<<i;
        }else if(released && v.x.z>=44)stagedNow++;
    }
    sampleCount++;sumOn+=activeNow;peakOn=max(peakOn,activeNow);
    if(activeNow>7)highCount++;
    if(activeNow==0)emptyQueue++;
    bool linked=false,still=(hi==isolatedMask);
    for(int i=0;i<p.n && hi;i++)if(hi&(1u<<i)){
        auto& v=b[i];
        if(still && sq(v.x-anchor[i])>.25)still=false;
        for(int j=0;j<v.count;j++){
            int u=v.seen[j];
            if(u<p.n && (lo&(1u<<u))){linked=true;break;}
        }
    }
    // Unchanged upper group, all centers within 0.5 mm of a fixed snapshot,
    // no positive contact to any fully released capsule. Do not label backed-up flow a bridge.
    if(hi && !linked){
        if(!still){for(int i=0;i<p.n;i++)anchor[i]=b[i].x;suspended=0;}
        isolatedMask=hi; suspended++; maxSuspended=max(maxSuspended,suspended);
        if(suspended>=401 && !activeNow)supplyGap++;
    }else{isolatedMask=0;suspended=0;}
}
string compartment(){
    ostringstream s;
    s<<activeNow<<','<<stagedNow<<','<<passedNeck<<','<<__builtin_popcount(stairVisitors)<<','<<__builtin_popcount(neckVisitors);
    return s.str();
}
