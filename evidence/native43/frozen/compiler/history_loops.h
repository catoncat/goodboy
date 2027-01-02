// Recognize a strict subset of ordinary, checked batch functions. Keep the
// entire speculative parse local, including its tree, until the final brace.
enum { HLOOP_INDICES=4, HLOOP_NODES=64, HLOOP_NESTING=32 };
typedef struct {
    Word *next;
    const char *array, *acc, *index[HLOOP_INDICES];
    int depth, count;
    struct { int op; uint32_t id; } postfix[HLOOP_NODES];
} HLoopReader;

static int hloop_take(HLoopReader *r,const char *token) {
    if (!equal(r->next->s,token)) return 0;
    ++r->next;
    return 1;
}

static const char *hloop_binding(HLoopReader *r) {
    const char *s=r->next->s;
    if (!word_id(s) || strlen(s)>=96 || reserved(s) || equal(s,"len") ||
        equal(s,r->array) || (r->acc && equal(s,r->acc)) || find_decl(s)) return NULL;
    for (int i=0;i<r->depth;++i) if (equal(s,r->index[i])) return NULL;
    ++r->next;
    return s;
}

static int hloop_push(HLoopReader *r,int op,uint32_t id) {
    if (r->count+r->depth>=HLOOP_NODES) return 0;
    r->postfix[r->count].op=op;
    r->postfix[r->count++].id=id;
    return 1;
}

static int hloop_expr(HLoopReader *r,int min,int nesting) {
    if (nesting>=HLOOP_NESTING) return 0;
    if (hloop_take(r,"(")) {
        if (!hloop_expr(r,1,nesting+1) || !hloop_take(r,")")) return 0;
    } else if (hloop_take(r,r->array)) {
        if (!hloop_take(r,"[")) return 0;
        int i=0;
        while (i<r->depth && !equal(r->index[i],r->next->s)) ++i;
        if (i==r->depth) return 0;
        ++r->next;
        if (!hloop_take(r,"]") || !hloop_push(r,H_VAR,(uint32_t)i+1)) return 0;
    } else {
        const char *s=r->next->s;
        if (*s<'0' || *s>'9') return 0;
        uint32_t x=0;
        while (*s>='0' && *s<='9') {
            unsigned digit=(unsigned)(*s++-'0');
            if (x>(UINT32_MAX-digit)/10) return 0;
            x=x*10+digit;
        }
        if (*s!='u' || s[1] || !hloop_push(r,H_CONST,x)) return 0;
        ++r->next;
    }
    for (;;) {
        const char *s=r->next->s;
        int p=priority(s), op;
        if (p<min) return 1;
        if (s[1]) return 0;
        switch (*s) {
        case '+': op=H_ADD; break;
        case '-': op=H_SUB; break;
        case '*': op=H_MUL; break;
        case '&': op=H_AND; break;
        case '|': op=H_OR; break;
        case '^': op=H_XOR; break;
        default: return 0;
        }
        ++r->next;
        if (!hloop_expr(r,p+1,nesting+1) || !hloop_push(r,op,0)) return 0;
    }
}

static HExpr *history_loops(Decl *f) {
    // A user declaration can replace the builtin len, even in another module.
    if (f->kind!=D_FN || find_decl("len")) return NULL;
    HLoopReader r={.next=f->body,.array=f->fields[0].name.s};
    if (equal(r.array,"len") || find_decl(r.array) ||
        !hloop_take(&r,"{") || !hloop_take(&r,"var")) return NULL;
    r.acc=hloop_binding(&r);
    if (!r.acc || !hloop_take(&r,"=")) return NULL;
    int product=hloop_take(&r,"1u");
    if ((!product && !hloop_take(&r,"0u")) || !hloop_take(&r,";")) return NULL;
    while (hloop_take(&r,"each")) {
        if (r.depth==HLOOP_INDICES) return NULL;
        const char *name=hloop_binding(&r);
        if (!name || !hloop_take(&r,"in")) return NULL;
        if (!r.depth) {
            if (!hloop_take(&r,"len") || !hloop_take(&r,"(") ||
                !hloop_take(&r,r.array) || !hloop_take(&r,")")) return NULL;
        } else if (!hloop_take(&r,r.index[r.depth-1])) return NULL;
        if (!hloop_take(&r,"{")) return NULL;
        r.index[r.depth++]=name;
    }
    if (!r.depth || !hloop_take(&r,r.acc) || !hloop_take(&r,"=") ||
        !hloop_take(&r,r.acc)) return NULL;
    const char *op=r.next->s;
    int fold;
    if (product && hloop_take(&r,"*")) fold=H_PRODUCT;
    else if (!product && hloop_take(&r,"+")) fold=H_SUM;
    else if (!product && hloop_take(&r,"^")) fold=H_PARITY;
    else return NULL;
    // Match the ordinary expression parser's right operand exactly. E.g.
    // t + x ^ y leaves '^' unconsumed, so this cannot become t + (x ^ y).
    if (!hloop_expr(&r,priority(op)+1,0) || !hloop_take(&r,";")) return NULL;
    for (int i=0;i<r.depth;++i) if (!hloop_take(&r,"}")) return NULL;
    if (!hloop_take(&r,"return") || !hloop_take(&r,r.acc) ||
        !hloop_take(&r,";") || !hloop_take(&r,"}")) return NULL;

    HExpr *stack[HLOOP_NODES];
    int n=0;
    for (int i=0;i<r.count;++i) {
        int code=r.postfix[i].op;
        HExpr *a=NULL, *b=NULL;
        if (code!=H_VAR && code!=H_CONST) {
            if (n<2) return NULL;
            b=stack[--n];
            a=stack[--n];
        }
        HExpr *node=hnew(code,r.postfix[i].id,a,b);
        if (!node) return NULL;
        stack[n++]=node;
    }
    if (n!=1) return NULL;
    HExpr *body=stack[0];
    for (int i=r.depth;i>0 && body;--i) body=hnew(fold,(uint32_t)i,body,NULL);
    return body;
}
