// The ordinary type checker still accepts or rejects the source body. No
// generated access to an oracle, no sampled guess used as a proof.
#include "contract.h"
#include "gp_check.h"
#include "gd_propose.h"
#include "gd_explain.h"

enum { GD_AUTO, GD_SOURCE, GD_ONCE, GD_PASSIVE, GD_BASIC };
static int gd_mode;
static unsigned gd_work;
static unsigned gd_verify_left=64000000u;
typedef struct {
    uint32_t input[4096][4], truth[4096], sample[96][4], answer[96];
    unsigned char asked[4096];
    GbFacts facts;
} GdBox;
#include "first_plan.h"

// A predicate, not an implementation. The sequential interpretation is
// also the reference implementation for calls outside the checked box.
static void gd_first(Decl *d) {
    expect("{");expect("first");
    Word id=identifier();expect("in");
    ds_prog.limit=gd_extent(get(),4096u);
    uint32_t count=ds_prog.limit;
    for(int i=0;i<d->nargs;i++)count*=gd_dims[d->id][i];
    if(count>1048576u)problem(id,"first domain times candidate count exceeds 1048576");
    expect("{");
    int v=++serial;
    level=1;
    bind_local((Field){id,TY_U32,v},0,ds_prog.limit-1u);
    gen("{\nfor(U v%d=0;v%d<%uu;++v%d){\n",v,v,ds_prog.limit,v);
    size_t mark=sink->n;
    Expr predicate=expression(1);
    gd_pred=(GdPredicate){v,fmtstr("%s",sink->s+mark),predicate.value};
    require(id,predicate.type,TY_BOOL);
    expect("}");expect("}");
    ds_put(DS_RET,0);
    gen("if(!!%s)return v%d;\n}\nfail(\"first has no solution\");return 0u;\n}\n",predicate.value,v);
    level=0;--nlocal;
}
static _Noreturn void gd_first_failure(Decl *d,const uint32_t *x,const char *why,uint32_t k) {
    fprintf(stderr,"%s:%d:%d: error: first %s in %s at ",d->name.path,d->name.line,
        d->name.col,why,d->name.s);
    gd_point(d,x);
    fprintf(stderr," (candidate %u)\n",k);
    exit(1);
}
static void gd_add(GdBox *b,int id) {
    if(b->asked[id] || b->facts.n>=96)return;
    int row=b->facts.n++;
    b->asked[id]=1;
    memcpy(b->sample[row],b->input[id],sizeof b->sample[row]);
    b->answer[row]=b->truth[id];
}
static void gd_expand(GdBox *b,int witness) {
    gd_add(b,witness);
    if(gd_mode==GD_PASSIVE)return;
    int stride=1;
    for(int i=b->facts.arity;i-->0;) {
        uint32_t d=b->facts.dim[i], v=b->input[witness][i];
        if(d>1)gd_add(b,(int)(d-1u)*stride);
        if(v+1<d)gd_add(b,witness+stride);
        if(v>0)gd_add(b,witness-stride);
        stride*=(int)d;
    }
}
static int gd_fits(const GbFacts *f,const GbGuess *g) {
    if(!gp_validate(g,f->arity))return 0;
    for(int i=0;i<f->n;i++)if(gp_eval(g,f->x[i])!=f->y[i])return 0;
    return 1;
}
static const char *gd_choose(const GbFacts *f,GbGuess *best) {
    int price=INT_MAX;
    const char *used=NULL;
    for(size_t i=0;i<sizeof gd_policies/sizeof *gd_policies;i++) {
        GdPolicy policy=gd_policies[i];
#ifdef GD_EXPERIMENT
        const char *selection=getenv("GD_POLICIES");
        if(selection && !strchr(selection,policy.name[0]))continue;
#endif
        GbGuess g={0};
        if(!policy.make(f,&g) || !gd_fits(f,&g))continue;
        int cost=gp_cost(&g);
        if(cost<price) { *best=g; price=cost; used=policy.name; }
    }
    return used;
}
static int gd_search(Decl *d,const GdProg *p,GdBox *b,GbGuess *g) {
    GbFacts *f=&b->facts;
    f->arity=d->nargs;f->total=1;f->x=b->sample;f->y=b->answer;
    memcpy(f->dim,gd_dims[d->id],sizeof f->dim);
    for(int i=0;i<f->arity;i++)f->total*=(int)f->dim[i];
    if(hexplain)fprintf(stderr,"discover %s: domain=%d\n",d->name.s,f->total);
    // Bound interpreter work per compilation as well as per declaration.
    uint64_t work=(uint64_t)p->n*f->total*(p->limit?p->limit:1u);
    if(work>128000000u-gd_work) {
        if(p->limit)problem(d->name,"first verification budget exceeded");
        if(hexplain)fputs("  source: evaluation budget\n",stderr);
        return 0;
    }
    gd_work+=(unsigned)work;
    for(int id=0;id<f->total;id++) {
        unsigned offset=(unsigned)id;
        for(int i=f->arity;i-->0;) {
            b->input[id][i]=offset%f->dim[i];offset/=f->dim[i];
        }
        if(p->limit) {
            uint32_t k=0,holds=0;
            for(;k<p->limit;k++) {
                if(!gd_value(p,b->input[id],k,&holds))
                    gd_first_failure(d,b->input[id],"predicate traps",k);
                if(holds)break;
            }
            if(k==p->limit)gd_first_failure(d,b->input[id],"has no solution",k-1u);
            b->truth[id]=k;
        } else if(!gd_value(p,b->input[id],0,&b->truth[id])) {
            if(hexplain) {
                fputs("  source: possible trap at ",stderr);
                gd_point(d,b->input[id]);fputc('\n',stderr);
            }
            return 0;
        }
    }
    if(p->limit && hexplain)fprintf(stderr,"  first: minimum exists for all %d inputs, candidates 0..%u\n",f->total,p->limit-1u);
    if(gd_mode==GD_SOURCE) {
        if(hexplain)fputs("  source only\n",stderr);
        return 0;
    }
    gd_add(b,0);
    int stride=1;
    for(int i=f->arity;i-->0;) {
        if(f->dim[i]>1)gd_add(b,stride);
        stride*=(int)f->dim[i];
    }
    for(int round=0;round<12;round++) {
        const char *rule=gd_choose(f,g);
        if(!rule)break;
        if(hexplain) {
            int budget=48;
            fprintf(stderr,"  %s %d (%s, samples=%d): ",round?"revise":"guess",round,rule,f->n);
            gd_print_expr(g,d,g->n-1,&budget);fputc('\n',stderr);
        }
        int bad=0;
        while(bad<f->total) {
            if((unsigned)g->n>gd_verify_left) {
                if(hexplain)fputs("  source: verification budget\n",stderr);
                return 0;
            }
            gd_verify_left-=(unsigned)g->n;
            if(gp_eval(g,b->input[bad])!=b->truth[bad])break;
            ++bad;
        }
        if(bad==f->total) {
            if(hexplain)fprintf(stderr,"  verified %d/%d, nodes=%d, samples=%d, revisions=%d\n",
                f->total,f->total,gp_cost(g),f->n,round);
            // A size guard, not a promise about native-code performance.
            int cap=p->limit?48:p->n-1;
            if(gp_cost(g)>cap) {
                if(hexplain)fprintf(stderr,"  reject expression: candidate exceeds %d nodes\n",cap);
                return 0;
            }
            if(hexplain)fputs("  install verified expression\n",stderr);
            return 1;
        }
        if(hexplain) {
            fputs("  refute ",stderr);gd_point(d,b->input[bad]);
            fprintf(stderr," predicted=%u actual=%u\n",gp_eval(g,b->input[bad]),b->truth[bad]);
        }
        if(gd_mode==GD_ONCE || f->n==96)break;
        gd_expand(b,bad);
    }
    if(hexplain)fprintf(stderr,"  no verified expression, samples=%d\n",f->n);
    return 0;
}
static void gd_specialize(Decl *d,Code *body,size_t sig) {
    GdProg *p=&ds_prog;
    if(!p->limit && gd_mode==GD_SOURCE) {
        if(hexplain)fprintf(stderr,"discover %s: source only\n",d->name.s);
        return;
    }
    GdBox *b=calloc(1,sizeof *b);
    if(!b) { perror("goodboy");exit(1); }
    GbGuess g={0};
    int found=gd_search(d,p,b,&g);
    GdSchedule plan={0};
    if(!found && gd_mode==GD_AUTO && p->limit)found=gd_plan(d,p,b,&plan);
    free(b);
    if(!found) {
        if(hexplain && gd_mode!=GD_SOURCE)fputs("  retain source implementation\n",stderr);
        return;
    }
    // Keep the original implementation for every call outside the proved box.
    Code original=*body;
    *body=(Code){0};
    original.s[sig]=0;
    gen("%s{\nif (",original.s);
    for(int i=0;i<d->nargs;i++)gen("%sv%d<%uu",i?" && ":"",d->fields[i].id,gd_dims[d->id][i]);
    gen(") {\n");
    if(plan.kind)gd_emit_plan(d,p,&plan);
    else gp_emit(&g,d);
    gen("}\n%s",original.s+sig+1);
    free(original.s);
}
