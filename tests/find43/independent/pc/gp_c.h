#ifndef gpc_included
#define gpc_included
/* Observation columns. Negative operands encode small literal parameters. */
typedef uint32_t gpc_u;
typedef struct { int op,a,b,c,cost; gpc_u v[96]; } gpc_col;
typedef struct {
    const GbFacts *f;
    int count, hash[4096],ng,gate[384];
    unsigned char seen[1536];
    gpc_col *col;
} gpc_bank;
typedef struct { int n, r[96]; } gpc_rows;
typedef struct {
    int n, id[6], cost, bit;
    gpc_u k[6], base;
} gpc_fit;

static gpc_u gpc_eval(int op,gpc_u x,gpc_u y,gpc_u z) {
    switch(op){
    case GP_ADD:return x+y; case GP_SUB:return x-y; case GP_MUL:return x*y;
    case GP_AND:return x&y; case GP_OR:return x|y; case GP_XOR:return x^y;
    case GP_SHL:return x<<y; case GP_SHR:return x>>y;
    case GP_DIV:return x/y; case GP_MOD:return x%y;
    case GP_LT:return x<y; case GP_EQ:return x==y; default:return x?y:z;
    }
}
static gpc_u gpc_val(gpc_bank *s,int id,int r) {
    return id<0?(gpc_u)(-1-id):s->col[id].v[r];
}
static int gpc_lookup(gpc_bank *s,const gpc_u *v) {
    gpc_u h=17;
    int n=s->f->n;
    for(int i=0;i<n && i<8;i++) h=(h^v[i])*16777619u;
    h=(h^v[n-1])*16777619u;
    int t=(h^(h>>16))&4095;
    while(s->hash[t] && memcmp(s->col[s->hash[t]-1].v,v,s->f->n*sizeof(*v)))
        t=(t+1)&4095;
    return t;
}
static int gpc_add(gpc_bank *s,int op,int a,int b,int c) {
    if(s->count>=1536)return 0;
    gpc_col *p=s->col+s->count;
    p->op=op;p->a=a;p->b=b;p->c=c;
    p->cost=op==GP_ARG?1:1+(a<0?1:s->col[a].cost)+(b<0?1:s->col[b].cost)
        +(op==GP_IF?s->col[c].cost:0);
    for(int i=0;i<s->f->n;i++)p->v[i]=op==GP_ARG?s->f->x[i][a]:
        gpc_eval(op,gpc_val(s,a,i),gpc_val(s,b,i),op==GP_IF?gpc_val(s,c,i):0);
    int t=gpc_lookup(s,p->v);
    if(op!=GP_ARG && s->hash[t])return s->hash[t]-1;
    s->hash[t]=++s->count;
    return s->count-1;
}
static int gpc_node(GbGuess *g,int op,int a,int b,int c,gpc_u u) {
    for(int i=0;i<g->n;i++){
        GbNode p=g->node[i];
        if(p.op==op && p.a==a && p.b==b && p.c==c && p.imm==u)return i;
    }
    if(op==GP_ARG)return gp_arg(g,(int)u);
    if(op==GP_LIT)return gp_lit(g,u);
    return gp_op(g,op,a,b,c);
}
static int gpc_lit(GbGuess *g,gpc_u u){return gpc_node(g,GP_LIT,0,0,0,u);}
static int gpc_emit(gpc_bank *s,GbGuess *g,int id){
    if(id<0)return gpc_lit(g,(gpc_u)(-1-id));
    gpc_col *p=s->col+id;
    if(p->op==GP_ARG)return gpc_node(g,GP_ARG,0,0,0,(gpc_u)p->a);
    int a=gpc_emit(s,g,p->a);
    int b=gpc_emit(s,g,p->b);
    int c=p->op==GP_IF?gpc_emit(s,g,p->c):0;
    return gpc_node(g,p->op,a,b,c,0);
}
static int gpc_render(gpc_bank *s,GbGuess *g,gpc_fit *p) {
    int a=-1;
    for(int i=0;i<p->n;i++){
        int b=gpc_emit(s,g,p->id[i]);
        int neg=p->k[i]==UINT32_MAX && a>=0;
        if(!neg && p->k[i]!=1){
            int k=gpc_lit(g,p->k[i]);
            b=gpc_node(g,GP_MUL,b,k,0,0);
        }
        a=a<0?b:gpc_node(g,neg?GP_SUB:p->bit?p->bit:GP_ADD,a,b,0,0);
    }
    if(a<0)return gpc_lit(g,p->base);
    if(!p->base)return a;
    int b=gpc_lit(g,p->base);
    return gpc_node(g,p->bit?p->bit:GP_ADD,a,b,0,0);
}
static int gpc_zeros(gpc_u v){
    int n=0;
    if(!v)return 32;
    while(!(v&1)){v>>=1;n++;}
    return n;
}
static gpc_u gpc_inverse(gpc_u v){
    gpc_u u=v;
    for(int i=0;i<4;i++)u*=2u-v*u;
    return u;
}
/* Eliminate the intercept by differences. Pivot on the least even entry:
   its power of two divides the entire remaining submatrix. */
static void gpc_fit_rows(gpc_bank *s,const gpc_rows *q,int m,const int *ids,gpc_fit *best){
    gpc_u d[96][7],k[6]={0};
    int id[6],r=q->r[0],n=q->n-1;
    for(int j=0;j<m;j++)id[j]=ids[j];
    for(int i=0;i<n;i++){
        int z=q->r[i+1];
        for(int j=0;j<m;j++){
            gpc_u *v=s->col[id[j]].v;
            d[i][j]=v[z]-v[r];
        }
        d[i][m]=s->f->y[z]-s->f->y[r];
    }
    int rank=0;
    while(rank<m && rank<n){
        int h=rank,l=rank,p=32;
        for(int i=rank;i<n && p;i++)for(int j=rank;j<m;j++){
            int t=gpc_zeros(d[i][j]);
            if(t<p){h=i;l=j;p=t;if(!t)break;}
        }
        if(p==32)break;
        int u=id[l];id[l]=id[rank];id[rank]=u;
        if(l!=rank)for(int i=0;i<n;i++){
            gpc_u t=d[i][l];d[i][l]=d[i][rank];d[i][rank]=t;
        }
        gpc_u inv=gpc_inverse(d[h][rank]>>p);
        for(int j=rank;j<=m;j++){
            gpc_u t=d[h][j];d[h][j]=d[rank][j];d[rank][j]=t*inv;
        }
        if(d[rank][m]&((1u<<p)-1))return;
        for(int i=rank+1;i<n;i++){
            gpc_u a=d[i][rank]>>p;
            if(a)for(int j=rank+1;j<=m;j++)d[i][j]-=a*d[rank][j];
        }
        rank++;
    }
    for(int i=rank;i<n;i++)if(d[i][m])return;
    gpc_fit fit={0};
    fit.base=s->f->y[r];
    for(int i=rank-1;i>=0;i--){
        gpc_u a=d[i][m];
        for(int j=i+1;j<rank;j++)a-=k[j]*d[i][j];
        int p=gpc_zeros(d[i][i]);
        k[i]=a>>p;
        if(p && (a>>31))k[i]|=UINT32_MAX<<(32-p);
        if(!k[i])continue;
        gpc_col *v=s->col+id[i];
        fit.id[fit.n]=id[i];fit.k[fit.n++]=k[i];
        fit.base-=k[i]*v->v[r];
        fit.cost+=v->cost+1+(k[i]==1?0:k[i]==UINT32_MAX?1:2);
    }
    fit.cost=fit.n?fit.cost-1+(fit.base?2:0):1;
    if(fit.cost<best->cost)*best=fit;
}
/* Reject impossible models on a prefix. A successful prefix is never
   sufficient evidence, including when its columns are dependent. */
static void gpc_solve(gpc_bank *s,const gpc_rows *q,int m,const int *ids,gpc_fit *best){
    if(q->n>12){
        gpc_rows head;
        head.n=m+3;
        memcpy(head.r,q->r,head.n*sizeof(int));
        gpc_fit probe={.cost=100};
        gpc_fit_rows(s,&head,m,ids,&probe);
        if(probe.cost==100)return;
    }
    gpc_fit_rows(s,q,m,ids,best);
}
static void gpc_build(gpc_bank *s){
    int m=s->f->arity;
    for(int a=0;a<m;a++)gpc_add(s,GP_ARG,a,0,0);
    for(int a=0;a<m;a++)for(int b=0;b<m;b++){
        if(a<=b)gpc_add(s,GP_MUL,a,b,0);
        if(a==b)continue;
        if(a<b){
            gpc_add(s,GP_ADD,a,b,0);gpc_add(s,GP_XOR,a,b,0);
            gpc_add(s,GP_AND,a,b,0);gpc_add(s,GP_OR,a,b,0);
            gpc_add(s,GP_EQ,a,b,0);
        }
        gpc_add(s,GP_SUB,a,b,0);
        int less=gpc_add(s,GP_LT,a,b,0);
        gpc_add(s,GP_IF,less,a,b);gpc_add(s,GP_IF,less,b,a);
    }
    for(int a=0;a<m;a++){
        int d=(int)s->f->dim[a];
        for(int k=2;k<d && k<=32;k++){
            gpc_add(s,GP_MOD,a,-1-k,0);gpc_add(s,GP_DIV,a,-1-k,0);
        }
        for(int k=1;k<d;k*=2){
            gpc_add(s,GP_AND,a,-1-k,0);gpc_add(s,GP_AND,a,-k,0);
            gpc_add(s,GP_XOR,a,-1-k,0);
        }
        for(int k=1;k<=16;k++){
            gpc_add(s,GP_MUL,a,-1-k,0);
            if(k<d)gpc_add(s,GP_XOR,a,-1-k,0);
        }
    }
}
static void gpc_pairs(gpc_bank *s,gpc_fit *best){
    gpc_u v[96];
    for(int i=0;i<s->count;i++){
        gpc_col *a=s->col+i;
        if(a->cost+2>=best->cost)continue;
        for(int j=0;j<3;j++){
            for(int r=0;r<s->f->n;r++){
                gpc_u x=a->v[r],y=s->f->y[r];
                v[r]=j==0?y-x:j==1?x-y:y^x;
            }
            int b=s->hash[gpc_lookup(s,v)]-1;
            if(b<0)continue;
            int cost=a->cost+1+s->col[b].cost;
            if(cost<best->cost)*best=(gpc_fit){2,{i,b},cost,j==2?GP_XOR:GP_ADD,
                {1,j==1?UINT32_MAX:1},0};
        }
    }
}
/* Predicates are also ordinary 0/1 columns. A common slope with an
   offset jump can therefore compete directly with a two-leaf model. */
static void gpc_gate(gpc_bank *s,int op,int a,int b){
    if(s->ng>=384 || s->count>=1536)return;
    int id=gpc_add(s,op,a,b,0);
    if(s->seen[id])return;
    s->seen[id]=1;
    gpc_u *v=s->col[id].v;
    for(int i=1;i<s->f->n;i++)if(v[i]!=v[0]){
        s->gate[s->ng++]=id;break;
    }
}
static void gpc_features(gpc_bank *s){
    const GbFacts *f=s->f;
    int m=f->arity;
    for(int a=0;a<m;a++)for(int b=a+1;b<m;b++){
        gpc_gate(s,GP_LT,a,b);gpc_gate(s,GP_LT,b,a);gpc_gate(s,GP_EQ,a,b);
    }
    unsigned char done[4][4096]={{0}};
    for(int r=0;r<f->n;r++)for(int a=0;a<m;a++){
        int k=(int)f->x[r][a];
        if(done[a][k])continue;
        done[a][k]=1;
        if(k)gpc_gate(s,GP_LT,a,-k-1);
        gpc_gate(s,GP_EQ,a,-k-1);
    }
    for(int k=2;k<=8;k++)for(int a=0;a<m;a++)if((int)f->dim[a]>k){
        int u=gpc_add(s,GP_MOD,a,-1-k,0);
        for(int j=0;j<k;j++)gpc_gate(s,GP_EQ,u,-1-j);
    }
    for(int a=0;a<m;a++){
        for(int k=1;(1u<<k)<f->dim[a];k++){
            int z=gpc_add(s,GP_SHR,a,-1-k,0);
            gpc_add(s,GP_XOR,a,z,0);
            gpc_gate(s,GP_EQ,gpc_add(s,GP_AND,a,-1-(1<<k),0),-1);
        }
        for(int b=a+1;b<m;b++){
            int lo=gpc_add(s,GP_LT,a,b,0);
            int ab=gpc_add(s,GP_SUB,a,b,0),ba=gpc_add(s,GP_SUB,b,a,0);
            gpc_add(s,GP_IF,lo,ba,ab);
        }
    }
    /* Put a small quotient or remainder outside a binary expression. */
    for(int k=2;k<=16;k++)for(int a=0;a<m;a++)for(int b=a;b<m;b++){
        int z=gpc_add(s,GP_ADD,a,b,0);
        gpc_add(s,GP_MOD,z,-k-1,0);gpc_add(s,GP_DIV,z,-k-1,0);
        z=gpc_add(s,GP_MUL,a,b,0);
        gpc_add(s,GP_MOD,z,-k-1,0);
    }
}
static gpc_fit gpc_leaf(gpc_bank *s,const gpc_rows *q){
    int ids[]={0,1,2,3};
    gpc_fit fit={.cost=100};
    for(int i=0;i<s->f->arity && fit.cost>1;i++)gpc_solve(s,q,1,&i,&fit);
    if(fit.cost>3)gpc_solve(s,q,s->f->arity,ids,&fit);
    return fit;
}
typedef struct {int pred,cost;gpc_fit side[2];}gpc_fork;
static void gpc_cut(gpc_bank *s,const gpc_rows *q,int id,gpc_rows part[2]){
    part[0].n=part[1].n=0;
    for(int i=0;i<q->n;i++){
        int r=q->r[i];
        gpc_rows *a=part+(s->col[id].v[r]!=0);
        a->r[a->n++]=r;
    }
}
static gpc_fork gpc_branch(gpc_bank *s,const gpc_rows *q,int limit,int *peel,int *side){
    gpc_fork best={.pred=-1,.cost=limit};
    int score=-100;
    for(int i=0;i<s->ng;i++){
        int id=s->gate[i],w=s->col[id].cost+1;
        if(w+2>=best.cost)continue;
        gpc_rows part[2];
        gpc_cut(s,q,id,part);
        if(!part[0].n || !part[1].n)continue;
        gpc_fit x=gpc_leaf(s,part),y=gpc_leaf(s,part+1);
        if(w+x.cost+y.cost<best.cost)best=(gpc_fork){id,w+x.cost+y.cost,{x,y}};
        if(peel && (x.cost==100)!=(y.cost==100)){
            int b=x.cost==100;
            int merit=3*part[b].n-(b?y.cost:x.cost)-w;
            if(merit>score){*peel=id;*side=b;score=merit;}
        }
    }
    return best;
}
static int gpc_fork_emit(gpc_bank *s,GbGuess *g,gpc_fork *b){
    int cond=gpc_emit(s,g,b->pred);
    int yes=gpc_render(s,g,b->side+1);
    int no=gpc_render(s,g,b->side);
    return gpc_node(g,GP_IF,cond,yes,no,0);
}
/* y=(k*x+b)%d. The first point determines b for every trial (d,k). */
static int gpc_cycle(gpc_bank *s,GbGuess *g,int limit){
    const GbFacts *f=s->f;
    gpc_u hi=0;
    for(int i=0;i<f->n;i++)if(f->y[i]>hi)hi=f->y[i];
    if(hi>=128 || hi<1)return 0;
    int axis=-1;
    gpc_u scale=0,bias=0,mod=0;
    for(gpc_u d=hi+1;d<=128 && d<=hi+24;d++)for(int a=0;a<f->arity;a++){
        for(gpc_u k=1;k<d;k++){
            gpc_u b=(f->y[0]+d-(k*f->x[0][a])%d)%d;
            int cost=3+2*(k!=1)+2*(b!=0);
            if(cost>=limit)continue;
            int i=1;
            while(i<f->n && (k*f->x[i][a]+b)%d==f->y[i])i++;
            if(i==f->n){axis=a;scale=k;bias=b;mod=d;limit=cost;}
        }
    }
    if(axis<0)return 0;
    int e=gpc_emit(s,g,axis);
    if(scale!=1)e=gpc_node(g,GP_MUL,e,gpc_lit(g,scale),0,0);
    if(bias)e=gpc_node(g,GP_ADD,e,gpc_lit(g,bias),0,0);
    gpc_node(g,GP_MOD,e,gpc_lit(g,mod),0,0);
    return 1;
}
static int gpc_search(const GbFacts *f,GbGuess *g,gpc_col *cols){
    gpc_bank s;
    s.col=cols;s.f=f;s.count=0;s.ng=0;memset(s.seen,0,sizeof(s.seen));memset(s.hash,0,sizeof(s.hash));
    gpc_rows q={0};
    for(int i=0;i<f->n;i++)q.r[q.n++]=i;
    int ids[6]={0,1,2,3};
    gpc_build(&s);gpc_features(&s);
    gpc_fit best={.cost=100};
    gpc_solve(&s,&q,f->arity,ids,&best);
    gpc_u any=0,all=UINT32_MAX;
    for(int i=0;i<f->n;i++){any|=f->y[i];all&=f->y[i];}
    for(int i=0;i<s.count && best.cost>1;i++){
        if(s.col[i].cost>=best.cost)continue;
        gpc_solve(&s,&q,1,&i,&best);
        /* The OR and AND of the observed answers give extremal masks. */
        if(s.col[i].cost+2<best.cost){
            int j=0;
            while(j<f->n && (s.col[i].v[j]&any)==f->y[j])j++;
            if(j==f->n)best=(gpc_fit){1,{i},s.col[i].cost+2,GP_AND,{1},any};
            else if(all){
                j=0;
                while(j<f->n && (s.col[i].v[j]|all)==f->y[j])j++;
                if(j==f->n)best=(gpc_fit){1,{i},s.col[i].cost+2,GP_OR,{1},all};
            }
        }
        gpc_u b=s.col[i].v[0]^f->y[0];
        if(b && s.col[i].cost+2<best.cost){
            int j=1;
            while(j<f->n && (s.col[i].v[j]^b)==f->y[j])j++;
            if(j==f->n)best=(gpc_fit){1,{i},s.col[i].cost+2,GP_XOR,{1},b};
        }
    }
    gpc_pairs(&s,&best);
    for(int i=f->arity;i<s.count && best.cost>4;i++){
        if(s.col[i].cost+2>=best.cost)continue;
        ids[f->arity]=i;
        gpc_solve(&s,&q,f->arity+1,ids,&best);
    }
    if(best.cost>3 && gpc_cycle(&s,g,best.cost))return 1;
    if(best.cost>5){
        int peel=-1,side=0;
        gpc_fork b=gpc_branch(&s,&q,best.cost,&peel,&side);
        if(b.pred>=0){gpc_fork_emit(&s,g,&b);return 1;}
        if(best.cost==100 && peel>=0){
            gpc_rows part[2];
            gpc_cut(&s,&q,peel,part);
            b=gpc_branch(&s,part+1-side,100,NULL,NULL);
            if(b.pred>=0){
                gpc_fit a=gpc_leaf(&s,part+side);
                int c=gpc_emit(&s,g,peel);
                int x=gpc_render(&s,g,&a);
                int y=gpc_fork_emit(&s,g,&b);
                gpc_node(g,GP_IF,c,side?x:y,side?y:x,0);
                return 1;
            }
        }
    }
    if(best.cost==100)return 0;
    gpc_render(&s,g,&best);
    return 1;
}
static int gp_c(const GbFacts *f,GbGuess *g){
    gpc_col *cols=malloc(1536*sizeof(*cols));
    if(!cols)return 0;
    int ok=gpc_search(f,g,cols);
    free(cols);
    return ok;
}
#endif
