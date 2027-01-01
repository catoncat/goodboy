// Learn a correction for an unexplained reading. Its support starts at the
// witness in the product order. It cannot harm any lexicographically earlier
// point. The choice of what changes *after* that corner is provisional.
static int gd_before(const uint32_t *a,const uint32_t *b,int arity) {
    for(int i=0;i<arity;i++)if(a[i]!=b[i])return a[i]<b[i];
    return 0;
}
static int gd_along(const GbFacts *f,int row,int axis) {
    const uint32_t *x=f->x[row];
    if(x[axis]+1>=f->dim[axis])return -1;
    for(int i=0;i<f->n;i++) {
        int match=1;
        for(int j=0;j<f->arity;j++)
            if(f->x[i][j]!=x[j]+(j==axis)) {match=0;break;}
        if(match)return i;
    }
    return -1;
}
static int gd_corner(const GbFacts *f,GbGuess *g) {
    int order[96],arg[4]={0};
    for(int i=0;i<f->n;i++) {
        int j=i;
        while(j && gd_before(f->x[i],f->x[order[j-1]],f->arity)) {
            order[j]=order[j-1];--j;
        }
        order[j]=i;
    }
    for(int j=0;j<f->arity;j++)arg[j]=gp_arg(g,j);
    int acc=gp_lit(g,f->y[order[0]]);
    for(int k=1;k<f->n;k++) {
        if(g->n>112)return 0;
        int row=order[k];
        const uint32_t *x=f->x[row];
        uint32_t change=f->y[row]-gp_eval(g,x);
        if(!change)continue;
        uint32_t more[4]={0};
        for(int j=0;j<f->arity;j++)if(x[j]) {
            int i=gd_along(f,row,j);
            more[j]=i<0?change:f->y[i]-gp_eval(g,f->x[i]);
        }
        int factor=gp_lit(g,change),z=gp_lit(g,0);
        for(int j=0;j<f->arity;j++)if(x[j]) {
            int atj=gp_lit(g,x[j]);
            if(more[j]==0) {
                int hit=gp_op(g,GP_EQ,arg[j],atj,0);
                factor=gp_op(g,GP_IF,hit,factor,z);
            } else {
                if(more[j]==change*2u || more[j]==change*4u) {
                    int u=x[j]==1?arg[j]:gp_op(g,GP_SUB,arg[j],gp_lit(g,x[j]-1u),0);
                    if(more[j]==change*4u)u=gp_op(g,GP_MUL,u,u,0);
                    factor=gp_op(g,GP_MUL,factor,u,0);
                    if(x[j]==1)continue;
                }
                int below=gp_op(g,GP_LT,arg[j],atj,0);
                factor=gp_op(g,GP_IF,below,z,factor);
            }
        }
        acc=gp_op(g,GP_ADD,acc,factor,0);
        if(acc<0)return 0;
    }
    return 1;
}
