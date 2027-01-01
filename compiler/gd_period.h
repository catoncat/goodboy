// A recurrence can be hidden in the *error* of a coordinate, even when
// the output never repeats. Compare predictions after subtracting each
// coordinate in turn. Every wrap must be a multiple of the same period.
static int gd_period(const GbFacts *f,GbGuess *g) {
    int best=161;
    for(int base=-1;base<f->arity;base++) {
        int64_t v[96],slope[4]={0},lo=INT64_MAX,hi=0;
        int axes=0;
        for(int i=0;i<f->n;i++) {
            v[i]=(int64_t)f->y[i]-(base<0?0u:f->x[i][base]);
            if(v[i]<lo)lo=v[i];
            if(v[i]>hi)hi=v[i];
            uint32_t sum=0;int col=0;
            for(int j=0;j<f->arity;j++) {
                sum+=f->x[i][j];
                if(f->x[i][j])col=j;
            }
            if(sum==1) {slope[col]=v[i]-v[0];axes|=1<<col;}
        }
        if(!axes || hi-lo>65535 || hi==lo)continue;
        uint32_t divisor=0;
        for(int i=0;i<f->n;i++) {
            int64_t error=v[i]-v[0];
            for(int j=0;j<f->arity;j++)error-=slope[j]*f->x[i][j];
            if(error<0)error=-error;
            if(error>UINT32_MAX) {divisor=0;break;}
            divisor=gd_gcd(divisor,(uint32_t)error);
        }
        if(divisor<=(uint32_t)(hi-lo))continue;
        uint32_t m=(uint32_t)(hi-lo)+1;
        while(m<=65536u && divisor%m)m++;
        if(m>65536u)continue;
        GbGuess q={0};
        int id=v[0]==lo?-1:gp_lit(&q,(uint32_t)(v[0]-lo));
        for(int j=0;j<f->arity;j++) {
            uint32_t weight=(uint32_t)((slope[j]%m+m)%m);
            if(!weight)continue;
            int term=gp_arg(&q,j);
            if(weight>1)term=gp_op(&q,GP_MUL,term,gp_lit(&q,weight),0);
            id=id<0?term:gp_op(&q,GP_ADD,id,term,0);
        }
        if(id<0)continue;
        id=gp_op(&q,GP_MOD,id,gp_lit(&q,m),0);
        if(lo)id=gp_op(&q,GP_ADD,id,gp_lit(&q,(uint32_t)lo),0);
        if(base>=0)gp_op(&q,GP_ADD,gp_arg(&q,base),id,0);
        if(q.n<best) { best=q.n;*g=q; }
    }
    return best<161;
}
