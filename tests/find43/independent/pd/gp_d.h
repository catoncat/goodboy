#ifndef gpd_header
#define gpd_header

/* Columns are small executable expressions. A fit is an affine combination
   of columns over the same wraparound ring as the target machine. */
enum { gpd_cap=768, gpd_terms=16 };
typedef uint32_t gpd_u;
typedef struct {
    int op,a,b,c;
    gpd_u k,v[96];
} gpd_col;
typedef struct {
    const GbFacts *f;
    int n,score;
    GbGuess *out;
    gpd_col t[gpd_cap];
} gpd_ctx;
typedef struct {
    int n,id[gpd_terms];
    gpd_u w[gpd_terms],bias;
} gpd_fit;

static int gpd_add(gpd_ctx *s,int op,int a,int b,gpd_u k,int c) {
    if(s->n==gpd_cap)return -1;
    int j=s->n++;
    gpd_col *t=s->t+j;
    t->op=op;t->a=a;t->b=b;t->c=c;t->k=k;
    for(int i=0;i<s->f->n;i++){
        gpd_u x=op==GP_ARG?0:s->t[a].v[i],y=b<0?k:s->t[b].v[i];
        switch(op){
        case GP_ARG:t->v[i]=s->f->x[i][k];break;
        case GP_ADD:t->v[i]=x+y;break;
        case GP_SUB:t->v[i]=x-y;break;
        case GP_MUL:t->v[i]=x*y;break;
        case GP_AND:t->v[i]=x&y;break;
        case GP_OR:t->v[i]=x|y;break;
        case GP_XOR:t->v[i]=x^y;break;
        case GP_MOD:t->v[i]=x%y;break;
        case GP_DIV:t->v[i]=x/y;break;
        case GP_LT:t->v[i]=x<y;break;
        case GP_EQ:t->v[i]=x==y;break;
        default:t->v[i]=x?y:s->t[c].v[i];break;
        }
    }
    return j;
}

static int gpd_node(GbGuess *g,int op,int a,int b,int c,gpd_u k){
    for(int i=0;i<g->n;i++){
        const GbNode *p=&g->node[i];
        if(p->op==op && p->a==a && p->b==b && p->c==c && p->imm==k)return i;
    }
    if(op==GP_ARG)return gp_arg(g,(int)k);
    if(op==GP_LIT)return gp_lit(g,k);
    return gp_op(g,op,a,b,c);
}
static int gpd_lit(GbGuess *g,gpd_u k){return gpd_node(g,GP_LIT,0,0,0,k);}
static int gpd_emit(gpd_ctx *s,GbGuess *g,int id){
    gpd_col *t=s->t+id;
    if(t->op==GP_ARG)return gpd_node(g,GP_ARG,0,0,0,t->k);
    int a=gpd_emit(s,g,t->a);
    int b=t->b<0?gpd_lit(g,t->k):gpd_emit(s,g,t->b);
    int c=t->op==GP_IF?gpd_emit(s,g,t->c):0;
    return gpd_node(g,t->op,a,b,c,0);
}
static int gpd_build(gpd_ctx *s,GbGuess *g,const gpd_fit *m){
    int acc=-1;
    for(int neg=0;neg<2;neg++){
        if(neg && (m->bias || acc<0)){
            int b=gpd_lit(g,m->bias);
            acc=acc<0?b:gpd_node(g,GP_ADD,acc,b,0,0);
        }
        for(int j=0;j<m->n;j++){
            gpd_u w=m->w[j];
            if(!w || (int)(w>>31)!=neg)continue;
            int a=gpd_emit(s,g,m->id[j]);
            if(neg)w=0u-w;
            if(w!=1)a=gpd_node(g,GP_MUL,a,gpd_lit(g,w),0,0);
            acc=acc<0?a:gpd_node(g,neg?GP_SUB:GP_ADD,acc,a,0,0);
        }
    }
    return acc;
}
static int gpd_bits(gpd_u k){
    int n=0;
    if(k>0x80000000u)k=0u-k;
    while(k>1){n++;k>>=1;}
    return n;
}
static void gpd_keep(gpd_ctx *s,GbGuess *g,int root){
    if(root<0 || root!=g->n-1 || g->n>=160)return;
    int score=6*g->n;
    for(int i=0;i<g->n;i++){
        const GbNode *p=&g->node[i];
        if(p->op==GP_LIT)score+=gpd_bits(p->imm);
        if(p->op==GP_IF)score+=4;
    }
    if(score<s->score){
        s->score=score;
        memcpy(s->out,g,offsetof(GbGuess,node)+(size_t)g->n*sizeof(GbNode));
    }
}
/* Divide only by odd numbers. Minimum 2-adic order makes every entry
   below a pivot divisible by its power of two. */
static int gpd_linear(gpd_ctx *s,const int *rows,int n,const int *id,int d,gpd_fit *m){
    gpd_u a[96][gpd_terms+1],low[gpd_terms];
    int p[gpd_terms],r=0;
    int h=rows?rows[0]:0;
    const gpd_u *y=s->f->y;
    for(int j=0;j<d;j++){p[j]=j;m->id[j]=id[j];m->w[j]=0;}
    m->n=d;
    for(int i=1;i<n;i++){
        int l=rows?rows[i]:i;
        for(int j=0;j<d;j++)a[i-1][j]=s->t[id[j]].v[l]-s->t[id[j]].v[h];
        a[i-1][d]=y[l]-y[h];
    }
    while(r<d && r<n-1){
        gpd_u best=0;
        int u=r,v=r;
        for(int j=r;j<d && best!=1;j++)for(int i=r;i<n-1;i++){
            gpd_u z=a[i][p[j]],b=z&(0u-z);
            if(b && (!best || b<best)){best=b;u=i;v=j;if(b==1)break;}
        }
        if(!best)break;
        low[r]=best;
        int t=p[v];p[v]=p[r];p[r]=t;
        for(int j=0;j<=d;j++){gpd_u q=a[u][j];a[u][j]=a[r][j];a[r][j]=q;}
        gpd_u z=a[r][p[r]]/best,inv=z;
        for(int it=0;it<4;it++)inv*=2u-z*inv;
        for(int j=0;j<=d;j++)a[r][j]*=inv;
        for(int i=r+1;i<n-1;i++){
            gpd_u q=a[i][p[r]]/best;
            if(q)for(int j=0;j<=d;j++)a[i][j]-=q*a[r][j];
        }
        r++;
    }
    for(int i=r;i<n-1;i++)if(a[i][d])return 0;
    while(r--){
        gpd_u z=a[r][d],b=low[r];
        for(int j=r+1;j<d;j++)z-=a[r][p[j]]*m->w[p[j]];
        if(z&(b-1))return 0;
        z/=b;
        if(b>1 && z>(0x80000000u/b))z-=0x80000000u/b*2u;
        m->w[p[r]]=z;
    }
    m->bias=y[h];
    for(int j=0;j<d;j++)m->bias-=m->w[j]*s->t[id[j]].v[h];
    return 1;
}
/* Inconsistent prefixes are certificates of failure. A deficient prefix
   can have several solutions, so retry the full system on disagreement. */
static int gpd_solve(gpd_ctx *s,const int *rows,int n,const int *id,int d,gpd_fit *m){
    int end=n<d+5?n:d+5;
    if(!gpd_linear(s,rows,end,id,d,m))return 0;
    for(int i=end;i<n;i++){
        int r=rows?rows[i]:i;
        gpd_u v=m->bias;
        for(int j=0;j<d;j++)v+=s->t[id[j]].v[r]*m->w[j];
        if(v!=s->f->y[r])return gpd_linear(s,rows,n,id,d,m);
    }
    return 1;
}
static void gpd_try(gpd_ctx *s,const int *id,int d){
    gpd_fit m;
    if(gpd_solve(s,NULL,s->f->n,id,d,&m)){
        GbGuess g;g.n=0;
        int root=gpd_build(s,&g,&m);
        gpd_keep(s,&g,root);
    }
}
/* Two columns and an intercept must give coplanar triples (u,v,y).
   Test this before paying for elimination. No division, even on ties. */
static int gpd_plane(gpd_ctx *s,int a,int b){
    const gpd_u *u=s->t[a].v,*v=s->t[b].v,*y=s->f->y;
    gpd_u x=u[1]-u[0],z=v[1]-v[0],w=y[1]-y[0];
    gpd_u l=u[2]-u[0],m=v[2]-v[0],r=y[2]-y[0];
    gpd_u A=z*r-w*m,B=w*l-x*r,C=x*m-z*l;
    for(int i=3;i<s->f->n && i<8;i++)
        if(A*(u[i]-u[0])+B*(v[i]-v[0])+C*(y[i]-y[0]))return 0;
    return 1;
}
static void gpd_split(gpd_ctx *s,int j,const int *id,int d){
    int part[2][96],n[2]={0,0};
    for(int i=0;i<s->f->n;i++){
        int b=s->t[j].v[i]!=0;
        part[b][n[b]++]=i;
    }
    gpd_fit l,r;
    if(!n[0] || !n[1] || !gpd_solve(s,part[0],n[0],id,d,&l)
                      || !gpd_solve(s,part[1],n[1],id,d,&r))return;
    GbGuess g;g.n=0;
    int a=gpd_emit(s,&g,j);
    int b=gpd_build(s,&g,&r);
    int c=gpd_build(s,&g,&l);
    gpd_keep(s,&g,gpd_node(&g,GP_IF,a,b,c,0));
}
static void gpd_wrap(gpd_ctx *s,int j,gpd_u hi){
    const gpd_u *x=s->t[j].v,*y=s->f->y;
    int n=s->f->n;
    gpd_u mask=0,change=0;
    for(int i=1;i<n;i++)change|=x[i]^x[0];
    for(int i=1;i<n;i++)mask|=y[i]^y[0];
    if(mask==change)mask=UINT32_MAX;
    gpd_u flip=y[0]^(mask&x[0]);
    int i=1;
    for(;i<n;i++)if(((x[i]&mask)^flip)!=y[i])break;
    if(i==n){
        GbGuess g;g.n=0;
        int a=gpd_emit(s,&g,j);
        if(mask!=UINT32_MAX)a=gpd_node(&g,GP_AND,a,gpd_lit(&g,mask),0,0);
        if(flip)a=gpd_node(&g,GP_XOR,a,gpd_lit(&g,flip),0,0);
        gpd_keep(s,&g,a);
    }
    if(hi>=128)return;
    int h=1;
    while(h<n && x[h]==x[0])h++;
    if(h==n)return;
    for(gpd_u k=hi+1;k<=hi+12 && k<=128;k++){
        if(k<2)continue;
        for(gpd_u a=1;a<k && a<=32;a++){
            gpd_u b=(y[0]+k-((a*x[0])%k))%k;
            if((a*x[h]+b)%k!=y[h])continue;
            for(i=0;i<n;i++)if((a*x[i]+b)%k!=y[i])break;
            if(i!=n)continue;
            GbGuess g;g.n=0;
            int v=gpd_emit(s,&g,j);
            if(a!=1)v=gpd_node(&g,GP_MUL,v,gpd_lit(&g,a),0,0);
            if(b)v=gpd_node(&g,GP_ADD,v,gpd_lit(&g,b),0,0);
            gpd_keep(s,&g,gpd_node(&g,GP_MOD,v,gpd_lit(&g,k),0,0));
            return;
        }
    }
}
static int gp_d(const GbFacts *f,GbGuess *g){
    gpd_ctx mem,*s=&mem;
    s->f=f;s->out=g;s->n=0;s->score=100000;
    int id[gpd_terms],d=f->arity;
    for(int i=0;i<d;i++)id[i]=gpd_add(s,GP_ARG,0,-1,(gpd_u)i,0);
    gpd_try(s,id,d);
    if(s->score<=18)return 1;
    int q=d;
    for(int i=0;i<d;i++)for(int j=i;j<d;j++)
        id[q++]=gpd_add(s,GP_MUL,i,j,0,0);
    gpd_try(s,id,q);
    for(int i=0;i<d;i++){
        for(int j=0;j<i;j++){
            for(int op=GP_AND;op<=GP_XOR;op++)gpd_add(s,op,i,j,0,0);
            gpd_add(s,GP_LT,j,i,0,0);
            int a=gpd_add(s,GP_LT,i,j,0,0);
            gpd_add(s,GP_IF,a,i,0,j);
            gpd_add(s,GP_IF,a,j,0,i);
            int b=gpd_add(s,GP_SUB,i,j,0,0);
            int c=gpd_add(s,GP_SUB,j,i,0,0);
            gpd_add(s,GP_IF,a,c,0,b);
            gpd_add(s,GP_ADD,i,j,0,0);
            gpd_add(s,GP_EQ,i,j,0,0);
        }
        for(gpd_u k=2;k<=24 && k<f->dim[i];k++){
            gpd_add(s,GP_MOD,i,-1,k,0);
            gpd_add(s,GP_DIV,i,-1,k,0);
        }
    }
    int basic=s->n;
    for(int j=q;j<basic;j++){
        if(s->t[j].op==GP_MOD && s->t[j].k<=12){
            gpd_add(s,GP_EQ,j,-1,0,0);
            if(s->t[j].k>2)gpd_add(s,GP_EQ,j,-1,1,0);
        }
    }
    for(int j=q;j<basic;j++){
        if(s->t[j].op!=GP_ADD)continue;
        for(gpd_u k=2;k<=8;k++)gpd_add(s,GP_DIV,j,-1,k,0);
        int count=0;
        for(int i=0;i<f->n && count<16;i++){
            gpd_u k=s->t[j].v[i];
            int l=0;
            while(l<i && s->t[j].v[l]!=k)l++;
            if(l==i && k){gpd_add(s,GP_LT,j,-1,k,0);count++;}
        }
    }
    int cuts=s->n;
    for(int i=0;i<d;i++)for(int j=0;j<f->n;j++){
        gpd_u k=f->x[j][i];
        int l=0;
        while(l<j && f->x[l][i]!=k)l++;
        if(l==j){
            if(k)gpd_add(s,GP_LT,i,-1,k,0);
            gpd_add(s,GP_EQ,i,-1,k,0);
        }
    }
    gpd_u hi=0;
    for(int i=0;i<f->n;i++)if(hi<f->y[i])hi=f->y[i];
    for(int j=0;j<basic;j++){
        int op=s->t[j].op;
        if(op==GP_ARG || op==GP_ADD || op==GP_MUL || op==GP_XOR ||
           op==GP_SUB || (op==GP_DIV && hi<32))gpd_wrap(s,j,hi);
    }
    for(int j=d;j<s->n;j++){
        id[d]=j;
        gpd_try(s,id+d,1);
        gpd_try(s,id,d+1);
        if(s->score<=18)break;
    }
    /* Fit a small modular projection. The first observation fixes
       the intercept, and each subsequent row can veto a slope pair. */
    if(s->score>32 && hi>0 && hi<64){
        for(int j=1;j<d;j++)for(int l=0;l<j;l++){
            const gpd_u *x=s->t[j].v,*z=s->t[l].v;
            for(gpd_u k=hi+1;k<=hi+6;k++)
            for(gpd_u a=1;a<k && a<=12;a++)
            for(gpd_u b=1;b<k && b<=12;b++){
                gpd_u off=(f->y[0]+k-(a*x[0]+b*z[0])%k)%k;
                int r=1;
                while(r<f->n && (a*x[r]+b*z[r]+off)%k==f->y[r])r++;
                if(r<f->n)continue;
                gpd_fit fit={2,{j,l},{a,b},off};
                GbGuess tmp;tmp.n=0;
                int v=gpd_build(s,&tmp,&fit);
                gpd_keep(s,&tmp,gpd_node(&tmp,GP_MOD,v,gpd_lit(&tmp,k),0,0));
            }
        }
    }
    if(s->score>30){
        for(int j=d;j<s->n;j++){
            int op=s->t[j].op;
            if(op==GP_LT || op==GP_EQ || (op==GP_MOD && s->t[j].k==2))
                gpd_split(s,j,id,d);
        }
    }
    if(f->n>=4 && s->score>36){
        int budget=400;
        for(int a=d;a<s->n && budget>0;a++){
            if(a>=basic && s->t[a].op!=GP_LT)continue;
            for(int b=d;b<a && budget>0;b++){
                if(b>=basic && s->t[b].op!=GP_LT)continue;
                if(!gpd_plane(s,a,b))continue;
                int pair[]={a,b};
                gpd_try(s,pair,2);
                budget--;
            }
        }
    }
    if(s->score>48 && f->n>d+2){
        int budget=440;
        for(int a=cuts;a<s->n && budget>0;a++){
            if(s->t[a].op!=GP_LT)continue;
            for(int b=cuts;b<a && budget>0;b++){
                if(s->t[b].op!=GP_LT)continue;
                id[d]=a;id[d+1]=b;
                gpd_try(s,id,d+2);
                budget--;
            }
        }
    }
    return g->n!=0;
}
#endif
