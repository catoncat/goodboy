#ifndef gpa_included
#define gpa_included
/* Columns are short programs. Coefficients and bias are learned modulo 2^32. */
enum { gpa_cap=768, gpa_width=12 };
typedef struct {
    int op, a, b, c;
    uint32_t k, v[96];
} gpa_col;
typedef struct {
    const GbFacts *f;
    int m;
    gpa_col col[gpa_cap];
} gpa_bank;
typedef struct {
    int n, id[gpa_width], flip;
    uint32_t w[gpa_width], bias;
} gpa_form;

static int gpa_add(gpa_bank *s,int op,int a,int b,int c,uint32_t k) {
    if(s->m==gpa_cap) return -1;
    gpa_col *p=&s->col[s->m];
    p->op=op; p->a=a; p->b=b; p->c=c; p->k=k;
    for(int r=0;r<s->f->n;r++) {
        uint32_t x=a<0?0:s->col[a].v[r], y=b<0?k:s->col[b].v[r];
        switch(op) {
        case GP_ARG: p->v[r]=s->f->x[r][k]; break;
        case GP_ADD: p->v[r]=x+y; break;
        case GP_SUB: p->v[r]=x-y; break;
        case GP_MUL: p->v[r]=x*y; break;
        case GP_XOR: p->v[r]=x^y; break;
        case GP_OR: p->v[r]=x|y; break;
        case GP_AND: p->v[r]=x&y; break;
        case GP_DIV: p->v[r]=x/y; break;
        case GP_MOD: p->v[r]=x%y; break;
        case GP_LT: p->v[r]=x<y; break;
        case GP_EQ: p->v[r]=x==y; break;
        default: p->v[r]=x?y:s->col[c].v[r]; break;
        }
    }
    return s->m++;
}
static int gpa_lit(GbGuess *g,uint32_t v) {
    for(int i=0;i<g->n;i++)
        if(g->node[i].op==GP_LIT && g->node[i].imm==v) return i;
    return gp_lit(g,v);
}
static int gpa_emit(const gpa_bank *s,GbGuess *g,int i) {
    const gpa_col *p=&s->col[i];
    if(p->op==GP_ARG) {
        for(int j=0;j<g->n;j++)
            if(g->node[j].op==GP_ARG && g->node[j].imm==p->k) return j;
        return gp_arg(g,(int)p->k);
    }
    int a=gpa_emit(s,g,p->a);
    int b=p->b<0?gpa_lit(g,p->k):gpa_emit(s,g,p->b);
    int c=p->c<0?0:gpa_emit(s,g,p->c);
    return gp_op(g,p->op,a,b,c);
}
static int gpa_render(const gpa_bank *s,GbGuess *g,const gpa_form *p) {
    int u=-1;
    for(int j=0;j<p->n;j++) {
        uint32_t w=p->w[j];
        if(!w) continue;
        int v=gpa_emit(s,g,p->id[j]);
        if(w==UINT32_MAX && u>=0) u=gp_op(g,GP_SUB,u,v,0);
        else {
            if(w!=1) v=gp_op(g,GP_MUL,v,gpa_lit(g,w),0);
            u=u<0?v:gp_op(g,GP_ADD,u,v,0);
        }
    }
    if(u<0) return gpa_lit(g,p->bias);
    return p->bias?gp_op(g,p->flip?GP_XOR:GP_ADD,u,gpa_lit(g,p->bias),0):u;
}

/* Eliminate over the wraparound ring. An odd factor is invertible. Pick
   the least even pivot so its remaining power of two divides its column. */
static uint32_t gpa_inv(uint32_t x) {
    uint32_t v=x;
    for(int i=0;i<4;i++) v*=2u-x*v;
    return v;
}
static int gpa_fit(const gpa_bank *s,const int *row,int n,gpa_form *p) {
    uint32_t a[96][gpa_width+1];
    int t=p->n, h=row[0], m=n-1, perm[gpa_width];
    for(int j=0;j<t;j++) {
        const uint32_t *v=s->col[p->id[j]].v;
        for(int i=0;i<m;i++) a[i][j]=v[row[i+1]]-v[h];
        perm[j]=j; p->w[j]=0;
    }
    for(int i=0;i<m;i++) a[i][t]=s->f->y[row[i+1]]-s->f->y[h];
    int r=0;
    while(r<t && r<m) {
        int u=-1,b=-1;
        uint32_t d=UINT32_MAX;
        for(int i=r;i<m && d!=1;i++) for(int j=r;j<t;j++) {
            uint32_t x=a[i][j], q=x & (0u-x);
            if(q && q<d) {d=q; u=i; b=j; if(d==1) break;}
        }
        if(u<0) break;
        if(b!=r) {
            int tmp=perm[b]; perm[b]=perm[r]; perm[r]=tmp;
            for(int i=0;i<m;i++) {
                uint32_t v=a[i][b]; a[i][b]=a[i][r]; a[i][r]=v;
            }
        }
        uint32_t inv=gpa_inv(a[u][r]/d);
        for(int j=r;j<=t;j++) {
            uint32_t v=a[u][j]; a[u][j]=a[r][j]; a[r][j]=v*inv;
        }
        if(a[r][t] & (d-1)) return 0;
        for(int i=r+1;i<m;i++) {
            uint32_t q=a[i][r]/d;
            for(int j=r+1;j<=t;j++) a[i][j]-=q*a[r][j];
        }
        r++;
    }
    for(int i=r;i<m;i++) if(a[i][t]) return 0;
    while(r) {
        r--;
        uint32_t v=a[r][t], d=a[r][r];
        for(int j=r+1;j<t;j++) v-=a[r][j]*p->w[perm[j]];
        uint32_t w=v/d;
        if(d>1 && w>UINT32_MAX/d/2) w-=UINT32_MAX/d+1;
        p->w[perm[r]]=w;
    }
    p->bias=s->f->y[h]; p->flip=0;
    for(int j=0;j<t;j++) p->bias-=p->w[j]*s->col[p->id[j]].v[h];
    return 1;
}
static void gpa_keep(const gpa_bank *s,const gpa_form *p,GbGuess *best) {
    GbGuess g; g.n=0;
    int last=gpa_render(s,&g,p);
    if(last==g.n-1 && (!best->n || g.n<best->n)) {
        best->n=g.n;
        memcpy(best->node,g.node,(size_t)g.n*sizeof(GbNode));
    }
}
/* Small inconsistent subsets reject expensive fits early. */
static int gpa_try(const gpa_bank *s,const int *row,int n,gpa_form *p) {
    int k=p->n+4;
    if(n>k && !gpa_fit(s,row,k,p)) return 0;
    return gpa_fit(s,row,n,p);
}
static void gpa_split(const gpa_bank *s,int i,GbGuess *best) {
    int rows[2][96], n[2]={0};
    for(int r=0;r<s->f->n;r++) {
        int side=s->col[i].v[r]!=0;
        rows[side][n[side]++]=r;
    }
    if(!n[0] || !n[1]) return;
    gpa_form p[2]={0};
    for(int side=0;side<2;side++) {
        int h=n[0]>n[1]?side:1-side;
        p[h].n=s->f->arity;
        for(int j=0;j<p[h].n;j++) p[h].id[j]=j;
        if(!gpa_try(s,rows[h],n[h],&p[h])) return;
    }
    GbGuess g; g.n=0;
    int a=gpa_emit(s,&g,i);
    int b=gpa_render(s,&g,&p[1]);
    int c=gpa_render(s,&g,&p[0]);
    gp_op(&g,GP_IF,a,b,c);
    if(!best->n || g.n<best->n) {
        best->n=g.n;
        memcpy(best->node,g.node,(size_t)g.n*sizeof(GbNode));
    }
}
static uint32_t gpa_parity(const uint32_t *v,const int *row,int n) {
    uint32_t m=0;
    for(int j=1;j<n && j<=32;j++) m=(m<<1)|((v[row[0]]^v[row[j]])&1);
    return m;
}
/* Pair only distinct observed columns. The low bit must lie in the
   two-column span. This filter cannot discard a valid integer fit. */
static void gpa_pairs(const gpa_bank *s,const int *row,int end,GbGuess *g) {
    int ids[192], count=0, budget=2900, n=s->f->n;
    uint32_t parity[192], hash[192], target=gpa_parity(s->f->y,row,n);
    gpa_form p={0}; p.n=2;
    for(int i=0;i<end && count<192;i++) {
        const uint32_t *v=s->col[i].v;
        uint32_t h=0;
        for(int r=1;r<n;r++) h=h*65599u+v[r]-v[0];
        if(!h) continue;
        int j=0;
        while(j<count && hash[j]!=h) j++;
        if(j<count) continue;
        hash[count]=h; parity[count]=gpa_parity(v,row,n); ids[count++]=i;
    }
    for(int i=1;i<count;i++) for(int j=0;j<i;j++) {
        if(target && parity[i]!=target && parity[j]!=target &&
           (parity[i]^parity[j])!=target) continue;
        if(--budget<0) return;
        p.id[0]=ids[j]; p.id[1]=ids[i];
        if(gpa_try(s,row,n,&p)) gpa_keep(s,&p,g);
    }
}
static int gp_a(const GbFacts *f,GbGuess *g) {
    gpa_bank bank, *s=&bank;
    s->m=0; s->f=f;
    int row[96], d=f->arity, n=f->n;
    gpa_form p={0};
    /* Put new counterexamples in the small rejection subset. */
    for(int r=0;r<n;r++) row[r]=(r&1)? r/2 : n-1-r/2;
    for(int r=1;r<n;r++) if(f->y[row[r]]!=f->y[row[0]]) {
        int j=row[1]; row[1]=row[r]; row[r]=j; break;
    }
    if(gpa_fit(s,row,n,&p)) {gpa_keep(s,&p,g);return 1;}
    for(int i=0;i<d;i++) p.id[i]=gpa_add(s,GP_ARG,-1,-1,-1,(uint32_t)i);
    p.n=d;
    if(gpa_fit(s,row,n,&p)) gpa_keep(s,&p,g);
    if(g->n && g->n<=3) return 1;
    for(int i=0;i<d;i++) for(int j=i;j<d;j++) {
        int z=gpa_add(s,GP_MUL,i,j,-1,0);
        if(p.n<gpa_width) p.id[p.n++]=z;
        if(i==j) continue;
        gpa_add(s,GP_XOR,i,j,-1,0);
        gpa_add(s,GP_AND,i,j,-1,0);
        gpa_add(s,GP_OR,i,j,-1,0);
        int k=gpa_add(s,GP_LT,i,j,-1,0);
        gpa_add(s,GP_IF,k,i,j,0);
        gpa_add(s,GP_IF,k,j,i,0);
        gpa_add(s,GP_EQ,i,j,-1,0);
        gpa_add(s,GP_LT,j,i,-1,0);
        gpa_add(s,GP_ADD,i,j,-1,0);
    }
    if(gpa_try(s,row,n,&p)) gpa_keep(s,&p,g);
    int simple=s->m;
    uint32_t any=0, all=UINT32_MAX;
    for(int r=0;r<n;r++) { any|=f->y[r]; all&=f->y[r]; }
    for(int i=0;i<simple;i++) {
        int op=s->col[i].op;
        if(op==GP_LT || op==GP_EQ || op==GP_IF) continue;
        if(any!=UINT32_MAX) gpa_add(s,GP_AND,i,-1,-1,any);
        if(all) gpa_add(s,GP_OR,i,-1,-1,all);
    }
    for(int i=0;i<d;i++) {
        for(uint32_t k=2;k<f->dim[i] && k<=32;k++) {
            gpa_add(s,GP_MOD,i,-1,-1,k);
            gpa_add(s,GP_DIV,i,-1,-1,k);
        }
        for(uint32_t k=2;k<f->dim[i];k*=2) gpa_add(s,GP_AND,i,-1,-1,k);
    }
    for(int i=0;i<d;i++) for(int r=0;r<n;r++) {
        uint32_t k=f->x[r][i];
        int j=0;
        while(j<r && f->x[j][i]!=k) j++;
        if(j<r) continue;
        if(k) gpa_add(s,GP_LT,i,-1,-1,k);
        gpa_add(s,GP_EQ,i,-1,-1,k);
    }
    for(int i=0;i<d;i++) {
        for(uint32_t k=3;k<=8 && k<f->dim[i];k++) {
            int z=gpa_add(s,GP_MOD,i,-1,-1,k);
            if(z<0) break;
            for(uint32_t j=0;j<k;j++) gpa_add(s,GP_EQ,z,-1,-1,j);
        }
    }
    int end=s->m;
    for(int i=d;i<simple;i++) {
        int op=s->col[i].op;
        if(op!=GP_ADD && op!=GP_MUL && op!=GP_XOR) continue;
        for(uint32_t k=2;k<=12;k++) {
            gpa_add(s,GP_MOD,i,-1,-1,k);
            gpa_add(s,GP_DIV,i,-1,-1,k);
        }
    }
    for(int i=0;i<s->m;i++) {
        p.n=1; p.id[0]=i;
        if(gpa_try(s,row,n,&p)) gpa_keep(s,&p,g);
        const uint32_t *v=s->col[i].v;
        uint32_t mask=v[0]^f->y[0];
        int r=1;
        while(r<n && (v[r]^mask)==f->y[r]) r++;
        if(r==n) {
            p.w[0]=1; p.bias=mask; p.flip=1;
            gpa_keep(s,&p,g);
        }
        if(g->n && g->n<=3) return 1;
    }
    if(g->n && g->n<=5) return 1;
    for(int i=0;i<d;i++) p.id[i]=i;
    p.n=d+1;
    for(int i=d;i<end;i++) {
        p.id[d]=i;
        if(gpa_try(s,row,n,&p)) gpa_keep(s,&p,g);
        int op=s->col[i].op;
        if(op==GP_LT || op==GP_EQ || op==GP_MOD || op==GP_AND)
            gpa_split(s,i,g);
    }
    gpa_pairs(s,row,end,g);
    return g->n!=0;
}
#endif
