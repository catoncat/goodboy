// For each hypothesized scale, turn the observed steps into simultaneous
// constraints on an unknown expression. Fit the numerator and offset together.
// The proposal sees measured rows only. Failure to find a fit is harmless.
typedef struct { int64_t lo[5],hi[5]; } GdRange;
typedef struct {
    const GbFacts *f;
    uint32_t y[96],den;
    int fuel;
} GdFit;
static uint32_t gd_gcd(uint32_t a,uint32_t b) {
    while(b) {uint32_t r=a%b;a=b;b=r;}
    return a;
}
static int gd_intersect(GdFit *s,GdRange *r,int depth) {
    const GbFacts *f=s->f;
    while(1) {
        int changed=0;
        for(int i=f->n;i-->0;) {
            if(--s->fuel<0)return 0;
            int64_t a=r->lo[0],b=r->hi[0];
            for(int j=1;j<=f->arity;j++) {
                a+=r->lo[j]*f->x[i][j-1];
                b+=r->hi[j]*f->x[i][j-1];
            }
            int64_t low=(int64_t)s->y[i]*s->den, high=low+s->den-1;
            if(a>high || b<low)return 0;
            for(int j=0;j<=f->arity;j++) {
                int64_t t=j?f->x[i][j-1]:1;
                if(!t)continue;
                // b-low and high-a are nonnegative. Integer division thus
                // rounds both allowable deviations toward the feasible box.
                int64_t l=r->hi[j]-(b-low)/t, h=r->lo[j]+(high-a)/t;
                if(l>r->lo[j]) { r->lo[j]=l;changed=1; }
                if(h<r->hi[j]) { r->hi[j]=h;changed=1; }
                if(r->lo[j]>r->hi[j])return 0;
            }
        }
        if(!changed)break;
    }
    int axis=0;
    for(int j=1;j<=f->arity;j++)if(r->lo[j]!=r->hi[j] &&
       (!axis || r->hi[j]-r->lo[j]<r->hi[axis]-r->lo[axis]))axis=j;
    if(!axis)return 1;
    if(depth>=12)return 0;
    GdRange copy=*r;
    int64_t mid=(r->lo[axis]+r->hi[axis])/2;
    copy.hi[axis]=mid;
    if(gd_intersect(s,&copy,depth+1)) { *r=copy;return 1; }
    if(s->fuel<=0)return 0;
    r->lo[axis]=mid+1;
    return gd_intersect(s,r,depth+1);
}
static int gd_bands(const GbFacts *f,GbGuess *g) {
    GdFit fit={.f=f,.fuel=18000};
    uint32_t origin=f->y[0],unit=0;
    int down=0,up=0;
    for(int i=1;i<f->n;i++) {
        uint32_t y=f->y[i];
        down|=y<origin;up|=y>origin;
        unit=gd_gcd(unit,y<origin?origin-y:y-origin);
    }
    if(!unit) { gp_lit(g,origin);return 1; }
    if(down && up)return 0;
    uint32_t largest=0;
    for(int i=0;i<f->n;i++) {
        uint32_t v=(down?origin-f->y[i]:f->y[i]-origin)/unit;
        if(v>1000000u)return 0;
        if(v>largest)largest=v;
        fit.y[i]=v;
    }
    for(uint32_t d=1;d<=128 && fit.fuel>0;d++) {
        GdRange r={{0},{0}};
        r.hi[0]=d-1u;
        for(int j=0;j<f->arity;j++)if(f->dim[j]>1)r.hi[j+1]=(largest+1u)*d-1u;
        fit.den=d;
        if(!gd_intersect(&fit,&r,0))continue;
        int result=-1;
        for(int j=0;j<f->arity;j++) {
            uint32_t a=(uint32_t)r.lo[j+1];
            if(!a)continue;
            int term=gp_arg(g,j);
            if(a!=1)term=gp_op(g,GP_MUL,term,gp_lit(g,a),0);
            result=result<0?term:gp_op(g,GP_ADD,result,term,0);
        }
        if(result<0)return 0;
        if(r.lo[0])result=gp_op(g,GP_ADD,result,gp_lit(g,(uint32_t)r.lo[0]),0);
        if(d!=1)result=gp_op(g,GP_DIV,result,gp_lit(g,d),0);
        if(unit!=1)result=gp_op(g,GP_MUL,result,gp_lit(g,unit),0);
        if(origin || down)gp_op(g,down?GP_SUB:GP_ADD,gp_lit(g,origin),result,0);
        return 1;
    }
    return 0;
}
