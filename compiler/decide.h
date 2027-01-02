// A decision describes permissible actions, not a sequence of tests.
// Formula evaluation is bit-parallel over the complete finite world set.
// Only the knowledge vector and remaining budget reach the generated code.
#include "decide_plan.h"

typedef struct {
    int nf, na, nq;
    Word fact[6], action[12];
    int order[6], cost[6];
    uint64_t value[6], truth[12];
} Decision;
static Decision *decisions[GB_DECLS+1];

static int decide_index(Decision *d, Word w) {
    for (int i=0;i<d->nf;i++) if (equal(w.s,d->fact[i].s)) return i;
    problem(w,"unknown fact '%s' in decision",w.s);
}
static uint64_t decide_or(Decision *d,int depth);
static uint64_t decide_atom(Decision *d,int depth) {
    if (depth>GB_DEPTH) problem(*at,"decision expression nesting limit");
    if (eat("!")) return ~decide_atom(d,depth+1);
    if (eat("(")) {
        uint64_t x=decide_or(d,depth+1);
        expect(")"); return x;
    }
    if (eat("true")) return UINT64_MAX;
    if (eat("false")) return 0;
    return d->value[decide_index(d,identifier())];
}
static uint64_t decide_and(Decision *d,int depth) {
    uint64_t x=decide_atom(d,depth);
    while (eat("&&")) x&=decide_atom(d,depth);
    return x;
}
static uint64_t decide_or(Decision *d,int depth) {
    uint64_t x=decide_and(d,depth);
    while (eat("||")) x|=decide_and(d,depth);
    return x;
}
static void decide_signature(Decl *f) {
    if (equal(f->name.s,"main")) problem(f->name,"decide cannot be main");
    Decision *d=take(sizeof *d);
    decisions[f->id]=d;
    expect("{");
    while (eat("fact")) {
        Word w=identifier();
        if (d->nf==6) problem(w,"decide supports at most 6 facts");
        for (int i=0;i<d->nf;i++)
            if (equal(w.s,d->fact[i].s)) problem(w,"duplicate fact '%s'",w.s);
        d->fact[d->nf++]=w;
        expect(";");
    }
    if (!d->nf) problem(*at,"decide requires facts before asks or actions");
    for (int j=0;j<d->nf;j++) for (int w=0;w<(1<<d->nf);w++)
        if (w&(1<<j)) d->value[j]|=UINT64_C(1)<<w;
    while (!eat("}")) {
        if (eat("ask")) {
            Word q=identifier(); int n=decide_index(d,q);
            for (int i=0;i<d->nq;i++) if (d->order[i]==n) problem(q,"duplicate ask '%s'",q.s);
            expect("cost");
            Word price=get();
            size_t len=strspn(price.s,"0123456789");
            if (!len || price.s[len] || len>2 || atoi(price.s)<1 || atoi(price.s)>15)
                problem(price,"ask cost must be an integer from 1 to 15");
            d->order[d->nq]=n; d->cost[d->nq++]=atoi(price.s);
        } else if (eat("act")) {
            Word a=identifier();
            if (d->na==12) problem(a,"decide supports at most 12 actions");
            for (int i=0;i<d->na;i++) if (equal(a.s,d->action[i].s)) problem(a,"duplicate action '%s'",a.s);
            expect("when");
            d->action[d->na]=a;
            d->truth[d->na++]=decide_or(d,0);
        } else problem(*at,"expected 'ask', 'act' or '}' in decision");
        expect(";");
    }
    if (!d->na) problem(f->name,"decide requires an action");
    f->type=TY_STR; f->nargs=d->nf+1;
    f->fields=take((size_t)f->nargs*sizeof(Field));
    for (int i=0;i<f->nargs;i++)
        f->fields[i]=(Field){i==d->nf?f->name:d->fact[i],TY_U32,++serial};
}

static void decide_body(Decl *f) {
    Decision *d=decisions[f->id];
    unsigned char *plan=gb_decide_plan(d->nf,d->na,d->truth,d->nq,d->order,d->cost);
    int states=1<<(d->nf*2), rows[16], distinct=0;
    // Budgets beyond the last useful question usually share the same row.
    for (int b=0;b<16;b++) {
        int prior=0;
        while (prior<distinct && memcmp(plan+prior*states,plan+b*states,states)) prior++;
        if (prior==distinct) {
            if (prior!=b) memcpy(plan+prior*states,plan+b*states,states);
            distinct++;
        }
        rows[b]=prior;
    }
    signature(f);
    gen("{\nstatic const unsigned char row[16]={");
    for (int b=0;b<16;b++) gen("%d,",rows[b]);
    gen("};\nstatic const unsigned char next[]={\n");
    for (int i=0;i<states*distinct;i++) {
        gen("%d,",(int)plan[i]);
        if ((i&31)==31) gen("\n");
    }
    gen("};\nU pos=0;\n");
    for (int i=0;i<d->nf;i++) {
        int id=f->fields[i].id;
        gen("if (v%d>3) return (GbStr){\"?\",1};\npos |= v%d << %d;\n",id,id,2*i);
    }
    int b=f->fields[d->nf].id;
    gen("switch(next[row[v%d<15?v%d:15]*%d+pos]) {\n",b,b,states);
    for (int a=0;a<d->na;a++)
        gen("case %d: return (GbStr){\"%s\",%d};\n",a+1,d->action[a].s,(int)strlen(d->action[a].s));
    for (int j=0;j<d->nq;j++) {
        int i=d->order[j];
        gen("case %d: return (GbStr){\"?%s\",%d};\n",16+i,d->fact[i].s,1+(int)strlen(d->fact[i].s));
    }
    gen("default: return (GbStr){\"?\",1};\n}}\n");
    if (hexplain)
        fprintf(stderr,"decide %s: %d worlds, %d observations, %d questions, %d budget rows, %d plan bytes\n",
                f->name.s,1<<d->nf,states,d->nq,distinct,distinct*states+16);
}
