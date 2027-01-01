// Read only. Call after mj_step while constraint forces and velocities still describe that step.
// Arrays are indexed by hardware zone; 0 is a contact between pills, never counted twice.
struct Exposure {
    static constexpr int zones=10, width=13, any=zones;
    struct Face {const double *normal; double sign, force; int zone;};
    vector<Face> prev[12];
    int streak[12]={};
    double *metrics;
    const int *labels;
    double* out(int zone){return metrics+width*zone;}
    Exposure(double *table,const int*lookup):metrics(table),labels(lookup){}
    void track(const mjModel *m,const mjData*d,int n,double t){
        double sum[12][zones+1]={};
        double op[12]={};
        double dt=m->opt.timestep;
        for(int p=0;p<n;p++)prev[p].clear();
        for(int j=0;j<d->ncon;j++){
            const auto &c=d->contact[j];
            int a=c.efc_address;
            if(a<0)continue;
            int p[2];for(int h:{0,1})p[h]=m->geom_bodyid[c.geom[h]]-(m->nbody-n);
            if(p[0]<0 && p[1]<0)continue;
            int g=c.geom[p[0]<0?0:1],z=labels[g];
            double wrench[6];mj_contactForce(m,d,j,wrench);
            double force=wrench[0]*1e-6;
            if(force<=0)continue;
            const double *v=d->efc_vel+a; // elliptic cone, six contact dimensions
            double approach=max(0.,-v[0]);
            double slide=max(0.,-wrench[1]*v[1]-wrench[2]*v[2])*1.e-6*dt;
            for(int k:{z,any}){
                double *r=out(k);
                if(force>r[0]){
                    r[0]=force;r[1]=t;r[2]=g;r[3]=max(p[0],p[1]);
                    r[4]=c.pos[0];r[5]=c.pos[1];r[6]=c.pos[2];
                }
                r[7]=max(r[7],approach);
                r[8]+=force*approach*dt; // N mm = mJ
                r[9]+=slide; // positive translational slip loss, excluding spin and rolling
                r[10]+=force*dt;
                r[11]=max(r[11],-c.dist);
            }
            for(int h:{0,1}){
                int i=p[h];if(i<0)continue;
                sum[i][z]+=force;sum[i][any]+=force;
                double s=h?1.:-1.;
                for(const Face &other:prev[i]){
                    if(s*other.sign*mju_dot3(c.frame,other.normal)>=-.5)continue;
                    double val=min(force,other.force);
                    op[i]=max(op[i],val);
                    double *q=out(zones+1);
                    if(val>q[0]){
                        q[0]=val;q[1]=t;q[2]=z;q[3]=other.zone;q[4]=i;
                        q[5]=c.pos[0];q[6]=c.pos[1];q[7]=c.pos[2];
                    }
                }
                prev[i].push_back({c.frame,s,force,z});
            }
        }
        for(int p=0;p<n;p++){
            for(int z=0;z<=zones;z++)out(z)[12]=max(out(z)[12],sum[p][z]);
            streak[p]=op[p]>=.5?streak[p]+1:0;
            double *q=out(zones+1);
            q[8]=max(q[8],streak[p]*dt*1000.);
            q[9]+=op[p]*dt;
        }
    }
};
