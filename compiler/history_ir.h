// Batch u32 expressions. Each inner range is the strict prefix ending at
// the immediately surrounding index, even when event values repeat.
enum { H_CONST,H_VAR,H_ADD,H_SUB,H_MUL,H_AND,H_OR,H_XOR,H_SUM,H_PRODUCT,H_MAXIMUM,H_PARITY,H_STATE,H_RESPONSE };
enum { H_DEPTH=12,H_SLOTS=64,H_PARTS=64,H_BUDGET=4096 };
typedef struct HExpr {
    int op,depth,size;
    uint32_t id;
    struct HExpr *left,*right,*next;
} HExpr;
static const char *const hnames[]={"literal","item","+","-","*","&","|","^","sum","product","maximum","parity","state","response"};
static HExpr *hpool[4096], *hsource[GB_DECLS];
static int hmode,hexplain;
enum { H_DISCOVER, H_SOURCE_ONLY, H_BATCH };
static HExpr *hnew(int op,uint32_t id,HExpr *a,HExpr *b) {
    uintptr_t seed=((uintptr_t)a>>4)*19+((uintptr_t)b>>5)*31+id*7u+op;
    HExpr **head=hpool+(seed%4096);
    for(HExpr *p=*head;p;p=p->next)
        if (p->op==op && p->id==id && p->left==a && p->right==b) return p;
    int dep=a?a->depth:0;
    if(b && b->depth>dep)dep=b->depth;
    int size=1+(a?a->size:0)+(b?b->size:0);
    if(size>H_BUDGET || dep>=GB_DEPTH)problem(*at,"history expression exceeds proof budget");
    HExpr *e=take(sizeof *e);
    *e=(HExpr){op,dep+1,size,id,a,b,*head};
    return *head=e;
}
#include "history_loops.h"

static HExpr *hconst(uint32_t n) { return hnew(H_CONST,n,NULL,NULL); }
static HExpr *hbin(int op,HExpr *a,HExpr *b) { return hnew(op,0,a,b); }
static int hreduce(const char *s) {
    for(int i=H_SUM;i<=H_PARITY;i++)if(equal(s,hnames[i]))return i;
    return 0;
}
static const char *hbind[H_DEPTH+1];
static HExpr *hparse(int level,int min,int depth) {
    if(depth>=GB_DEPTH)problem(*at,"batch expression nesting limit");
    Word w=get(); HExpr *e=NULL;
    int kind=hreduce(w.s);
    if(equal(w.s,"(")) {
        e=hparse(level,1,depth+1); expect(")");
    } else if (kind && word_id(at->s)) {
        if(level>=H_DEPTH)problem(w,"too many nested prefix ranges");
        Word name=identifier();
        for(int i=0;i<=level;i++)
            if(equal(name.s,hbind[i]))problem(name,"shadowed event or history name");
        expect("in");
        if(level)expect("before");
        expect(hbind[level]);
        hbind[level+1]=name.s;
        expect("{"); HExpr *body=hparse(level+1,1,depth+1);expect("}");
        e=hnew(kind,(uint32_t)level+1,body,NULL);
    } else if(isdigit((unsigned char)w.s[0])) {
        Expr value=number_value(w);require(w,value.type,TY_U32);e=hconst(value.max);
    } else {
        for(int i=level;i;i--)if(equal(hbind[i],w.s)) {e=hnew(H_VAR,(uint32_t)i,NULL,NULL);break;}
        if(!e)problem(w,"expected event, u32 literal or pure aggregate");
    }
    while(priority(at->s)>=min) {
        Word op=get();int k=H_ADD;
        while(k<=H_XOR && !equal(op.s,hnames[k]))++k;
        if(k>H_XOR)problem(op,"operation outside the pure history fragment");
        HExpr *rhs=hparse(level,priority(op.s)+1,depth+1);
        e=hbin(k,e,rhs);
    }
    return e;
}
static int hsignature(Decl *f) {
    return f && f->kind==D_FN && f->nargs==1 &&
        ty[f->fields[0].type].element==TY_U32 && f->type==TY_U32;
}
// Only a single-return pure function can introduce these aggregate binders.
// Keep the original function callable even in programs with no watch.
static void hcollect(void) {
    for(int i=0;i<ndecl;i++) {
        Decl *f=&declarations[i];
        if(!hsignature(f) || !equal(f->body[1].s,"return"))continue;
        Word *p=f->body+2;
        while(*p->s && !equal(p->s,";") && !equal(p->s,"}") &&
            !(hreduce(p->s) && word_id(p[1].s) && equal(p[2].s,"in")))++p;
        if(!hreduce(p->s))continue;
        at=f->body+2; hbind[0]=f->fields[0].name.s;
        hsource[i]=hparse(0,1,0);expect(";");expect("}");
    }
}
static const char *hcombine(int op,const char *a,const char *b) {
    if(op==H_MAXIMUM)return fmtstr("((%s)>(%s)?(%s):(%s))",a,b,a,b);
    const char *s=op==H_SUM?"+":op==H_PRODUCT?"*":"^";
    return fmtstr("(%s %s %s)",a,s,b);
}
static const char *hbatch(HExpr *e,int arg,const char *end,const char **vars) {
    if(e->op==H_CONST)return fmtstr("%uu",e->id);
    if(e->op==H_VAR)return vars[e->id];
    if(e->op>=H_SUM) {
        int id=++serial;
        const char *bound=fmtstr("hi%d",id), *acc=fmtstr("ha%d",id);
        gen("U %s=%uu;for(U %s=0;%s<%s;++%s){\n",acc,(unsigned)(e->op==H_PRODUCT),bound,bound,end,bound);
        vars[e->id]=fmtstr("((U*)v%d.data)[%s]",arg,bound);
        const char *value=hbatch(e->left,arg,bound,vars);
        gen("%s=%s;}\n",acc,hcombine(e->op,acc,value));
        return acc;
    }
    const char *a=hbatch(e->left,arg,end,vars);
    const char *b=hbatch(e->right,arg,end,vars);
    return fmtstr("(%s%s%s)",a,hnames[e->op],b);
}
static void hbatch_body(Decl *f,HExpr *e) {
    int arg=f->fields[0].id;
    const char *vars[H_DEPTH+1]={0};
    gen("{\n");
    const char *value=hbatch(e,arg,fmtstr("v%d.size",arg),vars);
    gen("return %s;}\n",value);
}
