#ifndef gpe_included
#define gpe_included
/* Include after contract.h. Each feature is both a column and a recipe. */
typedef struct {
    const GbFacts *f;
    GbGuess p, best;
    int score, id[16], rows[96];
    uint32_t v[16][96];
} gpe_ctx;

static int gpe_bits(uint32_t x) {
    int b=0;
    while(x){x>>=1; ++b;}
    return b;
}
static int gpe_price(uint32_t x) {
    return gpe_bits(x < 0u-x ? x : 0u-x);
}
static int gpe_copy(const GbGuess *p,int i,GbGuess *d,int *map,int *cost) {
    if(map[i]>=0) return map[i];
    GbNode t=p->node[i];
    if(t.op>=GP_ADD) {
        t.a=gpe_copy(p,t.a,d,map,cost);
        t.b=gpe_copy(p,t.b,d,map,cost);
        if(t.op==GP_IF) t.c=gpe_copy(p,t.c,d,map,cost);
        else if(t.op==GP_ADD || t.op==GP_MUL || (t.op>=GP_AND && t.op<=GP_XOR) || t.op==GP_EQ) {
            if(t.a>t.b){int k=t.a;t.a=t.b;t.b=k;}
        }
    }
    for(int j=0;j<d->n;j++) {
        GbNode u=d->node[j];
        if(t.op==u.op && t.a==u.a && t.b==u.b && t.c==u.c && t.imm==u.imm) return map[i]=j;
    }
    *cost+=t.op==GP_LIT ? 4+gpe_price(t.imm) : t.op==GP_IF ? 11 : 5;
    return map[i]=gp_put(d,t);
}
static void gpe_take(gpe_ctx *s,int root) {
    if(root<0)return;
    int map[160],cost=0;
    for(int i=0;i<s->p.n;i++)map[i]=-1;
    GbGuess d;
    d.n=0;
    gpe_copy(&s->p,root,&d,map,&cost);
    if(cost<s->score) {
        s->score=cost;
        s->best.n=d.n;
        memcpy(s->best.node,d.node,sizeof(GbNode)*d.n);
    }
}
static int gpe_op(gpe_ctx *s,int op,int a,int b) {
    return gp_op(&s->p,op,a,b,0);
}
static int gpe_const(gpe_ctx *s,int op,int a,uint32_t k) {
    return gpe_op(s,op,a,gp_lit(&s->p,k));
}
static int gpe_linear(gpe_ctx *s,int m,const uint32_t *a,uint32_t c) {
    int z=-1;
    for(int neg=0;neg<2;neg++) for(int j=0;j<m;j++) {
        if(!a[j] || (a[j]>0x7fffffffu)!=neg)continue;
        uint32_t w=neg?0u-a[j]:a[j];
        int u=s->id[j];
        if(w!=1)u=gpe_const(s,GP_MUL,u,w);
        if(neg && z<0){z=gp_lit(&s->p,c);c=0;}
        z=z<0?u:gpe_op(s,neg?GP_SUB:GP_ADD,z,u);
    }
    if(z<0)return gp_lit(&s->p,c);
    if(!c)return z;
    return c>0x7fffffffu?gpe_const(s,GP_SUB,z,0u-c):gpe_const(s,GP_ADD,z,c);
}
/* Eliminate the intercept by differencing. Pivot on the least power of
   two dividing any remaining coefficient, so every elimination is exact
   even when none of the observed steps is odd. */
static int gpe_solve(gpe_ctx *s,const int *r,int n,int m) {
    const uint32_t *y=s->f->y;
    uint32_t a[95][17],w[16]={0},base=y[r[0]];
    int col[16],rank=0;
    for(int i=1;i<n;i++) {
        for(int j=0;j<m;j++)a[i-1][j]=s->v[j][r[i]]-s->v[j][r[0]];
        a[i-1][m]=y[r[i]]-base;
    }
    for(;rank<m && rank<n-1;rank++) {
        int u=-1,v=-1;
        uint32_t low=0;
        for(int i=rank;i<n-1 && low!=1;i++)for(int j=0;j<m;j++) {
            uint32_t x=a[i][j],b=x&(0u-x);
            if(b && (!low || b<low)){low=b;u=i;v=j;if(b==1)break;}
        }
        if(!low)break;
        col[rank]=v;
        for(int j=0;j<=m;j++){uint32_t t=a[rank][j];a[rank][j]=a[u][j];a[u][j]=t;}
        if(a[rank][m]&(low-1))return -1;
        uint32_t odd=a[rank][v]/low, inv=1;
        for(int k=0;k<5;k++)inv*=2u-odd*inv;
        for(int j=0;j<=m;j++)a[rank][j]*=inv;
        for(int i=rank+1;i<n-1;i++)if(a[i][v]){
            uint32_t k=a[i][v]/low;
            for(int j=0;j<=m;j++)a[i][j]-=k*a[rank][j];
        }
    }
    for(int i=rank;i<n-1;i++)if(a[i][m])return -1;
    while(rank) {
        int i=--rank,j=col[i];
        uint32_t t=a[i][m],d=a[i][j];
        for(int k=0;k<m;k++)t-=w[k]*a[i][k];
        uint32_t x=t/d,mask=UINT32_MAX/d;
        w[j]=x>mask/2 ? x|~mask : x;
        base-=s->v[j][r[0]]*w[j];
    }
    return gpe_linear(s,m,w,base);
}
static int gpe_fit(gpe_ctx *s,const int *r,int n,int m) {
    if(n>m+6 && m<=5) {
        int mark=s->p.n;
        if(gpe_solve(s,r,m+3,m)<0)return -1;
        s->p.n=mark;
    }
    return gpe_solve(s,r,n,m);
}
static void gpe_try(gpe_ctx *s,int m) {
    int mark=s->p.n;
    gpe_take(s,gpe_fit(s,s->rows,s->f->n,m));
    s->p.n=mark;
}
static void gpe_split(gpe_ctx *s,int pred,const uint32_t *v,uint32_t k,int eq) {
    int mark=s->p.n,r[96],l=0,h=s->f->n;
    for(int i=0;i<s->f->n;i++) {
        if(eq?v[i]==k:v[i]<k)r[l++]=i;
        else r[--h]=i;
    }
    if(!l || l==s->f->n)return;
    int a=gpe_fit(s,r,l,s->f->arity);
    if(a>=0) {
        int b=gpe_fit(s,r+l,s->f->n-l,s->f->arity);
        if(b>=0)gpe_take(s,gp_op(&s->p,GP_IF,pred,a,b));
    }
    s->p.n=mark;
}
/* Reuse a derived quantity as a regressor, a transform input, or a guard.
   Bounds describe the domain, not just the observations. */
static void gpe_column(gpe_ctx *s,int z,const uint32_t *v) {
    int m=s->f->arity;
    s->id[m]=z;
    memcpy(s->v[m],v,sizeof(*v)*s->f->n);
    gpe_try(s,m+1);
}
static void gpe_cuts(gpe_ctx *s,int z,const uint32_t *v,int equality) {
    int n=s->f->n,mark=s->p.n;
    uint32_t sorted[96];
    int len=0;
    for(int i=0;i<n;i++) {
        int p=0;
        while(p<len && sorted[p]<v[i])p++;
        if(p<len && sorted[p]==v[i])continue;
        for(int j=len;j>p;j--)sorted[j]=sorted[j-1];
        sorted[p]=v[i];len++;
    }
    for(int i=1;i<len;i++) {
        uint32_t k=sorted[i-1]+1+(sorted[i]-sorted[i-1]-1)/2;
        gpe_split(s,gpe_const(s,GP_LT,z,k),v,k,0);
        s->p.n=mark;
        if(equality && i+1<len) {
            gpe_split(s,gpe_const(s,GP_EQ,z,sorted[i]),v,sorted[i],1);
            s->p.n=mark;
        }
    }
}
/* Piecewise constants need only their change points. Disallow more than
   four runs even if the observed projection is injective. */
static void gpe_runs(gpe_ctx *s,int z,const uint32_t *v) {
    int r[96],n=s->f->n,h=0,mark=s->p.n;
    const uint32_t *y=s->f->y;
    for(int i=0;i<n;i++) {
        int j=i;
        while(j && v[r[j-1]]>v[i]){r[j]=r[j-1];--j;}
        r[j]=i;
    }
    uint32_t cut[3],val[4];
    val[0]=y[r[0]];
    for(int i=1;i<n;i++)if(y[r[i]]!=val[h]){
        if(h==3 || v[r[i]]==v[r[i-1]])return;
        cut[h]=v[r[i-1]]+1+(v[r[i]]-v[r[i-1]]-1)/2;
        val[++h]=y[r[i]];
    }
    if(h<2)return;
    int u=gp_lit(&s->p,val[h]);
    while(h>0){
        --h;
        int pred=gpe_const(s,GP_LT,z,cut[h]);
        u=gp_op(&s->p,GP_IF,pred,gp_lit(&s->p,val[h]),u);
    }
    gpe_take(s,u);s->p.n=mark;
}
static void gpe_transforms(gpe_ctx *s,int z,const uint32_t *v,uint32_t bound,int raw) {
    const GbFacts *f=s->f;
    int n=f->n,mark=s->p.n;
    uint32_t t[96],andmask=0,ormask=UINT32_MAX,high=0;
    for(int i=0;i<n;i++){
        andmask|=f->y[i];ormask&=f->y[i];
        if(f->y[i]>high)high=f->y[i];
    }
    for(int op=GP_AND;op<=GP_XOR;op++) {
        uint32_t w=op==GP_AND?andmask:op==GP_OR?ormask:v[0]^f->y[0];
        int i=0;
        for(;i<n;i++)if((op==GP_AND?(v[i]&w):op==GP_OR?(v[i]|w):(v[i]^w))!=f->y[i])break;
        if(i==n)gpe_take(s,gpe_const(s,op,z,w));
        s->p.n=mark;
    }
    uint32_t lim=raw?32:10;
    for(uint32_t d=2;d<bound && d<=lim;d++) {
        for(int i=0;i<n;i++)t[i]=v[i]%d;
        int q=gpe_const(s,GP_MOD,z,d);
        gpe_column(s,q,t);
        if(d==2 || (raw && d<=4))gpe_cuts(s,q,t,1);
        s->p.n=mark;
        for(int i=0;i<n;i++)t[i]=v[i]/d;
        gpe_column(s,gpe_const(s,GP_DIV,z,d),t);
        s->p.n=mark;
        if(raw && (d&(d+1)) && (d&(d-1))) {
            for(int i=0;i<n;i++)t[i]=v[i]&d;
            gpe_column(s,gpe_const(s,GP_AND,z,d),t);
            s->p.n=mark;
        }
    }
    /* The first label fixes the phase for each period and stride. */
    if(high && high<4096)for(uint32_t p=high+1;p<=high+8;p++) {
        for(uint32_t w=1;w<p && w<=16;w++) {
            uint32_t b=(f->y[0]+p-(w*v[0])%p)%p;
            int i=1;
            for(;i<n;i++)if((w*v[i]+b)%p!=f->y[i])break;
            if(i==n) {
                int u=w==1?z:gpe_const(s,GP_MUL,z,w);
                if(b)u=gpe_const(s,GP_ADD,u,b);
                gpe_take(s,gpe_const(s,GP_MOD,u,p));
                s->p.n=mark;
            }
        }
    }
}
/* Common period, independent weights. x and floor(x/d) also span x%d. */
static void gpe_digits(gpe_ctx *s) {
    int n=s->f->n,m=s->f->arity;
    uint32_t t[96],high=0;
    for(int i=0;i<n;i++)if(s->f->y[i]>high)high=s->f->y[i];
    for(uint32_t d=2;d<=16;d++) {
        int count=m;
        s->p.n=m;
        for(int j=0;j<m;j++)if(d<s->f->dim[j]) {
            s->id[count]=gpe_const(s,GP_DIV,j,d);
            for(int i=0;i<n;i++)s->v[count][i]=s->v[j][i]/d;
            count++;
        }
        if(count>m+1)gpe_try(s,count);
    }
    for(int j=0;j<m;j++) {
        for(uint32_t h=1;(1u<<h)<s->f->dim[j];h++) {
            s->p.n=m;
            int z=gpe_const(s,GP_SHR,j,h);
            for(int i=0;i<n;i++)t[i]=s->v[j][i]^(s->v[j][i]>>h);
            gpe_column(s,gpe_op(s,GP_XOR,j,z),t);
        }
        if(!high || high>=256)continue;
        for(int k=j+1;k<m;k++)for(uint32_t p=high+1;p<=high+6;p++) {
            for(uint32_t a=1;a<p && a<=10;a++)for(uint32_t b=1;b<p && b<=10;b++) {
                uint32_t c=(s->f->y[0]+p-(a*s->v[j][0]+b*s->v[k][0])%p)%p;
                int i=1;
                for(;i<n;i++)if((a*s->v[j][i]+b*s->v[k][i]+c)%p!=s->f->y[i])break;
                if(i==n) {
                    s->p.n=m;
                    uint32_t w[4]={0};w[j]=a;w[k]=b;
                    int z=gpe_linear(s,m,w,c);
                    gpe_take(s,gpe_const(s,GP_MOD,z,p));
                }
            }
        }
    }
}
static void gpe_search(gpe_ctx *s) {
    const GbFacts *f=s->f;
    int m=f->arity,n=f->n;
    for(int i=0;i<n;i++)s->rows[i]=i;
    for(int j=0;j<m;j++) {
        s->id[j]=gp_arg(&s->p,j);
        for(int i=0;i<n;i++)s->v[j][i]=f->x[i][j];
    }
    gpe_try(s,m);
    if(s->score<=10 || (n>=12 && s->score<=12+20*m))return;
    uint32_t t[96];
    for(int j=0;j<m;j++)if(f->dim[j]>1) {
        s->p.n=m;
        gpe_transforms(s,j,s->v[j],f->dim[j],1);
        gpe_cuts(s,j,s->v[j],1);
        gpe_runs(s,j,s->v[j]);
        for(int k=j;k<m;k++)if(f->dim[k]>1) {
            for(int op=GP_ADD;op<=GP_XOR;op++) {
                if(op==GP_SUB || (j==k && op!=GP_MUL))continue;
                s->p.n=m;
                int z=gpe_op(s,op,j,k);
                for(int i=0;i<n;i++) {
                    uint32_t x=s->v[j][i],y=s->v[k][i];
                    t[i]=op==GP_ADD?x+y:op==GP_MUL?x*y:op==GP_AND?x&y:op==GP_OR?x|y:x^y;
                }
                if(op!=GP_ADD)gpe_column(s,z,t);
                if(op==GP_ADD || op==GP_XOR || op==GP_MUL)
                    gpe_transforms(s,z,t,op==GP_MUL?f->dim[j]*f->dim[k]:f->dim[j]+f->dim[k],0);
                if(op==GP_ADD)gpe_cuts(s,z,t,0);
            }
            if(j==k)continue;
            for(int op=GP_EQ;op<=GP_LT;op++) {
                s->p.n=m;
                int z=gpe_op(s,op,j,k);
                for(int i=0;i<n;i++)t[i]=op==GP_LT?s->v[j][i]<s->v[k][i]:s->v[j][i]==s->v[k][i];
                gpe_split(s,z,t,1,1);
                gpe_column(s,z,t);
            }
        }
    }
    s->p.n=m;
    gpe_digits(s);
    s->p.n=m;
    int count=m;
    for(int j=0;j<m;j++)for(int k=j;k<m;k++){
        s->id[count]=gpe_op(s,GP_MUL,j,k);
        for(int i=0;i<n;i++)s->v[count][i]=s->v[j][i]*s->v[k][i];
        ++count;
    }
    gpe_try(s,count);
}
static int gp_e(const GbFacts *f,GbGuess *g) {
    gpe_ctx s;
    s.f=f;s.p.n=0;s.best.n=0;s.score=1000000;
    gpe_search(&s);
    g->n=s.best.n;
    memcpy(g->node,s.best.node,sizeof(GbNode)*g->n);
    return g->n!=0;
}
#endif
