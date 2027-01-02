/* Include after contract.h. Features are evaluated only on the given rows. */
typedef uint32_t gpb_u;
typedef struct {
    GbNode e;
    gpb_u v[96];
} gpb_term;
typedef struct {
    const GbFacts *f;
    GbGuess *out;
    int n, cost;
    /* At most 100 core terms + 4*15*3 division terms. Thresholds
       stop at 271. Transient two-node probes precede the pair stage. */
    gpb_term t[288];
} gpb_ctx;

static gpb_u gpb_eval(int op, gpb_u x, gpb_u y, gpb_u z) {
    switch(op) {
    case GP_ADD: return x+y;
    case GP_SUB: return x-y;
    case GP_MUL: return x*y;
    case GP_DIV: return x/y;
    case GP_MOD: return x%y;
    case GP_SHR: return x>>y;
    case GP_SHL: return x<<y;
    case GP_AND: return x&y;
    case GP_OR:  return x|y;
    case GP_XOR: return x^y;
    case GP_EQ:  return x==y;
    case GP_LT:  return x<y;
    default: return x?y:z;
    }
}

static int gpb_new(gpb_ctx *s,int op,int a,int b,int c,gpb_u k) {
    int j=s->n++;
    gpb_term *t=s->t+j;
    t->e=(GbNode){op,a,b,c,k};
    for(int i=0;i<s->f->n;i++)
        t->v[i]=op==GP_ARG?s->f->x[i][k]:op==GP_LIT?k:
            gpb_eval(op,s->t[a].v[i],s->t[b].v[i],s->t[c].v[i]);
    return j;
}

/* Intern only the winning model's reachable subexpressions. */
static int gpb_put(GbGuess *g,int op,int a,int b,int c,gpb_u k) {
    for(int i=0;i<g->n;i++) {
        GbNode e=g->node[i];
        if(e.op==op && e.a==a && e.b==b && e.c==c && e.imm==k) return i;
    }
    if(op==GP_ARG) return gp_arg(g,(int)k);
    if(op==GP_LIT) return gp_lit(g,k);
    return gp_op(g,op,a,b,c);
}
static int gpb_num(GbGuess *g,gpb_u k) { return gpb_put(g,GP_LIT,0,0,0,k); }
static int gpb_bin(GbGuess *g,int op,int a,int b) { return gpb_put(g,op,a,b,0,0); }
static int gpb_emit(gpb_ctx *s,GbGuess *g,int j) {
    GbNode e=s->t[j].e;
    if(e.op<GP_ADD) return gpb_put(g,e.op,0,0,0,e.imm);
    int a=gpb_emit(s,g,e.a);
    int b=gpb_emit(s,g,e.b);
    int c=e.op==GP_IF?gpb_emit(s,g,e.c):0;
    return gpb_put(g,e.op,a,b,c,0);
}

static void gpb_offer(gpb_ctx *s,GbGuess *g,int root) {
    if(root!=g->n-1 || g->n>=160 || g->n*8>=s->cost) return;
    int cost=g->n*8;
    for(int j=0;j<g->n;j++) {
        GbNode e=g->node[j];
        if(e.op==GP_LIT) {
            gpb_u v=e.imm;
            if(0u-v<v) v=0u-v;
            while(v>3) { cost++; v>>=2; }
        }
        if(e.op==GP_IF) cost+=3;
    }
    if(cost>=s->cost) return;
    s->cost=cost;
    s->out->n=g->n;
    memcpy(s->out->node,g->node,sizeof(GbNode)*(size_t)g->n);
}

/* Solve over Z/(2^32). Divide out powers of two before inverting an odd unit.
   The least-magnitude representative is preferred for unconstrained high bits. */
static gpb_u gpb_inv(gpb_u a) {
    gpb_u x=a;
    for(int i=0;i<4;i++) x*=2u-a*x;
    return x;
}
static gpb_u gpb_low(gpb_u x) { return x & (0u-x); }
static gpb_u gpb_coeff(gpb_u y,gpb_u x) {
    gpb_u d=gpb_low(x), mask=UINT32_MAX/d;
    gpb_u a=((y/d)*gpb_inv(x/d)) & mask;
    return a>mask/2 ? a|~mask : a;
}

typedef struct { int n, id[15]; gpb_u a[15], b; } gpb_fit;
static int gpb_build(gpb_ctx *s,GbGuess *g,const gpb_fit *m) {
    int r=-1;
    for(int pass=0;pass<2;pass++) {
        if(pass && r<0) r=gpb_num(g,m->b);
        for(int i=0;i<m->n;i++) {
            gpb_u a=m->a[i];
            if(!a || (a>UINT32_MAX/2)!=pass) continue;
            int v=gpb_emit(s,g,m->id[i]);
            if(pass) a=0u-a;
            if(a!=1) v=gpb_bin(g,GP_MUL,v,gpb_num(g,a));
            r=r<0?v:gpb_bin(g,pass?GP_SUB:GP_ADD,r,v);
        }
        if(!pass && r>=0 && m->b) r=gpb_bin(g,GP_ADD,r,gpb_num(g,m->b));
    }
    return r;
}
static void gpb_submit(gpb_ctx *s,gpb_fit *m) {
    GbGuess g;
    g.n=0;
    int r=gpb_build(s,&g,m);
    gpb_offer(s,&g,r);
}

/* Center at a sample to remove the intercept. Pivot by divisibility, so
   elimination never discards a constraint, even for non-unit differences. */
static int gpb_eliminate(gpb_ctx *s,gpb_fit *m,int gate,int side,int limit) {
    const GbFacts *f=s->f;
    gpb_u h[96][16];
    int p[15],n=0,r=0,k=m->n,base=-1;
    for(int j=0;j<k;j++) { p[j]=j; m->a[j]=0; }
    for(int i=0;i<f->n && n<limit;i++) {
        if(gate>=0 && (s->t[gate].v[i]!=0)!=side) continue;
        if(base<0) { base=i; continue; }
        for(int j=0;j<k;j++) {
            const gpb_u *x=s->t[m->id[j]].v;
            h[n][j]=x[i]-x[base];
        }
        h[n++][k]=f->y[i]-f->y[base];
    }
    if(base<0) return 0;
    for(;r<n && r<k;r++) {
        int u=-1,v=-1;
        gpb_u d=UINT32_MAX;
        for(int i=r;i<n && d!=1;i++) for(int j=r;j<k;j++) {
            gpb_u z=gpb_low(h[i][j]);
            if(z && z<d) { u=i; v=j; d=z; if(z==1) break; }
        }
        if(u<0) break;
        if(u!=r) for(int j=r;j<=k;j++) {
            gpb_u z=h[r][j]; h[r][j]=h[u][j]; h[u][j]=z;
        }
        if(v!=r) {
            int z=p[r]; p[r]=p[v]; p[v]=z;
            for(int i=0;i<n;i++) {
                gpb_u w=h[i][r]; h[i][r]=h[i][v]; h[i][v]=w;
            }
        }
        if(h[r][k]&(d-1)) return 0;
        gpb_u inv=gpb_inv(h[r][r]/d);
        for(int i=r+1;i<n;i++) if(h[i][r]) {
            gpb_u q=(h[i][r]/d)*inv;
            for(int j=r+1;j<=k;j++) h[i][j]-=q*h[r][j];
        }
    }
    for(int i=r;i<n;i++) if(h[i][k]) return 0;
    while(r) {
        --r;
        gpb_u y=h[r][k];
        for(int j=r+1;j<k;j++) y-=h[r][j]*m->a[p[j]];
        m->a[p[r]]=gpb_coeff(y,h[r][r]);
    }
    m->b=f->y[base];
    for(int j=0;j<k;j++) m->b-=m->a[j]*s->t[m->id[j]].v[base];
    return 1;
}

static int gpb_solve(gpb_ctx *s,gpb_fit *m,int gate,int side) {
    /* Inconsistency on a subset proves inconsistency on the full batch. */
    if(s->f->n>28 && m->n<=5 &&
       !gpb_eliminate(s,m,gate,side,m->n+3)) return 0;
    return gpb_eliminate(s,m,gate,side,96);
}

/* One-dimensional projections: intersect all slope congruences. */
static void gpb_line(gpb_ctx *s,int id) {
    const gpb_u *x=s->t[id].v,*y=s->f->y;
    int n=s->f->n;
    gpb_u a=0,d=0,z=x[0]^y[0];
    int i;
    for(i=1;i<n && (x[i]^y[i])==z;i++) {}
    if(i==n) {
        GbGuess g; g.n=0;
        int r=gpb_emit(s,&g,id);
        if(z) r=gpb_bin(&g,GP_XOR,r,gpb_num(&g,z));
        gpb_offer(s,&g,r);
    }
    for(i=1;i<n;i++) {
        gpb_u dx=x[i]-x[0],dy=y[i]-y[0];
        gpb_u e=gpb_low(dx);
        if(a*dx==dy) {
            if(e && (!d || e<d)) d=e;
            continue;
        }
        if(!e || (d && e>=d) || (dy&(e-1))) return;
        gpb_u b=gpb_coeff(dy,dx);
        if(d && (b-a)*d) return;
        a=b; d=e;
    }
    gpb_fit m={1,{id},{a},y[0]-a*x[0]};
    gpb_submit(s,&m);
}

static void gpb_try(gpb_ctx *s,int id,int gate) {
    gpb_line(s,id);
    int k=s->f->arity;
    gpb_fit a={k,{0,1,2,3},{0},0};
    if(s->cost>40 && k>0) {
        a.id[a.n++]=id;
        if(gpb_solve(s,&a,-1,0)) gpb_submit(s,&a);
    }
    if(gate && s->cost>40) {
        gpb_fit b={k,{0,1,2,3},{0},0};
        a.n=k;
        if(gpb_solve(s,&a,id,1) && gpb_solve(s,&b,id,0)) {
            GbGuess g; g.n=0;
            int c=gpb_emit(s,&g,id);
            int l=gpb_build(s,&g,&a);
            int r=gpb_build(s,&g,&b);
            if(l!=r) gpb_offer(s,&g,gpb_put(&g,GP_IF,c,l,r,0));
        }
    }
}
static void gpb_unary(gpb_ctx *s,int j,int op,gpb_u v,int gate) {
    int end=s->n;
    int k=gpb_new(s,GP_LIT,0,0,0,v);
    int u=gpb_new(s,op,j,k,0,0);
    gpb_try(s,u,gate);
    s->n=end;
}

/* Undo a small output encoding before fitting. A modulus is suggested by
   the observed range. Non-unit pivots are skipped, never divided through. */
static void gpb_outer(gpb_ctx *s) {
    const GbFacts *f=s->f;
    int k=f->arity,n=f->n;
    gpb_u top=0;
    for(int i=0;i<n;i++) if(f->y[i]>top) top=f->y[i];
    if(top<4096) for(gpb_u mod=top+1;mod<=top+16 && mod>=2;mod++) {
        gpb_u h[96][5];
        int pivot[4],r=0;
        for(int i=1;i<n;i++) {
            for(int j=0;j<k;j++)
                h[i-1][j]=(f->x[i][j]+mod-f->x[0][j]%mod)%mod;
            h[i-1][k]=(f->y[i]+mod-f->y[0])%mod;
        }
        for(int j=0;j<k && r<n-1;j++) {
            int u=r;
            gpb_u inv=0;
            for(;u<n-1;u++) {
                gpb_u a=h[u][j],b=mod,x=1,z=0;
                while(b) {
                    gpb_u q=a/b,t=a%b,w=x-q*z;
                    a=b; b=t; x=z; z=w;
                }
                if(a==1) { inv=x>mod?x+mod:x; break; }
            }
            if(u==n-1) continue;
            pivot[r]=j;
            for(int l=0;l<=k;l++) {
                gpb_u z=h[u][l]; h[u][l]=h[r][l]; h[r][l]=z*inv%mod;
            }
            for(int i=0;i<n-1;i++) if(i!=r && h[i][j]) {
                gpb_u c=mod-h[i][j];
                for(int l=0;l<=k;l++) h[i][l]=(h[i][l]+c*h[r][l])%mod;
            }
            r++;
        }
        int ok=1;
        for(int i=r;i<n-1;i++) if(h[i][k]) {ok=0;break;}
        if(!ok) continue;
        gpb_fit m={k,{0,1,2,3},{0},f->y[0]};
        for(int i=0;i<r;i++) {
            int j=pivot[i];
            m.a[j]=h[i][k];
            m.b=(m.b+mod-m.a[j]*f->x[0][j]%mod)%mod;
        }
        GbGuess g; g.n=0;
        int t=gpb_build(s,&g,&m);
        t=gpb_bin(&g,GP_MOD,t,gpb_num(&g,mod));
        gpb_offer(s,&g,t);
    }
    if(s->cost>56 && n<=40) {
        GbFacts copy=*f;
        gpb_u y[96];
        copy.y=y; s->f=&copy;
        for(gpb_u mask=1;mask<128;mask++) {
            for(int i=0;i<n;i++) y[i]=f->y[i]^mask;
            gpb_fit m={k,{0,1,2,3},{0},0};
            if(!gpb_solve(s,&m,-1,0)) continue;
            GbGuess g; g.n=0;
            int t=gpb_build(s,&g,&m);
            t=gpb_bin(&g,GP_XOR,t,gpb_num(&g,mask));
            gpb_offer(s,&g,t);
        }
        s->f=f;
    }
}

/* Pair two projections by cancelling one of them on a repeated value.
   This avoids a fresh matrix factorization for every pair. */
static void gpb_pairs(gpb_ctx *s,int end) {
    const GbFacts *f=s->f;
    int k=f->arity;
    for(int j=0;j<k;j++) {
        for(gpb_u d=2;d<f->dim[j] && d<=16;d++) {
            int c=gpb_new(s,GP_LIT,0,0,0,d);
            gpb_new(s,GP_MOD,j,c,0,0);
            gpb_new(s,GP_DIV,j,c,0,0);
        }
    }
    for(int j=0;j<k && s->n<270;j++) {
        for(int i=0;i<f->n && s->n<270;i++) {
            gpb_u v=f->x[i][j];
            if(!v) continue;
            int p=0;
            while(p<i && f->x[p][j]!=v) p++;
            if(p<i) continue;
            int c=gpb_new(s,GP_LIT,0,0,0,v);
            gpb_new(s,GP_LT,j,c,0,0);
        }
    }
    const gpb_u *y=f->y;
    for(int i=0;i<s->n;i++) {
        if(s->t[i].e.op==GP_LIT) continue;
        const gpb_u *x=s->t[i].v;
        int r=1;
        while(r<f->n && (x[r]!=x[0] || y[r]==y[0])) r++;
        if(r==f->n) continue;
        int pivot=1;
        while(pivot<f->n && x[pivot]==x[0]) pivot++;
        if(pivot==f->n) continue;
        for(int j=0;j<s->n;j++) {
            if(j==i || s->t[j].e.op==GP_LIT) continue;
            const gpb_u *z=s->t[j].v;
            gpb_u dx=z[r]-z[0],dy=y[r]-y[0];
            if(!dx || (dy&(gpb_low(dx)-1))) continue;
            gpb_u b=gpb_coeff(dy,dx);
            int p=pivot;
            dx=x[p]-x[0]; dy=y[p]-y[0]-b*(z[p]-z[0]);
            if(!dy || (dy&(gpb_low(dx)-1))) continue;
            gpb_u a=gpb_coeff(dy,dx),c=y[0]-a*x[0]-b*z[0];
            for(p=1;p<f->n && y[p]==a*x[p]+b*z[p]+c;p++) {}
            if(p==f->n) {
                gpb_fit m={2,{i,j},{a,b},c};
                gpb_submit(s,&m);
            }
        }
    }
    s->n=end;
}

static int gp_b(const GbFacts *f,GbGuess *g) {
    gpb_ctx s;
    s.f=f; s.n=0; s.cost=10000; s.out=g;
    int k=f->arity;
    gpb_fit poly={k,{0,1,2,3},{0},0};
    for(int i=0;i<k;i++) {
        gpb_new(&s,GP_ARG,0,0,0,(gpb_u)i);
        gpb_line(&s,i);
    }
    if(s.cost<=8) return 1;
    if(gpb_solve(&s,&poly,-1,0)) gpb_submit(&s,&poly);
    for(int i=0;i<k;i++) for(int j=i;j<k;j++) {
        int t=gpb_new(&s,GP_MUL,i,j,0,0);
        poly.id[poly.n++]=t;
        gpb_try(&s,t,0);
        if(i==j) {
            int a=gpb_new(&s,GP_ADD,t,i,0,0);
            gpb_unary(&s,a,GP_DIV,2,0);
            gpb_try(&s,gpb_new(&s,GP_MUL,t,i,0,0),0);
            continue;
        }
        for(int op=GP_ADD;op<=GP_XOR;op++) if(op!=GP_MUL)
            gpb_try(&s,gpb_new(&s,op,i,j,0,0),0);
        gpb_try(&s,gpb_new(&s,GP_SUB,j,i,0,0),0);
        gpb_try(&s,gpb_new(&s,GP_EQ,i,j,0,0),1);
        for(int pass=0;pass<2;pass++) {
            int a=pass?j:i,b=pass?i:j;
            int c=gpb_new(&s,GP_LT,a,b,0,0);
            gpb_try(&s,c,1);
            gpb_try(&s,gpb_new(&s,GP_IF,c,a,b,0),0);
            gpb_try(&s,gpb_new(&s,GP_IF,c,b,a,0),0);
        }
    }
    if(s.cost<=24) return 1;
    if(gpb_solve(&s,&poly,-1,0)) gpb_submit(&s,&poly);
    for(int j=0;j<k;j++) {
        gpb_u mask=0;
        for(int i=0;i<f->n;i++) {
            gpb_u x=f->x[i][j];
            mask|=f->y[i]&x;
            int p=0;
            while(p<i && f->x[p][j]!=x) p++;
            if(p<i) continue;
            if(x) gpb_unary(&s,j,GP_LT,x,1);
            gpb_unary(&s,j,GP_EQ,x,1);
        }
        gpb_unary(&s,j,GP_AND,mask,0);
        for(gpb_u v=2;v<f->dim[j] && v<=48;v++) {
            gpb_unary(&s,j,GP_MOD,v,v<=16);
            gpb_unary(&s,j,GP_DIV,v,0);
            if(v<16) {
                gpb_unary(&s,j,GP_AND,v,1);
                gpb_unary(&s,j,GP_XOR,v,0);
            }
        }
    }
    if(s.cost>40) gpb_outer(&s);
    if(s.cost>40 && f->n<=32 && k<=3) {
        int end=s.n;
        for(int j=k;j<end;j++) {
            int op=s.t[j].e.op;
            if(op!=GP_ADD && op!=GP_MUL && op!=GP_XOR) continue;
            for(gpb_u d=2;d<=16;d++) {
                int c=gpb_new(&s,GP_LIT,0,0,0,d);
                gpb_line(&s,gpb_new(&s,GP_MOD,j,c,0,0));
                gpb_line(&s,gpb_new(&s,GP_DIV,j,c,0,0));
                s.n=end;
            }
        }
    }
    if(s.cost>56) gpb_pairs(&s,s.n);
    if(!g->n) return 0;
    for(int i=0;i<f->n;i++) {
        gpb_u v[160];
        for(int j=0;j<g->n;j++) {
            GbNode e=g->node[j];
            v[j]=e.op==GP_ARG?f->x[i][e.imm]:e.op==GP_LIT?e.imm:
                 gpb_eval(e.op,v[e.a],v[e.b],v[e.c]);
        }
        if(v[g->n-1]!=f->y[i]) { g->n=0; return 0; }
    }
    return 1;
}
