// For products of independent prefix sums, avoid enumerating all possible
// interleavings of the chosen positions. Retain the product as a forest.
// A tree B(w,F) = sum_i w(x_i) * F(xs[:i]), with F a product of trees.
// Split at L|R. If the root is in R, every child t contributes t(L|R[:i]).
// Expand only that split, then put the right factors under a new root.
// All other roots contribute B(w,F)(L). This is an identity for all L,R.
typedef struct EfCut {
    int nl,nr;
    unsigned char l[EW_LEN],r[EW_LEN];
    uint32_t c;
    struct EfCut *next;
} EfCut;
typedef struct {
    EwPlan *p;
    EfCut *cuts[EW_COUNT];
} EfForest;
static void ef_add(EwPlan *p,EfCut **out,EfCut t) {
    if(!t.c || p->failed)return;
    if(++p->fuel>EW_FUEL){p->failed=1;return;}
    for(EfCut *u=*out;u;u=u->next) {
        if(u->nl==t.nl && u->nr==t.nr && !memcmp(u->l,t.l,t.nl) && !memcmp(u->r,t.r,t.nr)) {
            u->c+=t.c;return;
        }
    }
    EfCut *q=take(sizeof *q); *q=t; q->next=*out; *out=q;
}
static void ef_insert(EwPlan *p,unsigned char *v,int *n,int x) {
    if(*n==EW_LEN){p->failed=1;return;}
    int i=(*n)++;
    while(i && v[i-1]>x){v[i]=v[i-1];--i;}
    v[i]=(unsigned char)x;
}
static int ef_slot(EwPlan *p,HExpr *tree) {
    return ew_slot(p,H_SUM,&tree,1);
}
static EfCut *ef_cuts(EfForest *forest,int slot) {
    EwPlan *p=forest->p;
    if(p->failed)return NULL;
    if(forest->cuts[slot])return forest->cuts[slot];
    HExpr *tree=p->slots[slot].word[0];
    EfCut *product=NULL;
    ef_add(p,&product,(EfCut){.c=1});
    for(HExpr *f=tree->right;f && !p->failed;f=f->right) {
        EfCut *child=ef_cuts(forest,ef_slot(p,f->left)), *next=NULL;
        for(EfCut *a=product;a && !p->failed;a=a->next) {
            for(EfCut *b=child;b && !p->failed;b=b->next) {
                EfCut t=*a;
                t.c*=b->c;
                for(int i=0;i<b->nl;i++)ef_insert(p,t.l,&t.nl,b->l[i]);
                for(int i=0;i<b->nr;i++)ef_insert(p,t.r,&t.nr,b->r[i]);
                ef_add(p,&next,t);
            }
        }
        product=next;
    }
    EfCut *out=NULL;
    ef_add(p,&out,(EfCut){.c=1,.nl=1,.l={(unsigned char)slot}});
    for(EfCut *q=product;q && !p->failed;q=q->next) {
        HExpr *kids[EW_LEN];
        for(int i=0;i<q->nr;i++)kids[i]=p->slots[q->r[i]].word[0];
        HExpr *root=ew_root(p,tree->left,kids,q->nr);
        if(p->failed)break;
        EfCut t=*q;
        t.nr=1;t.r[0]=(unsigned char)ef_slot(p,root);
        ef_add(p,&out,t);
    }
    forest->cuts[slot]=out;
    return out;
}
static void ef_refs(const char *array,const unsigned char *v,int n) {
    for(int i=0;i<n;i++)gen("*%s[%d]",array,(int)v[i]);
}
static int ed_forest(Decl *f,HExpr *src,int id,int *words) {
    EwPlan p={.forest=1};
    EfForest forest={.p=&p};
    EwTerm *terms=ew_terms(&p,src);
    if(p.failed || !p.overlaps)return 0;
    EfCut *read=NULL;
    for(EwTerm *t=terms;t && !p.failed;t=t->next) {
        for(int i=0;i<=H_DEPTH;i++)if(t->free[i])return 0;
        EfCut q={.c=t->coeff};
        for(int i=0;i<t->n;i++)ef_insert(&p,q.l,&q.nl,ef_slot(&p,t->word[i]));
        ef_add(&p,&read,q);
    }
    // Processing a cut can itself discover a smaller tree. Only the root
    // functions used by the final readout or a cut get cache slots.
    for(int i=0;i<p.n && !p.failed;i++)ef_cuts(&forest,i);
    if(p.failed || !p.n)return 0;
    *words=p.n;
    gen("static void ed_empty%d(U *d){for(int i=0;i<%d;i++)d[i]=0u;}\n",id,p.n);
    gen("static void ed_leaf%d(U *d,U hx){\n",id);
    for(int i=0;i<p.n;i++) {
        HExpr *tree=p.slots[i].word[0];
        gen("d[%d]=%s;\n",i,tree->right?"0u":hvalue(tree->left,id));
    }
    gen("}\nstatic void ed_merge%d(U *d,const U *l,const U *r){\n",id);
    for(int i=0;i<p.n;i++) {
        gen("d[%d]=0u",i);
        for(EfCut *t=forest.cuts[i];t;t=t->next) {
            gen("+%uu",t->c);ef_refs("l",t->l,t->nl);ef_refs("r",t->r,t->nr);
        }
        gen(";\n");
    }
    gen("}\nstatic U ed_read%d(const U *p){return 0u",id);
    for(EfCut *t=read;t;t=t->next){gen("+%uu",t->c);ef_refs("p",t->l,t->nl);}
    gen(";}\n");
    if(hexplain)fprintf(stderr,"edit %s: split products of prefix sums, %d summaries\n",f->name.s,p.n);
    return 1;
}
