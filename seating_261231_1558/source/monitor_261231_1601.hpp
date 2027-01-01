    // A mechanical timing hypothesis. No capsule is attached to a gate or removed early.
    double dwellStart=-10,stroke=0,guardClear=1e6,initialClear=1e6;
    int stableTicks[32]={},resting=0;
    double lateralPeak=0;
    void sliders(double t){
        double d=t-dwellStart;
        double a=0,u=0;
        // Insert over 120 ms, finishing 40 ms before closure. Hold until well after 45 degrees.
        if(d>=p.dwell-.16 && d<p.dwell+.32){
            double w=pi/.12;
            if(d<p.dwell-.04){
                double k=w*(d-p.dwell+.16);
                a=.5*(1-cos(k));u=.5*w*sin(k);
            }else if(d<p.dwell+.20)a=1;
            else{
                double k=w*(d-p.dwell-.20);
                a=.5*(1+cos(k));u=-.5*w*sin(k);
            }
        }
        pos[5]={a*stroke,0,0};pos[6]=pos[5]*(-1.);
        vel[5]={u*stroke,0,0};vel[6]=vel[5]*(-1.);
    }
    void landing(){
        Frame frame{cos(theta),sin(theta)};
        for(int i=0;i<p.n;i++){
            auto &a=b[i];
            if(a.out || a.x.z>20. || abs(a.x.y)>1.5){stableTicks[i]=0;continue;}
            V lo=frame.local(a.x-a.u*p.h),hi=frame.local(a.x+a.u*p.h);
            double radial2=max(lo.x*lo.x+lo.z*lo.z,hi.x*hi.x+hi.z*hi.z);
            bool flat=abs(a.u.y)>=cos(3*pi/180) && radial2<=(22.-p.r)*(22.-p.r)
                  && max(abs(lo.y),abs(hi.y))+p.r<=span*.5+.05
                  && min(lo.z,hi.z)-p.r>=seat-.05 && max(lo.z,hi.z)-p.r<=seat+.25;
            stableTicks[i]=flat?stableTicks[i]+1:0;
        }
    }
