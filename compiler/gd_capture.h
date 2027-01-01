// Mirror only the pure fragment while the normal parser type-checks and lowers.
// The compiler never executes user code, reads files or calls foreign functions
// in this interpreter. All its jumps point forward.
enum {
    DS_CONST, DS_READ, DS_BIND, DS_RET, DS_FALSE, DS_JUMP, DS_AND, DS_OR,
    DS_NOT, DS_NEG, DS_INV, DS_ADD, DS_SUB, DS_MUL, DS_DIV, DS_MOD, DS_BAND,
    DS_BOR, DS_XOR, DS_SHL, DS_SHR, DS_EQ, DS_NE, DS_LT, DS_LE, DS_GT, DS_GE,
    DS_CAP=4096
};
typedef struct { int op; uint32_t k; } DsInst;
typedef struct { int n,arity; uint32_t limit; DsInst code[DS_CAP]; } GdProg;
static int ds_live;
static GdProg ds_prog;
static inline int ds_put(int op,uint32_t k) {
    if (!ds_live) return -1;
    if (ds_prog.n==DS_CAP) problem(*at,"discover instruction budget exceeded");
    ds_prog.code[ds_prog.n]=(DsInst){op,k};
    return ds_prog.n++;
}
static inline void ds_patch(int i) {
    if (i>=0) ds_prog.code[i].k=(uint32_t)ds_prog.n;
}
static inline void ds_forbid(Word w) {
    if(ds_live)problem(w,"discover requires pure u32 or bool expressions, let, if and return");
}
static void ds_binary(const char *s) {
    static const char *const ops[]={"+","-","*","/","%","&","|","^","<<",">>","==","!=","<","<=",">",">="};
    for (int i=DS_ADD;i<=DS_GE;++i)
        if (equal(s,ops[i-DS_ADD])) { ds_put(i,0); return; }
    problem(*at,"unrecognized operator in discover function");
}
static int gd_value(const GdProg *p,const uint32_t *x,uint32_t candidate,uint32_t *outval) {
    uint32_t slot[GB_LOCALS], stack[GB_DEPTH+2];
    memcpy(slot,x,(size_t)p->arity*sizeof *x);
    if(p->limit)slot[p->arity]=candidate;
    int sp=0;
    for (int pc=0;pc<p->n;) {
        DsInst i=p->code[pc++];
        uint32_t k=i.k;
        if (sp>GB_DEPTH) return 0;
        if (i.op==DS_CONST) { stack[sp++]=k; continue; }
        if (i.op==DS_READ) { stack[sp++]=slot[k]; continue; }
        if (i.op==DS_JUMP) { pc=(int)k; continue; }
        if (!sp) return 0;
        uint32_t b=stack[--sp];
        switch (i.op) {
        case DS_RET: *outval=b; return sp==0;
        case DS_BIND: slot[k]=b; continue;
        case DS_FALSE: if (!b) pc=(int)k; continue;
        case DS_AND: case DS_OR:
            if (!!b==(i.op==DS_OR)) { stack[sp++]=b; pc=(int)k; }
            continue;
        case DS_NOT: stack[sp++]=!b; continue;
        case DS_NEG: stack[sp++]=0u-b; continue;
        case DS_INV: stack[sp++]=~b; continue;
        }
        if (!sp) return 0;
        uint32_t a=stack[sp-1], r;
        switch (i.op) {
        case DS_ADD: r=a+b; break;
        case DS_SUB: r=a-b; break;
        case DS_MUL: r=a*b; break;
        case DS_DIV: if (!b) return 0; r=a/b; break;
        case DS_MOD: if (!b) return 0; r=a%b; break;
        case DS_BAND: r=a&b; break;
        case DS_BOR: r=a|b; break;
        case DS_XOR: r=a^b; break;
        case DS_SHL: if (b>=32) return 0; r=a<<b; break;
        case DS_SHR: if (b>=32) return 0; r=a>>b; break;
        case DS_EQ: r=a==b; break;
        case DS_NE: r=a!=b; break;
        case DS_LT: r=a<b; break;
        case DS_LE: r=a<=b; break;
        case DS_GT: r=a>b; break;
        case DS_GE: r=a>=b; break;
        default: return 0;
        }
        stack[sp-1]=r;
    }
    return 0;
}
