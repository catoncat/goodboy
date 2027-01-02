// Proof kernel. Polynomial identity over Z/(2^32), with bit expressions and
// previously proved state reads as opaque atoms. It never samples a value.
enum { HP_TERMS=256,HP_FACTORS=32 };
typedef struct { uint32_t coefficient; int n; HExpr *atom[HP_FACTORS]; } HMono;
typedef struct { int n,fuel; HMono term[HP_TERMS]; } HPoly;
typedef struct HFactor { HExpr *expr; struct HFactor *rest; } HFactor;
static void hproof_add(HPoly *p,HMono *m) {
    if (!m->coefficient)return;
    for(int i=0;i<p->n;i++) {
        HMono *t=&p->term[i];
        if(t->n==m->n && !memcmp(t->atom,m->atom,m->n*sizeof(HExpr *))) {
            t->coefficient+=m->coefficient;
            return;
        }
    }
    if(p->n==HP_TERMS)problem(*at,"history polynomial term budget exhausted");
    p->term[p->n++]=*m;
}
static void hproof_expand(HPoly *p,HFactor *xs,HMono *m,int depth) {
    if(++p->fuel>32768 || depth>512)problem(*at,"history proof expansion limit");
    if(!xs) { hproof_add(p,m);return; }
    HExpr *e=xs->expr;
    HFactor a={e->left,xs->rest}, b={e->right,xs->rest};
    switch(e->op) {
        case H_ADD: case H_SUB: {
            hproof_expand(p,&a,m,depth+1);
            uint32_t c=m->coefficient;
            if(e->op==H_SUB)m->coefficient=0u-c;
            hproof_expand(p,&b,m,depth+1);m->coefficient=c;
            break;
        }
        case H_MUL:
            a.rest=&b;hproof_expand(p,&a,m,depth+1);break;
        case H_CONST: {
            uint32_t c=m->coefficient;m->coefficient*=e->id;
            if(m->coefficient)hproof_expand(p,xs->rest,m,depth+1);
            m->coefficient=c;break;
        }
        default: {
            int i=m->n;
            if(i==HP_FACTORS)problem(*at,"history proof degree limit");
            while(i && (uintptr_t)m->atom[i-1]>(uintptr_t)e) {
                m->atom[i]=m->atom[i-1];--i;
            }
            m->atom[i]=e;++m->n;
            hproof_expand(p,xs->rest,m,depth+1);
            --m->n;
            while(i<m->n) {m->atom[i]=m->atom[i+1];i++;}
        }
    }
}
static int hring_equal(HExpr *a,HExpr *b) {
    if(a==b)return 1;
    HPoly p={0}; HMono m={.coefficient=1};
    HFactor x={a,NULL},y={b,NULL};
    hproof_expand(&p,&x,&m,0);
    m.coefficient=UINT32_MAX;
    hproof_expand(&p,&y,&m,0);
    for(int i=0;i<p.n;i++)if(p.term[i].coefficient)return 0;
    return 1;
}
