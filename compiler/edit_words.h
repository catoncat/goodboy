// A word a1..ak denotes the sum, over increasing k-tuples of positions,
// of a1(xs[i1]) * ... * ak(xs[ik]). Each letter is an arbitrary pure map.
// A term also has factors for surrounding binders not yet summed. Closing
// one binder appends its letter AFTER every position in its strict prefix.
enum { EW_LEN=12, EW_COUNT=128, EW_FUEL=8192 };
typedef struct EwTerm {
    HExpr *word[EW_LEN], *free[H_DEPTH+1];
    int n;
    uint32_t coeff;
    struct EwTerm *next;
} EwTerm;

typedef struct {
    HExpr *word[EW_LEN];
    int op, n;
} EwSlot;
typedef struct {
    int n, failed, fuel, overlaps, expand, forest;
    EwSlot slots[EW_COUNT];
} EwPlan;

// Return the sole free variable, zero for constants, -1 for a sum or a
// mixture. This keeps local bit operations opaque instead of distributing.
static int ew_scope(HExpr *e) {
    if(e->op==H_VAR)return (int)e->id;
    if(e->op==H_CONST)return 0;
    if(e->op>=H_SUM)return -1;
    int a=ew_scope(e->left),b=ew_scope(e->right);
    return !a?b:!b || a==b?a:-1;
}
static HExpr *ew_product(EwPlan *p,HExpr *a,HExpr *b) {
    if(!a)return b;
    if(!b)return a;
    if(a->size+b->size>=H_BUDGET || a->depth>=GB_DEPTH-1 || b->depth>=GB_DEPTH-1) {
        p->failed=1;
        return NULL;
    }
    return hmake(H_MUL,a,b);
}
static void ew_save(EwPlan *p,EwTerm **out,const EwTerm *src) {
    if(!src->coeff || p->failed)return;
    if(++p->fuel>EW_FUEL){p->failed=1;return;}
    for(EwTerm *t=*out;t;t=t->next) {
        if(t->n==src->n && !memcmp(t->word,src->word,t->n*sizeof *t->word)
           && !memcmp(t->free,src->free,sizeof t->free)) {
            t->coeff+=src->coeff;
            return;
        }
    }
    EwTerm *t=take(sizeof *t);
    *t=*src;t->next=*out;*out=t;
}
// Each pair of tuples has exactly one merge path. The third branch matters:
// the two *independent* sums can select the very same prefix position.
static void ew_weave(EwPlan *p,EwTerm **out,EwTerm *t,
                     EwTerm *a,int i,EwTerm *b,int j) {
    if(p->failed)return;
    if(++p->fuel>EW_FUEL){p->failed=1;return;}
    if(i==a->n && j==b->n){ew_save(p,out,t);return;}
    if(t->n==EW_LEN){p->failed=1;return;}
    int k=t->n++;
    if(i<a->n) {
        t->word[k]=a->word[i];
        ew_weave(p,out,t,a,i+1,b,j);
    }
    if(j<b->n) {
        t->word[k]=b->word[j];
        ew_weave(p,out,t,a,i,b,j+1);
    }
    if(i<a->n && j<b->n && !p->failed) {
        p->overlaps++;
        t->word[k]=ew_product(p,a->word[i],b->word[j]);
        ew_weave(p,out,t,a,i+1,b,j+1);
    }
    t->n=k;
}
// The alternative representation packs a list of subtree roots into
// interned nodes. They are data internal to the planner, never source IR.
static HExpr *ew_pack(EwPlan *p,int tag,HExpr *a,HExpr *b) {
    if(!a || a->size+(b?b->size:0)>=H_BUDGET ||
       a->depth>=GB_DEPTH-1 || (b && b->depth>=GB_DEPTH-1)) {
        p->failed=1;return NULL;
    }
    return hnew(tag,0,a,b);
}
static HExpr *ew_root(EwPlan *p,HExpr *w,HExpr **kids,int n) {
    HExpr *forest=NULL;
    for(int i=n;i-->0;)forest=ew_pack(p,H_PRODUCT,kids[i],forest);
    return ew_pack(p,H_SUM,w,forest);
}
static EwTerm *ew_terms(EwPlan *p,HExpr *e) {
    if(p->failed)return NULL;
    int d=ew_scope(e);
    if(p->expand && (e->op==H_ADD || e->op==H_SUB || e->op==H_MUL))d=-1;
    EwTerm *out=NULL;
    if(d>=0) {
        EwTerm t={.coeff=1};
        if(d)t.free[d]=hrename(e,(uint32_t)d,0);
        else if(e->op==H_CONST)t.coeff=e->id;
        else t.free[0]=e;
        ew_save(p,&out,&t);
    } else if(e->op==H_SUM) {
        EwTerm *a=ew_terms(p,e->left);
        for(EwTerm *t=a;t && !p->failed;t=t->next) {
            if(!p->forest && t->n>=EW_LEN){p->failed=1;break;}
            HExpr *x=t->free[e->id];
            // Pure constant expressions without binders can be evaluated on
            // any selected event. They may not be dropped when summing 1.
            x=ew_product(p,x,t->free[0]);
            if(!x)x=hconst(1);
            if(p->forest) {
                t->word[0]=ew_root(p,x,t->word,t->n);
                t->n=1;
            } else t->word[t->n++]=x;
            t->free[0]=NULL;t->free[e->id]=NULL;
            ew_save(p,&out,t);
        }
    } else if(e->op==H_ADD || e->op==H_SUB || e->op==H_MUL) {
        EwTerm *a=ew_terms(p,e->left),*b=ew_terms(p,e->right);
        if(e->op!=H_MUL) {
            out=a;
            for(;b && !p->failed;b=b->next) {
                if(e->op==H_SUB)b->coeff=0u-b->coeff;
                ew_save(p,&out,b);
            }
        } else {
            for(;a && !p->failed;a=a->next)for(EwTerm *q=b;q && !p->failed;q=q->next) {
                EwTerm t={.coeff=a->coeff*q->coeff};
                if(!t.coeff)continue;
                for(int i=0;i<=H_DEPTH;i++)t.free[i]=ew_product(p,a->free[i],q->free[i]);
                if(p->forest) {
                    if(a->n+q->n>EW_LEN){p->failed=1;break;}
                    if(a->n && q->n)++p->overlaps;
                    for(int k=0;k<a->n;k++)t.word[t.n++]=a->word[k];
                    for(int k=0;k<q->n;k++)t.word[t.n++]=q->word[k];
                    ew_save(p,&out,&t);
                } else ew_weave(p,&out,&t,a,0,q,0);
            }
        }
    } else p->failed=1;
    return out;
}

// Close only under nonempty contiguous cuts. A prefix alone would suffice
// for appends, but a replacement can be to either side of this segment.
static int ew_slot(EwPlan *p,int op,HExpr **word,int n) {
    for(int i=0;i<p->n;i++) {
        EwSlot *s=p->slots+i;
        if(s->n==n && s->op==op && !memcmp(s->word,word,n*sizeof *word))return i;
    }
    if(n<1 || n>EW_LEN || p->n==EW_COUNT){p->failed=1;return 0;}
    EwSlot *s=p->slots+p->n;
    s->op=op;s->n=n;
    memcpy(s->word,word,n*sizeof *word);
    return p->n++;
}
static const char *ew_readout(EwPlan *p,HExpr *e) {
    if(p->failed)return "0u";
    if(e->op==H_CONST)return fmtstr("%uu",e->id);
    if(e->op==H_SUM) {
        EwTerm *t=ew_terms(p,e);
        const char *s="0u";
        for(;t && !p->failed;t=t->next) {
            if(!t->coeff)continue;
            for(int j=0;j<=H_DEPTH;j++)if(t->free[j])p->failed=1;
            for(int n=1;n<=t->n;n++)for(int i=0;i+n<=t->n;i++)
                ew_slot(p,H_SUM,t->word+i,n);
            int k=ew_slot(p,H_SUM,t->word,t->n);
            s=fmtstr("%s + %uu*p[%d]",s,t->coeff,k);
        }
        return fmtstr("(%s)",s);
    }
    if(e->op>H_SUM && e->op<=H_PARITY && ew_scope(e->left)>=0) {
        HExpr *letter=hrename(e->left,e->id,0);
        return fmtstr("p[%d]",ew_slot(p,e->op,&letter,1));
    }
    if(e->op>=H_ADD && e->op<=H_XOR) {
        const char *a=ew_readout(p,e->left);
        const char *b=ew_readout(p,e->right);
        return fmtstr("(%s %s %s)",a,hnames[e->op],b);
    }
    p->failed=1;
    return "0u";
}

static int ed_words(Decl *f,HExpr *source,int id,int *width) {
    EwPlan p={0};
    const char *read=ew_readout(&p,source);
    if(p.failed || !p.n)return 0;
    *width=p.n;
    gen("static void ed_empty%d(U *d){\n",id);
    for(int i=0;i<p.n;i++)gen("d[%d]=%du;\n",i,p.slots[i].op==H_PRODUCT);
    gen("}\nstatic void ed_leaf%d(U *d,U hx){\n",id);
    for(int i=0;i<p.n;i++) {
        EwSlot *s=p.slots+i;
        gen("d[%d]=%s;\n",i,s->n==1?hvalue(s->word[0],id):"0u");
    }
    gen("}\nstatic void ed_merge%d(U *d,const U *l,const U *r){\n",id);
    for(int i=0;i<p.n;i++) {
        EwSlot *s=p.slots+i;
        gen("d[%d]=%s",i,hcombine(s->op,fmtstr("l[%d]",i),fmtstr("r[%d]",i)));
        for(int cut=1;cut<s->n;cut++) {
            int a=ew_slot(&p,H_SUM,s->word,cut);
            int b=ew_slot(&p,H_SUM,s->word+cut,s->n-cut);
            if(p.failed || p.n!=*width)problem(f->name,"missing interval in edit plan");
            gen(" + l[%d]*r[%d]",a,b);
        }
        gen(";\n");
    }
    gen("}\nstatic U ed_read%d(const U *p){return %s;}\n",id,read);
    if(hexplain && hmode==H_DISCOVER) {
        fprintf(stderr,"edit %s: %d interval summaries, %d shared-position branches\n",f->name.s,p.n,p.overlaps);
        for(int i=0;i<p.n;i++) {
            EwSlot *s=p.slots+i;
            fprintf(stderr,"  p[%d] = %s",i,hnames[s->op]);
            for(int j=0;j<s->n;j++)fprintf(stderr," [%s]",hvalue(s->word[j],0));
            fputc('\n',stderr);
        }
        fprintf(stderr,"  read %s\n",read);
    }
    return 1;
}
