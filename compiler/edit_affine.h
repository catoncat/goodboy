// A segment acts on the incoming registers by z -> A z + b (mod 2^32).
// Prove affinity before evaluating the body at zero and the basis vectors.
// Save each assignment as a new value so later statements see its result.
enum { EDA_REG=10, EDA_NAMES=48, EDA_NODES=192 };
typedef struct {
    int op,a,b,dependent;
    uint32_t literal;
} EdaNode;
typedef struct {
    HLoopReader r;
    const char *name[EDA_NAMES];
    int value[EDA_NAMES], regs,names,n,cut,read,indexed;
    uint32_t seed[EDA_REG];
    EdaNode node[EDA_NODES+1]; // 0 means parse failure, 1..regs are inputs
} EdaPlan;

static int eda_literal(HLoopReader *r,uint32_t *v) {
    const char *s=r->next->s;
    if(*s<'0' || *s>'9')return 0;
    uint32_t x=0;
    do {
        unsigned digit=(unsigned)(*s++-'0');
        if(x>(UINT32_MAX-digit)/10)return 0;
        x=x*10+digit;
    } while(*s>='0' && *s<='9');
    if(!equal(s,"u"))return 0;
    *v=x; ++r->next; return 1;
}
static int eda_find(EdaPlan *p,const char *s) {
    for(int i=0;i<p->names;i++)if(equal(s,p->name[i]))return i;
    return -1;
}
static const char *eda_bind(EdaPlan *p) {
    HLoopReader *r=&p->r;
    const char *s=hloop_binding(r);
    if(!s || eda_find(p,s)>=0 || (hloop_take(r,":") && !hloop_take(r,"u32")))return NULL;
    return hloop_take(r,"=")?s:NULL;
}
static int eda_push(EdaPlan *p,EdaNode e) {
    if(p->n==EDA_NODES)return 0;
    p->node[++p->n]=e;
    return p->n;
}
static int eda_expr(EdaPlan *p,int min,int depth) {
    HLoopReader *r=&p->r;
    if(depth==HLOOP_NESTING)return 0;
    int a;
    uint32_t x;
    if(hloop_take(r,"(")) {
        a=eda_expr(p,1,depth+1);
        if(!hloop_take(r,")"))return 0;
    } else if(r->depth && hloop_take(r,r->array)) {
        if(!hloop_take(r,"[") || !hloop_take(r,r->index[0]) || !hloop_take(r,"]"))return 0;
        a=eda_push(p,(EdaNode){.op='x'});
    } else if(r->depth && hloop_take(r,r->index[0])) {
        // A position read depends on the length of the LEFT context.
        p->indexed=1;
        a=eda_push(p,(EdaNode){.op='i',.dependent=1});
    } else if(eda_literal(r,&x)) {
        a=eda_push(p,(EdaNode){.literal=x});
    } else {
        int i=eda_find(p,r->next->s);
        if(i<0)return 0;
        ++r->next;
        a=r->depth?p->value[i]:i+1;
    }
    while(a && priority(r->next->s)>=min) {
        const char *op=r->next++->s;
        if(op[1] || !strchr("+-*&|^/%",*op))return 0;
        int b=eda_expr(p,priority(op)+1,depth+1);
        if(!b)return 0;
        if((*op=='/' || *op=='%') && !p->node[b].literal)return 0;
        int l=p->node[a].dependent, h=p->node[b].dependent;
        // The readout runs once after applying the map, so may be nonlinear.
        if(r->depth && (l || h)) {
            if(*op=='*' && l && h)return 0;
            if(!strchr("+-*",*op))return 0;
        }
        a=eda_push(p,(EdaNode){*op,a,b,l||h,0});
    }
    return a;
}
static int eda_parse(EdaPlan *p) {
    HLoopReader *r=&p->r;
    if(find_decl("len") || find_decl(r->array) || equal(r->array,"len"))return 0;
#define EDA_NEED(t) do { if(!hloop_take(r,(t)))return 0; } while(0)
    EDA_NEED("{");
    while(hloop_take(r,"var")) {
        int i=p->regs;
        if(i==EDA_REG || !(p->name[i]=eda_bind(p)) || !eda_literal(r,&p->seed[i]))return 0;
        EDA_NEED(";");
        p->value[i]=eda_push(p,(EdaNode){.dependent=1});
        ++p->regs; ++p->names;
    }
    if(!p->regs)return 0;
    EDA_NEED("each");
    r->index[0]=hloop_binding(r);
    if(!r->index[0] || eda_find(p,r->index[0])>=0)return 0;
    r->depth=1;
    EDA_NEED("in"); EDA_NEED("len"); EDA_NEED("("); EDA_NEED(r->array); EDA_NEED(")"); EDA_NEED("{");
    while(!hloop_take(r,"}")) {
        int i;
        if(hloop_take(r,"let")) {
            i=p->names;
            if(i==EDA_NAMES || !(p->name[i]=eda_bind(p)))return 0;
        } else {
            i=eda_find(p,r->next->s);
            if(i<0 || i>=p->regs)return 0;
            ++r->next; EDA_NEED("=");
        }
        int v=eda_expr(p,1,0);
        if(!v)return 0;
        EDA_NEED(";");
        p->value[i]=v;
        if(i==p->names)++p->names;
    }
    r->depth=0; p->names=p->regs; p->cut=p->n;
    EDA_NEED("return");
    p->read=eda_expr(p,1,0);
    if(!p->read)return 0;
    EDA_NEED(";"); EDA_NEED("}");
#undef EDA_NEED
    return 1;
}
static void eda_emit(const EdaPlan *p,int begin,int end) {
    for(int i=begin+1;i<=end;i++) {
        EdaNode e=p->node[i];
        if(!e.op)gen("U t%d=%uu;\n",i,e.literal);
        else if(e.op=='x')gen("U t%d=x;\n",i);
        else if(e.op=='i')gen("U t%d=(j==%d);\n",i,p->regs+1);
        else gen("U t%d=t%d %c t%d;\n",i,e.a,e.op,e.b);
    }
}
static int ed_affine(Decl *f,int id,int *words) {
    EdaPlan p={.r={.next=f->body,.array=f->fields[0].name.s}};
    if(!eda_parse(&p))return 0;
    int d=p.regs+p.indexed,w=d+1;
    if(d>EDA_REG)return 0;
    *words=d*w;
    if(hexplain && !resolved && hmode==H_DISCOVER)fprintf(stderr,"  affine %s: %d register%s%s, %d u32, right after left\n",
        f->name.s,d,d==1?"":"s",p.indexed?" (including position)":"",*words);
    // Row i stores [b_i,A_i0,...,A_i(d-1)]. Composition needs no inverses.
    gen("static void ed_empty%d(U *dst){\n",id);
    gen("for(int i=0;i<%d;i++)for(int j=0;j<%d;j++)dst[i*%d+j]=(j==i+1);}\n",d,w,w);
    gen("static void ed_leaf%d(U *dst,U x){\nfor(int j=0;j<%d;j++){\n",id,w);
    for(int i=1;i<=p.regs;i++)gen("U t%d=(j==%d);\n",i,i);
    eda_emit(&p,p.regs,p.cut);
    for(int i=0;i<p.regs;i++)gen("dst[%d+j]=t%d-(j?dst[%d]:0u);\n",i*w,p.value[i],i*w);
    // The hidden position starts at zero and advances once per leaf.
    if(p.indexed)gen("dst[%d+j]=(j==0 || j==%d);\n",p.regs*w,d);
    gen("}}\n");
    // R(L(z)) = A_R A_L z + (A_R b_L + b_R).
    gen("static void ed_merge%d(U *dst,const U *l,const U *r){\n",id);
    gen("for(int i=0;i<%d;i++)for(int j=0;j<%d;j++){U s=j?0u:r[i*%d];\n",d,w,w);
    gen("for(int k=0;k<%d;k++)s+=r[i*%d+k+1]*l[k*%d+j];\ndst[i*%d+j]=s;}}\n",d,w,w,w);
    gen("static U ed_read%d(const U *p){\n",id);
    for(int i=0;i<p.regs;i++) {
        gen("U t%d=p[%d]",i+1,i*w);
        for(int j=0;j<p.regs;j++)if(p.seed[j])gen("+p[%d]*%uu",i*w+j+1,p.seed[j]);
        gen(";\n");
    }
    eda_emit(&p,p.cut,p.n);
    gen("return t%d;}\n",p.read);
    return 1;
}
