#ifndef gpk_header
#define gpk_header
#include "contract.h"

/* Integer projections, with an independently learned affine function on
   either side. All fitting arithmetic is in the same ring as the VM. */
typedef struct { uint32_t b[15][16]; unsigned mask; } gpk_sys;
typedef struct { uint32_t c[15]; } gpk_plane;
typedef struct {
    const GbFacts *f;
    GbGuess *out;
    int d, price, binary, u[15], v[15], op[15];
    uint32_t row[96][16];
} gpk_ctx;

static uint32_t gpk_inv(uint32_t x) {
    uint32_t y=x;
    for(int i=0;i<4;i++) y*=2u-x*y;
    return y;
}
/* Keep a triangular system. A more divisible pivot can be replaced by a
   less divisible one; reduce the displaced equation as the next row. */
static int gpk_push(gpk_sys *s,const uint32_t *x,uint32_t y,int n) {
    uint32_t a[16];
    memcpy(a,x,n*sizeof *a); a[n]=y;
    for(int j=0;j<n;j++) if(a[j]) {
        uint32_t *b=s->b[j], bit=1u<<j, t=a[j]&-a[j];
        if(!(s->mask&bit) || t<b[j]) {
            uint32_t m=gpk_inv(a[j]/t);
            int had=(s->mask&bit)!=0;
            for(int k=j;k<=n;k++) {
                uint32_t w=had?b[k]:0;
                b[k]=a[k]*m; a[k]=w;
            }
            s->mask|=bit;
            if(!had) return 1;
        }
        uint32_t h=a[j]/b[j];
        for(int k=j+1;k<=n;k++) a[k]-=b[k]*h;
    }
    return !a[n];
}
static int gpk_solve(const gpk_sys *s,int n,gpk_plane *r) {
    for(int j=n-1;j>=0;j--) {
        r->c[j]=0;
        if(!(s->mask&(1u<<j))) continue;
        const uint32_t *b=s->b[j];
        uint32_t z=b[n];
        for(int i=j+1;i<n;i++) z-=b[i]*r->c[i];
        if(z&(b[j]-1)) return 0;
        uint32_t q=z/b[j];
        r->c[j]=(z>>31)?q-(UINT32_MAX/b[j]+1u):q;
    }
    return 1;
}
static int gpk_fit(const gpk_ctx *s,const int *idx,int n,int p,gpk_plane *r) {
    gpk_sys t; t.mask=0;
    for(int i=0;i<n;i++) {
        int j=idx?idx[i]:i;
        if(!gpk_push(&t,s->row[j],s->f->y[j],p)) return 0;
    }
    return gpk_solve(&t,p,r);
}
static int gpk_leaf(GbGuess *g,int op,uint32_t x) {
    for(int i=0;i<g->n;i++)
        if(g->node[i].op==op && g->node[i].imm==x) return i;
    return op==GP_ARG?gp_arg(g,(int)x):gp_lit(g,x);
}
static int gpk_bin(GbGuess *g,int op,int a,int b) {
    if(a<0 || b<0) return -1;
    for(int i=0;i<g->n;i++) {
        const GbNode *p=g->node+i;
        if(p->op==op && p->a==a && p->b==b) return i;
    }
    return gp_op(g,op,a,b,0);
}
static int gpk_sum(GbGuess *g,int a,int b,uint32_t k) {
    int neg=(k>>31) && a>=0;
    if(neg) k=-k;
    if(k!=1) b=gpk_bin(g,GP_MUL,b,gpk_leaf(g,GP_LIT,k));
    return a<0?b:gpk_bin(g,neg?GP_SUB:GP_ADD,a,b);
}
static int gpk_expr(const gpk_ctx *s,GbGuess *g,const gpk_plane *r,int p) {
    int a=-1;
    for(int j=1;j<p;j++) if(r->c[j] && !(r->c[j]>>31)) {
        int b=gpk_leaf(g,GP_ARG,s->u[j]);
        if(s->op[j]) b=gpk_bin(g,s->op[j],b,gpk_leaf(g,GP_ARG,s->v[j]));
        a=gpk_sum(g,a,b,r->c[j]);
    }
    if(r->c[0]) {
        int sub=(r->c[0]>>31) && a>=0;
        int c=gpk_leaf(g,GP_LIT,sub?-r->c[0]:r->c[0]);
        a=a<0?c:gpk_bin(g,sub?GP_SUB:GP_ADD,a,c);
    }
    for(int j=1;j<p;j++) if(r->c[j]>>31) {
        int b=gpk_leaf(g,GP_ARG,s->u[j]);
        if(s->op[j]) b=gpk_bin(g,s->op[j],b,gpk_leaf(g,GP_ARG,s->v[j]));
        a=gpk_sum(g,a,b,r->c[j]);
    }
    return a<0?gpk_leaf(g,GP_LIT,0):a;
}
typedef struct { int w[4], op, i, j; } gpk_dir;
static int gpk_project(GbGuess *g,const gpk_dir *h,int d,int sign) {
    if(h->op && sign>0) {
        int x=gpk_leaf(g,GP_ARG,h->i), y=gpk_leaf(g,GP_ARG,h->j);
        return gpk_bin(g,h->op,x,y);
    }
    int r=-1;
    for(int i=0;i<d;i++) {
        int w=h->w[i]*sign;
        if(w>0) r=gpk_sum(g,r,gpk_leaf(g,GP_ARG,i),w);
    }
    return r;
}
static int gpk_pred(GbGuess *g,const gpk_dir *h,int d,int cut,int eq) {
    int l=gpk_project(g,h,d,1),r=h->op?-1:gpk_project(g,h,d,-1);
    if(cut<0) l=gpk_bin(g,GP_ADD,l,gpk_leaf(g,GP_LIT,-cut));
    if(cut>0 || r<0) {
        int t=gpk_leaf(g,GP_LIT,cut>0?cut:0);
        r=r<0?t:gpk_bin(g,GP_ADD,r,t);
    }
    return gpk_bin(g,eq?GP_EQ:GP_LT,l,r);
}
static int gpk_penalty(const gpk_plane *r,int p) {
    int score=0;
    for(int i=0;i<p;i++) {
        uint32_t a=r->c[i]; if(a>>31) a=-a;
        score+=(a>1)+(a>8)+(a>128)*2+(a>65535)*8;
    }
    return score;
}
static void gpk_offer(gpk_ctx *s,const gpk_dir *h,int cut,int eq,
                      const gpk_plane *a,const gpk_plane *b,int p) {
    GbGuess g; g.n=0;
    int score=gpk_penalty(a,p);
    if(!h) {
        int root=gpk_expr(s,&g,a,p); if(root!=g.n-1) return;
    } else {
        if(!memcmp(a->c,b->c,p*sizeof(uint32_t))) return;
        int test=gpk_pred(&g,h,s->d,cut,eq);
        int left=gpk_expr(s,&g,a,p), right=gpk_expr(s,&g,b,p);
        if(test<0 || left<0 || right<0 || gp_op(&g,GP_IF,test,left,right)<0) return;
        score+=gpk_penalty(b,p);
    }
    score+=g.n*8;
    if(score<s->price) {
        s->price=score;
        s->out->n=g.n;
        memcpy(s->out->node,g.node,g.n*sizeof *g.node);
    }
}
/* Test periodic and staircase responses on short nonnegative projections.
   A nonzero difference fixes the scale up to the power of two it contains.
   Refit only when another row supplies more low bits. */
static void gpk_steps(gpk_ctx *s,const gpk_dir *h,const int *z,int high) {
    const GbFacts *f=s->f;
    for(int m=2;m<=high && m<=32;m++) for(int op=GP_MOD;op<=GP_DIV;op++) {
        uint32_t start=op==GP_MOD?z[0]%m:z[0]/m;
        uint32_t scale=0,unit=0;
        int i;
        for(i=1;i<f->n;i++) {
            uint32_t x=(uint32_t)(op==GP_MOD?z[i]%m:z[i]/m)-start;
            uint32_t y=f->y[i]-f->y[0];
            if(x*scale==y && (!x || (unit && (x&-x)>=unit))) continue;
            uint32_t bit=x&-x;
            if(!x || (unit && bit>=unit) || (y&(bit-1))) break;
            uint32_t mask=UINT32_MAX/bit;
            uint32_t next=(y/bit)*gpk_inv(x/bit)&mask;
            /* A stronger equation must preserve every previously fixed bit. */
            if(unit && ((next^scale)&(UINT32_MAX/unit))) break;
            unit=bit; scale=next;
            if(scale>(mask>>1)) scale|=~mask;
        }
        if(i!=f->n || !scale) continue;
        GbGuess g;g.n=0;
        int a=gpk_project(&g,h,s->d,1);
        a=gpk_bin(&g,op,a,gpk_leaf(&g,GP_LIT,m));
        uint32_t base=f->y[0]-scale*start;
        int c=base?gpk_leaf(&g,GP_LIT,base):-1;
        int root=gpk_sum(&g,c,a,scale);
        int price=g.n*8+(m>8)+(scale>32);
        if(root==g.n-1 && price<s->price) {
            s->price=price;s->out->n=g.n;
            memcpy(s->out->node,g.node,g.n*sizeof *g.node);
        }
    }
}
static void gpk_split(gpk_ctx *s,const gpk_dir *h) {
    const GbFacts *f=s->f;
    int id[96],z[96],raw[96],n=f->n,p=s->d+1;
    int low=100000,high=-100000,steps=!h->op;
    for(int i=0;i<s->d;i++) if(h->w[i]<0) steps=0;
    for(int k=0;k<n;k++) {
        const uint32_t *x=f->x[k];
        int a=0;
        if(h->op) {
            uint32_t l=x[h->i],r=x[h->j];
            a=(int)(h->op==GP_MUL?l*r:h->op==GP_XOR?l^r:h->op==GP_AND?l&r:l|r);
        } else for(int i=0;i<s->d;i++) a+=h->w[i]*(int)x[i];
        if(a<low) low=a;
        if(a>high) high=a;
        raw[k]=a;
    }
    if(low==high) return;
    if(steps && (!s->binary || n<16)) gpk_steps(s,h,raw,high);
    if(s->binary) {
        int mn[2]={high,high},mx[2]={low,low};
        gpk_plane v[2]={0};
        for(int k=0;k<n;k++) {
            int b=f->y[k]!=f->y[0];
            if(raw[k]<mn[b]) mn[b]=raw[k];
            if(raw[k]>mx[b]) mx[b]=raw[k];
            v[b].c[0]=f->y[k];
        }
        for(int j=0;j<2;j++) {
            if(mx[j]<mn[1-j]) {
                int cut=mx[j]<0 && mn[1-j]>=0?0:mn[1-j];
                gpk_offer(s,h,cut,0,&v[j],&v[1-j],p);
            } else if(mx[j]==mn[j]) {
                int k=0;
                while(k<n && (raw[k]!=mn[j] || f->y[k]==v[j].c[0])) k++;
                if(k==n) gpk_offer(s,h,mn[j],1,&v[j],&v[1-j],p);
            }
        }
        if(n>=16 || s->price<=72) return;
    }
    if(n>=24 && high-low<256) {
        int cnt[257]={0};
        for(int k=0;k<n;k++) cnt[raw[k]-low+1]++;
        for(int k=1;k<=high-low;k++) cnt[k]+=cnt[k-1];
        for(int k=0;k<n;k++) {int j=cnt[raw[k]-low]++;id[j]=k;z[j]=raw[k];}
    } else for(int k=0;k<n;k++) {
        int j=k;
        while(j && z[j-1]>raw[k]) {z[j]=z[j-1];id[j]=id[j-1];j--;}
        z[j]=raw[k];id[j]=k;
    }
    /* Inconsistent prefixes stay inconsistent. Intersect the feasible
       prefix/suffix lengths before materializing any candidate. */
    gpk_sys t; t.mask=0;
    int hi=0,lo=n;
    while(hi<n && gpk_push(&t,s->row[id[hi]],f->y[id[hi]],p)) hi++;
    t.mask=0;
    while(lo>0 && gpk_push(&t,s->row[id[lo-1]],f->y[id[lo-1]],p)) lo--;
    gpk_plane a,b;
    for(int k=lo?lo:1;k<=hi && k<n;k++) if(z[k-1]!=z[k]) {
        if(!gpk_fit(s,id,k,p,&a) || !gpk_fit(s,id+k,n-k,p,&b)) continue;
        int cut=z[k-1]<0 && z[k]>=0?0:z[k];
        gpk_offer(s,h,cut,0,&a,&b,p);
    }
    /* An exceptional level set must participate in both contradictions. */
    if(hi<n && lo && z[hi]>=z[lo-1]) {
        int alt[96];
        for(int k=0;k<n;) {
            int j=k+1;
            while(j<n && z[j]==z[k]) j++;
            if(k && j<n && k<=hi && j>=lo) {
                memcpy(alt,id,k*sizeof(int));
                memcpy(alt+k,id+j,(n-j)*sizeof(int));
                if(gpk_fit(s,alt,n-j+k,p,&b) && gpk_fit(s,id+k,j-k,p,&a))
                    gpk_offer(s,h,z[k],1,&a,&b,p);
            }
            k=j;
        }
    }
}
static int gp_k(const GbFacts *f,GbGuess *g) {
    gpk_ctx s={0}; s.f=f;s.out=g;s.d=f->arity;s.price=100000;
    int d=s.d,n=f->n,p=d+1;
    g->n=0;
    for(int j=1;j<=d;j++) s.u[j]=j-1;
    for(int i=0;i<n;i++) {
        s.row[i][0]=1;
        for(int j=0;j<d;j++) s.row[i][j+1]=f->x[i][j];
    }
    gpk_plane r;
    if(gpk_fit(&s,NULL,n,p,&r)) {
        gpk_offer(&s,NULL,0,0,&r,NULL,p);
        return g->n!=0;
    }
    int second=-1;
    s.binary=1;
    for(int i=1;i<n;i++) if(f->y[i]!=f->y[0]) {
        if(second<0) second=i;
        else if(f->y[second]!=f->y[i]) {s.binary=0;break;}
    }
    int q=p;
    for(int i=0;i<d;i++) for(int j=i;j<d;j++) {
        s.u[q]=i;s.v[q]=j;s.op[q]=GP_MUL;
        for(int k=0;k<n;k++) s.row[k][q]=f->x[k][i]*f->x[k][j];
        q++;
    }
    if(gpk_fit(&s,NULL,n,q,&r)) gpk_offer(&s,NULL,0,0,&r,NULL,q);
    for(int i=0;i<d;i++) if(f->dim[i]>1) {
        gpk_dir h={{0},0,0,0}; h.w[i]=1;
        gpk_split(&s,&h);
        for(int j=i+1;j<d;j++) if(f->dim[j]>1) {
            for(int op=GP_MUL;op<=GP_XOR;op++) {
                h.op=op;h.i=i;h.j=j;
                gpk_split(&s,&h);
                s.op[p]=op;s.u[p]=i;s.v[p]=j;
                for(int k=0;k<n;k++) {
                    uint32_t x=f->x[k][i],y=f->x[k][j];
                    s.row[k][p]=op==GP_MUL?x*y:op==GP_XOR?x^y:op==GP_AND?x&y:x|y;
                }
                if(gpk_fit(&s,NULL,n,p+1,&r)) gpk_offer(&s,NULL,0,0,&r,NULL,p+1);
            }
            h.op=0;
            for(int a=1;a<=6;a++) for(int b=1;b<=6;b++) {
                int m=a,l=b;
                while(l) {int t=m%l;m=l;l=t;}
                if(m!=1) continue;
                h.w[i]=a;h.w[j]=b;gpk_split(&s,&h);
                h.w[j]=-b;gpk_split(&s,&h);
            }
            h.w[j]=0;h.w[i]=1;
        }
    }
    if(d>=3) for(int code=1;code<(d==3?27:81);code++) {
        gpk_dir h={{0},0,0,0}; int v=code,c=0;
        for(int i=0;i<d;i++,v/=3) {
            int a=v%3; if(!a) continue;
            if((!c && a==2) || f->dim[i]==1) {c=0;break;}
            h.w[i]=a==2?-1:1;c++;
        }
        if(c>=3) gpk_split(&s,&h);
    }
    return g->n!=0;
}
#endif
