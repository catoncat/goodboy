#ifndef gpf_header
#define gpf_header
/* A fitted value is bias + slopes * x + weight * feature, over Z/(2^32).
   v[] is one solution. Rows of d[][] generate ALL remaining freedom. */
typedef uint32_t gpf_u;
typedef struct { gpf_u v[7], d[7][7]; int free_count; } gpf_fit;

static void gpf_init(gpf_fit *s,int m) {
    memset(s,0,sizeof *s);
    s->free_count=m;
    for(int i=0;i<m;i++) s->d[i][i]=1;
}

static int gpf_add(gpf_fit *s,int m,const gpf_u *a,gpf_u y) {
    gpf_u w[7],low=0;
    int p=-1;
    for(int j=0;j<m;j++) y-=a[j]*s->v[j];
    for(int i=0;i<s->free_count;i++) {
        gpf_u z=0;
        for(int j=0;j<m;j++) z+=a[j]*s->d[i][j];
        w[i]=z;
        gpf_u l=z & (0u-z);
        if(l && (!low || l<low)) { low=l; p=i; }
    }
    if(!low) return !y;
    if(y & (low-1)) return 0;
    /* Divide by the pivot's power of two, invert its odd part by doubling
       precision. Keep the free high bits as a (usually zero) generator. */
    gpf_u u=w[p]/low, inv=1, step=1u+UINT32_MAX/low;
    for(int i=0;i<5;i++) inv*=2-u*inv;
    gpf_u t=(y/low)*inv;
    if(step) t=((t+step/2) & (step-1))-step/2;
    for(int j=0;j<m;j++) s->v[j]+=t*s->d[p][j];
    for(int i=0;i<s->free_count;i++) if(i!=p && w[i]) {
        t=(w[i]/low)*inv;
        for(int j=0;j<m;j++) s->d[i][j]-=t*s->d[p][j];
    }
    if(step) {
        for(int j=0;j<m;j++) s->d[p][j]*=step;
    } else {
        int last=--s->free_count;
        for(int j=0;j<m;j++) s->d[p][j]=s->d[last][j];
    }
    return 1;
}

enum { gpf_sum_mod=GP_IF+1, gpf_product_mod, gpf_sum_div };
typedef struct { int op,i,j; gpf_u k; } gpf_term;
static gpf_u gpf_value(gpf_term h,const gpf_u *x) {
    gpf_u a=x[h.i], b=h.j<0?h.k:x[h.j];
    switch(h.op) {
    case gpf_sum_mod:return (a+b)%h.k;
    case gpf_product_mod:return (a*b)%h.k;
    case gpf_sum_div:return (a+b)/h.k;
    case GP_MUL:return a*b;
    case GP_AND:return a&b;
    case GP_OR:return a|b;
    case GP_XOR:return a^b;
    case GP_EQ:return a==b;
    case GP_LT:return a<b;
    case GP_MOD:return a%b;
    case GP_DIV:return a/b;
    case GP_IF:return a<b?a:b;
    default:return 0;
    }
}

/* Intern emitted nodes. A coefficient of zero never emits its input. */
static int gpf_node(GbGuess *g,int op,int a,int b,int c,gpf_u k) {
    for(int i=0;i<g->n;i++) {
        GbNode v=g->node[i];
        if(v.op==op && v.a==a && v.b==b && v.c==c && v.imm==k) return i;
    }
    if(op==GP_LIT) return gp_lit(g,k);
    if(op==GP_ARG) return gp_arg(g,(int)k);
    return gp_op(g,op,a,b,c);
}
static int gpf_lit(GbGuess *g,gpf_u k) {return gpf_node(g,GP_LIT,0,0,0,k);}
static int gpf_arg(GbGuess *g,int i) {return gpf_node(g,GP_ARG,0,0,0,(gpf_u)i);}
static int gpf_op(GbGuess *g,int op,int a,int b) {return gpf_node(g,op,a,b,0,0);}
static int gpf_emit(GbGuess *g,gpf_term h) {
    int a=gpf_arg(g,h.i);
    int b=h.j<0?gpf_lit(g,h.k):gpf_arg(g,h.j);
    if(h.op>=gpf_sum_mod) {
        int z=gpf_op(g,h.op==gpf_product_mod?GP_MUL:GP_ADD,a,b);
        return gpf_op(g,h.op==gpf_sum_div?GP_DIV:GP_MOD,z,gpf_lit(g,h.k));
    }
    if(h.op==GP_IF) return gpf_node(g,GP_IF,gpf_op(g,GP_LT,a,b),a,b,0);
    return gpf_op(g,h.op,a,b);
}

static int gpf_line(GbGuess *g,int n,const gpf_u *v,gpf_term h,gpf_term l) {
    int r=v[0]?gpf_lit(g,v[0]):-1;
    for(int pass=0;pass<2;pass++) for(int i=1;i<=n+2;i++) {
        gpf_u k=v[i];
        if(!k || (k==UINT32_MAX)!=pass) continue;
        int a=i>n?gpf_emit(g,i==n+1?h:l):gpf_arg(g,i-1);
        if(pass) {
            if(r<0) r=gpf_lit(g,0);
            r=gpf_op(g,GP_SUB,r,a);
        } else {
            if(k!=1) a=gpf_op(g,GP_MUL,a,gpf_lit(g,k));
            r=r<0?a:gpf_op(g,GP_ADD,r,a);
        }
    }
    return r<0?gpf_lit(g,0):r;
}

typedef struct { const GbFacts *f; GbGuess *g; int cost; } gpf_search;
static void gpf_keep(gpf_search *s,const GbGuess *g) {
    int cost=g->n*4;
    for(int i=0;i<g->n;i++) if(g->node[i].op==GP_LIT) {
        gpf_u k=g->node[i].imm;
        if(k>0u-k) k=0u-k;
        cost+=(k>16)+(k>256)+4*(k>65535);
    }
    if(cost<s->cost) {
        s->cost=cost;
        s->g->n=g->n;
        memcpy(s->g->node,g->node,(size_t)g->n*sizeof(GbNode));
    }
}

/* A split fits independent slopes. Otherwise extend the linear system
   with one or two nonlinear columns. Only emit a completely fitted model. */
static void gpf_fit_model(gpf_search *s,gpf_term h,gpf_term l,int split) {
    const GbFacts *f=s->f;
    int n=f->arity,m=n+1+(split?0:(h.op!=0)+(l.op!=0));
    gpf_fit z[2];
    gpf_init(z,m);
    if(split) gpf_init(z+1,m);
    int sides=0;
    /* Interleave old anchors and recent falsifications. */
    for(int t=0;t<f->n;t++) {
        int r=(t&1)?f->n-1-t/2:t/2;
        const gpf_u *x=f->x[r];
        gpf_u a[7]={1};
        for(int j=0;j<n;j++) a[j+1]=x[j];
        gpf_u value=h.op?gpf_value(h,x):0;
        int b=split && value;
        sides|=1<<b;
        if(!split) a[n+1]=value;
        if(l.op) a[n+2]=gpf_value(l,x);
        if(!gpf_add(&z[b],m,a,f->y[r])) return;
    }
    if(split && sides!=3) return;
    GbGuess q;
    q.n=0;
    int no=gpf_line(&q,n,z[0].v,h,l);
    if(split) {
        int yes=gpf_line(&q,n,z[1].v,h,l);
        int cond=gpf_emit(&q,h);
        gpf_node(&q,GP_IF,cond,yes,no,0);
    }
    gpf_keep(s,&q);
}

static void gpf_try(gpf_search *s,gpf_term h) {
    gpf_fit_model(s,h,(gpf_term){0},0);
    if(s->cost>=20 && (h.op==GP_LT || h.op==GP_EQ || h.op==GP_AND))
        gpf_fit_model(s,h,(gpf_term){0},1);
}

static int gp_f(const GbFacts *f,GbGuess *g) {
    gpf_search s={f,g,10000};
    gpf_try(&s,(gpf_term){0});
    if(s.cost<8 || (g->n && f->n>=8)) return 1;
    gpf_term pool[44];
    int count=0;
    gpf_u any=0,all=UINT32_MAX;
    for(int r=0;r<f->n;r++) { any|=f->y[r]; all&=f->y[r]; }
    for(int i=0;i<f->arity;i++) if(f->dim[i]>1) {
        pool[count++]=(gpf_term){GP_MUL,i,i,0};
        for(int j=i+1;j<f->arity;j++) if(f->dim[j]>1) {
            pool[count++]=(gpf_term){GP_MUL,i,j,0};
            gpf_try(&s,(gpf_term){GP_LT,i,j,0});
            gpf_try(&s,(gpf_term){GP_LT,j,i,0});
            const int ops[]={GP_AND,GP_OR,GP_XOR,GP_EQ,GP_IF};
            for(int a=0;a<5;a++) gpf_try(&s,(gpf_term){ops[a],i,j,0});
        }
        for(gpf_u k=1;k<f->dim[i];k*=2)
            gpf_try(&s,(gpf_term){GP_AND,i,-1,k});
        gpf_try(&s,(gpf_term){GP_AND,i,-1,any});
        gpf_try(&s,(gpf_term){GP_OR,i,-1,all});
        gpf_try(&s,(gpf_term){GP_XOR,i,-1,f->x[0][i]^f->y[0]});
        unsigned char seen[4096]={0};
        for(int r=0;r<f->n;r++) {
            gpf_u k=f->x[r][i];
            if(seen[k]) continue;
            seen[k]=1;
            if(k) gpf_try(&s,(gpf_term){GP_LT,i,-1,k});
            gpf_try(&s,(gpf_term){GP_EQ,i,-1,k});
            if(k) gpf_try(&s,(gpf_term){GP_IF,i,-1,k});
        }
    }
    /* Round robin across axes so one large axis cannot fill the pool. */
    for(gpf_u k=2;k<=64;k++) for(int i=0;i<f->arity;i++) if(k<f->dim[i]) {
        for(int op=GP_MOD;op<=GP_DIV;op++) {
            gpf_term h={op,i,-1,k};
            if(count<44) pool[count++]=h;
            else gpf_try(&s,h);
        }
    }
    for(int i=0;i<count;i++) gpf_try(&s,pool[i]);
    if(s.cost>=24) for(int i=0;i<f->arity;i++) for(int j=0;j<i;j++) {
        if(f->dim[i]==1 || f->dim[j]==1) continue;
        for(gpf_u k=2;k<=16;k++) {
            if(k<f->dim[i]+f->dim[j]-1) {
                gpf_try(&s,(gpf_term){gpf_sum_mod,i,j,k});
                gpf_try(&s,(gpf_term){gpf_sum_div,i,j,k});
            }
            if(k<=(f->dim[i]-1)*(f->dim[j]-1))
                gpf_try(&s,(gpf_term){gpf_product_mod,i,j,k});
        }
    }
    if(f->n>=5 && (!g->n || (s.cost>=44 && f->n<10)))
        for(int i=1;i<count;i++) for(int j=0;j<i;j++) {
            if(pool[i].op==GP_DIV && pool[j].op==GP_MOD &&
               pool[i].i==pool[j].i && pool[i].k==pool[j].k) continue;
            gpf_fit_model(&s,pool[i],pool[j],0);
        }
    return g->n!=0;
}
#endif
