// Instead of storing a summary at every split, ask whether a position only
// needs the length and global sums of the OTHER positions. Split local sums
// and products first, e.g. a*(b+1) becomes [a,b]+[a,1]. The 1 means a
// count on one side. A genuine mixed term must have its transposed partner
// with exactly the same coefficient, modulo 2^32. This sufficient condition
// avoids division by 2, which would be invalid for wrapping coefficients.
static int ed_tree_only;
static uint32_t ed_seed[GB_DECLS+1];
static int ed_moments[GB_DECLS+1];

static int ed_delta(Decl *f,HExpr *source) {
    EwPlan p={.expand=1};
    EwTerm *terms=ew_terms(&p,source);
    if(p.failed)return 0;
    int id=f->id,count=0,n=0;
    HExpr *one=hconst(1),*moments[32];
    uint32_t seed=0;
    for(EwTerm *t=terms;t;t=t->next) {
        if(!t->coeff)continue;
        if(t->n>2 || ++count>64)return 0;
        for(int i=0;i<=H_DEPTH;i++)if(t->free[i])return 0;
        if(!t->n)seed+=t->coeff;
        if(t->n!=2 || t->word[0]==one)continue;
        HExpr *a=t->word[0], *b=t->word[1];
        EwTerm *transpose=terms;
        while(transpose && !(transpose->n==2 && transpose->word[0]==b &&
              transpose->word[1]==a && transpose->coeff==t->coeff))transpose=transpose->next;
        if(b!=one && !transpose) {
            if(hexplain)fprintf(stderr,"edit %s: asymmetric pair, keep order\n",f->name.s);
            return 0;
        }
        int k=0;
        while(k<n && moments[k]!=a)++k;
        if(k==n) {
            if(n==32)return 0;
            moments[n++]=a;
        }
    }
    // m[0] is the observation, m[1..n] the inferred global sums. For a
    // deletion remove x from those sums before evaluating its contribution.
    // For an insertion evaluate first, then add x. A replacement composes
    // these two operations at the same gap, without changing other rows.
    gen("static inline void ed_adjust%d(U *m,U others,U i,U hx,int add){\n",id);
    for(int k=0;k<n;k++) {
        gen("U w%d=%s;if(!add)m[%d]-=w%d;\n",k,hvalue(moments[k],id),k+1,k);
    }
    gen("U delta=0u;\n");
    for(EwTerm *t=terms;t;t=t->next) {
        if(!t->coeff || !t->n)continue;
        HExpr *a=t->word[0];
        const char *side="1u";
        if(t->n==2) {
            HExpr *b=t->word[1];
            if(a==one) { side="i"; a=b; }
            else {
                int k=0;
                while(k<n && moments[k]!=a)++k;
                if(k==n)problem(f->name,"edit moment missing");
                if(b==one) {
                    // [a,1] also gains all prior a values when appending
                    // a new last position. For a middle replacement their
                    // common offset cancels between removal and insertion.
                    gen("delta+=%uu*m[%d];\n",t->coeff,k+1);
                    side="(others-i)";
                } else {
                    side=fmtstr("m[%d]",k+1); a=b;
                }
            }
        }
        gen("delta+=%uu*%s*%s;\n",t->coeff,side,hvalue(a,id));
    }
    gen("if(add){m[0]+=delta;");
    for(int k=0;k<n;k++)gen("m[%d]+=w%d;",k+1,k);
    gen("}else m[0]-=delta;}\n");
    ed_moments[id]=n+1; ed_seed[id]=seed;
    if(hexplain) {
        fprintf(stderr,"edit %s: position delta, %d global sums, no tree\n",f->name.s,n);
        for(int k=0;k<n;k++)fprintf(stderr,"  m[%d] = sum [%s]\n",k+1,hvalue(moments[k],0));
    }
    return 1;
}
static void ed_update_delta(int id,int a,int kind) {
    if(kind==1) {
        gen("if(hn%d){--hn%d;ed_adjust%d(em%d,hn%d,hn%d,ht%d->data[hn%d],0);}\n",
            a,a,id,a,a,a,a,a);
    } else if(kind==2) {
        gen("U *slot=ht%d->data+rc_index(ei,hn%d);\n",a,a);
        gen("ed_adjust%d(em%d,hn%d-1u,ei,*slot,0);\n",id,a,a);
        gen("ed_adjust%d(em%d,hn%d-1u,ei,ex,1);*slot=ex;\n",id,a,a);
    } else {
        gen("ed_adjust%d(em%d,hn%d,hn%d,ex,1);\n",id,a,a,a);
        gen("*gb_log_push(ht%d,&hn%d,1)=ex;\n",a,a);
    }
    gen("v%d=em%d[0];\n",a,a);
}
