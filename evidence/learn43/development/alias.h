// Track the redundant operations of a search. One per-query audit log,
// explicitly reset before each task. Never read past logs at inference.
enum { NSLOT=4096,NCUT=2050,WS=10 };
typedef struct { char src[WS],dst[WS]; unsigned short hits; signed char proof; } Rel;
typedef struct { int n; unsigned short tab[NSLOT];Rel r[NCUT]; } Memory;
typedef struct {
    const Memory *db;
    unsigned short seen[NSLOT],n;
    int skipped,collisions;
    Rel log[NCUT];
} Trace;
static unsigned slot(const char *s){
    unsigned h=0;for(;*s;s++)h=h*131+(unsigned char)*s;
    return (h*2654435769u)>>(32-12);
}
static int indexof(const Memory *m,const char *s){
    unsigned h=slot(s);
    while(m->tab[h]&&strcmp(s,m->r[m->tab[h]-1].src))h=(h+1)&4095;
    return h;
}
static int prove(const char *a,const char *b){
    for(int x=-28;x<=28;x++)for(int y=-28;y<=28;y++){
        int ok=1;int64_t u=k_eval(a,x,y,&ok),v=k_eval(b,x,y,&ok);
        if(!ok||u!=v)return 0;
    }
    return 1;
}
static int certify(Memory *m,int limit) {
    int checked=0;
    for(int i=0;i<m->n&&checked<limit;i++){
        Rel *r=m->r+i;
        if(!r->proof&&r->hits>=2){r->proof=prove(r->src,r->dst)?1:-1;checked++;}
    }
    return checked;
}
static void digest_trace(Memory *m,const Trace *t) {
    for(int j=0;j<t->n;j++){
        const Rel *v=t->log+j;
        unsigned p=indexof(m,v->src);
        if(!m->tab[p]&&m->n<NCUT){
            m->r[m->n]=*v;m->tab[p]=++m->n;
        }else if(m->tab[p]){
            Rel *r=m->r+(m->tab[p]-1);
            if(r->proof)continue;
            if(!strcmp(r->dst,v->dst)){
                if(r->hits<60000)r->hits++;
            }else if(r->hits>1)r->hits--;
            else *r=*v;
        }
    }
#ifndef QUOTA
#define QUOTA 18
#endif
    certify(m,QUOTA);
}
static void trace_try(Trace *t,KSearch *e,const char *body,int l,int r,int keep){
    if(k_stop(e))return;
    if(!keep){k_try(e,body,l,r,0);return;}
    KTerm *a=e->terms+l,*b=e->terms+r,v;
    if(!k_join(v.expr,body,a->expr,b->expr)){e->tries++;return;}
    int brief=strlen(v.expr)<WS;
    if(brief&&t->db->n){
        int n=t->db->tab[indexof(t->db,v.expr)];
        if(n){
            const Rel *p=&t->db->r[n-1];
            if(p->proof==1){
                int has=t->seen[slot(p->dst)];
                if(has&&!strcmp(e->terms[has-1].expr,p->dst)){t->skipped++;return;}
            }
        }
    }
    int ok=1;e->tries++;
    for(int j=0;j<KEX;j++){
        v.v[j]=k_eval(body,a->v[j],b->v[j],&ok);
        if(!ok)return;
    }
    if(!memcmp(v.v,e->goal.v,sizeof v.v)){e->done=1;e->solution=v;return;}
    int hit=k_find(e,&v);
    if(hit>=0){
        const char *other=e->terms[hit].expr;
        if(brief && strlen(other)<WS && strcmp(other,v.expr)&&t->n<NCUT){
            Rel *rec=t->log+t->n++;
            strcpy(rec->src,v.expr);strcpy(rec->dst,other);rec->hits=1;rec->proof=0;
        }
        return;
    }
    e->terms[e->n]=v;e->slots[-1-hit]=++e->n;
    if(brief)t->seen[slot(v.expr)]=e->n;
}
static const char *const ops6[]={"*xy","+xy","-xy","-yx","mxy","nxy"};
static void pair6(Trace *t,KSearch *e,int i,int j){
    for(int k=0;k<6&&!k_stop(e);++k){
        if((i==j&&(k>1)) || ((i==2||j==2)&&k<2) || ((i==3||j==3)&&k==0))continue;
        trace_try(t,e,ops6[k],i,j,1);
    }
}
// Score each operand once. For min/max, a bit indexes a feasible partner.
// Intersect the bitsets for every row not already explained by this operand.
static void joins(Trace *t,KSearch *e,int end){
    int idx[2][64],cnt[2]={0},fac[64],nf=0;
    uint64_t conflicts[2][12]={{0}},present[2]={0};
    for(int i=0;i<end&&!k_stop(e);i++){
        e->tries++;
        int lt=0,gt=0,div=1,zero=0;
        KTerm want;
        for(int r=0;r<12;r++){
            int64_t u=e->terms[i].v[r],z=e->goal.v[r];
            if(u<z)lt|=1<<r;if(u>z)gt|=1<<r;
            if(!u){if(z)div=0;zero=1;}
            else if((z==INT64_MIN&&u==-1)||z%u)div=0;else want.v[r]=z/u;
        }
        if(div&&!zero&&!k_stop(e)){
            e->tries++;int p=k_find(e,&want);if(p>=0)trace_try(t,e,"*xy",i,p,0);
        }
        if(div && i!=2 && i!=3 && nf<40){
            if(zero)for(int j=0;j<nf&&!k_stop(e);j++)trace_try(t,e,"*xy",i,fac[j],0);
            fac[nf++]=i;
        }
        for(int k=0;k<2&&!k_stop(e);k++){
            if((k?lt:gt)||(lt|gt)==4095)continue;
            int mask=lt|gt;
            e->tries++;
            uint64_t avail=present[k];
            for(int j=mask;j;j&=j-1)avail &= ~conflicts[k][__builtin_ctz(j)];
            if(avail)trace_try(t,e,k?"nxy":"mxy",i,idx[k][__builtin_ctzll(avail)],0);
            if(cnt[k]<64){
                uint64_t bit=UINT64_C(1)<<cnt[k];present[k]|=bit;
                for(int j=mask;j;j&=j-1)conflicts[k][__builtin_ctz(j)]|=bit;
                idx[k][cnt[k]++]=i;
            }
        }
        k_demand(e,i);
    }
}
// Check an absolute-valued composite in one counted pass, rejecting at the
// first conflicting example. No separate score or intermediate column.
static void magnitude(KSearch *e,char op,int i,int j){
    if(k_stop(e))return;
    e->tries++;
    KTerm *a=e->terms+i,*b=e->terms+j;
    int ok=1;
    for(int r=0;r<12;r++){
        int64_t v=k_op(op,a->v[r],b->v[r],&ok);
        if(k_op('a',v,0,&ok)!=e->goal.v[r]||!ok)return;
    }
    char form[]={'a',op,'x','y',0};
    if(k_join(e->solution.expr,form,a->expr,b->expr))e->done=1;
}
static void ask(Trace *t,KSearch *e){
    for(int i=0;i<4;i++){
        KTerm t=e->terms[i];e->tries++;
        int p=k_find(e,&t);if(p<0)e->slots[-1-p]=i+1;e->n=i+1;
        if(!memcmp(t.v,e->goal.v,sizeof t.v)){e->solution=t;e->done=1;return;}
    }
    for(int i=0;i<4;i++)t->seen[slot(e->terms[i].expr)]=i+1;
    for(int i=0;i<2;i++)trace_try(t,e,"-0x",i,0,1);
    for(int i=0;i<4;i++){
        if(i<2)trace_try(t,e,"ax",i,0,1);
        for(int j=0;j<=i;j++)pair6(t,e,i,j);
    }
    int one=e->n;
    int nonneg=1;
    for(int r=0;r<12;r++)if(e->goal.v[r]<0)nonneg=0;
    for(int i=4;i<one&&!k_stop(e);i++){
        trace_try(t,e,"ax",i,0,1);
        for(int j=0;j<4;j++)pair6(t,e,i,j);
    }
    int two=e->n;
    if(nonneg){
        for(int i=one;i<two&&!k_stop(e);i++){
            for(int j=4;j<one&&j<14&&!k_stop(e);j++){
                magnitude(e,'-',i,j);
            }
        }
    }
    for(int i=4;i<one&&!k_stop(e);i++)for(int j=4;j<=i;j++)pair6(t,e,i,j);
    int base=e->n;
    for(int i=one;i<two&&!k_stop(e);i++)trace_try(t,e,"ax",i,0,1);
    if(nonneg){
        for(int r=0;r<2&&!k_stop(e);r++){
            int matches=0; e->tries++;
            for(int j=0;j<12;j++)matches+=llabs(e->terms[r].v[j])==e->goal.v[j];
            if(matches>=4)for(int u=two;u<base&&!k_stop(e);u++){
                magnitude(e,'m',u,r);magnitude(e,'n',u,r);
            }
        }
    }
    joins(t,e,e->n);
    for(int i=0;i<2&&!k_stop(e);i++){
        int old=e->n;
        trace_try(t,e,"-0ax",i,0,1);
        if(e->n>old)for(int j=0;j<2;j++)pair6(t,e,old,j);
    }
    for(int i=one;i<two&&!k_stop(e)&&e->tries<10700;i++){
        for(int j=0;j<4;j++)pair6(t,e,i,j);
    }
    for(int i=two;i<base&&!k_stop(e);i++)trace_try(t,e,"ax",i,0,1);
    joins(t,e,e->n);
    for(int i=one;i<two&&!k_stop(e);i++)
        for(int j=4;j<one&&!k_stop(e);j++){
            int before=e->n;pair6(t,e,i,j);
            for(int p=before;p<e->n&&!k_stop(e);p++)k_demand(e,p);
        }
}

static Trace work;
static void query(const Memory *m,KSearch *e){
    memset(&work,0,sizeof work);work.db=m;
    ask(&work,e);
}
static void update(Memory *m,const char *s,int pass,const int64_t *x,const int64_t *y,const int64_t *z){
    (void)s;(void)pass;(void)x;(void)y;(void)z;
    digest_trace(m,&work);
}
