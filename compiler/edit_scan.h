// Lift a resettable counter, with an optional high-water mark. Parse only
// total event expressions: evaluating both arms of a choice must be harmless.
// Node 0 is invalid. Keep the speculative parse local until the last brace.
typedef struct {
    const char *op;                 // NULL literal, x input, or a pure operation
    int type,a,b,c;
    uint32_t k;
} EdsNode;
typedef struct {
    HLoopReader r;
    const char *second,*idx,*run,*peak;
    int binding[HLOOP_INDICES],n;
    EdsNode node[HLOOP_NODES+1];
} EdsScan;
typedef struct { int keep,add,unchecked; } EdsStep;
enum { EDS_ZERO=1, EDS_ONE=2 };

static int eds_put(EdsScan *s,EdsNode node) {
    if(s->n==HLOOP_NODES)return 0;
    s->node[++s->n]=node;
    return s->n;
}
static int eds_literal(EdsScan *s,uint32_t k) {
    if(k<=1)return k?EDS_ONE:EDS_ZERO;
    return eds_put(s,(EdsNode){.type=TY_U32,.k=k});
}
static int eds_expr(EdsScan *s,int min,int depth) {
    if(depth>=HLOOP_NESTING)return 0;
    HLoopReader *r=&s->r;
    const char *w=r->next->s;
    int a=0;
    if(hloop_take(r,"(")) {
        a=eds_expr(s,1,depth+1);
        if(!hloop_take(r,")"))return 0;
    } else if(hloop_take(r,r->array)) {
        if(!hloop_take(r,"[") || !hloop_take(r,s->idx) || !hloop_take(r,"]"))return 0;
        a=eds_put(s,(EdsNode){.op="x",.type=TY_U32});
    } else if(*w>='0' && *w<='9') {
        uint32_t k=0;
        while(*w>='0' && *w<='9') {
            unsigned d=(unsigned)(*w++-'0');
            if(k>(UINT32_MAX-d)/10)return 0;
            k=k*10+d;
        }
        if(!equal(w,"u"))return 0;
        ++r->next;a=eds_literal(s,k);
    } else if(hloop_take(r,"u32")) {
        if(!hloop_take(r,"("))return 0;
        int b=eds_expr(s,1,depth+1);
        if(s->node[b].type!=TY_BOOL || !hloop_take(r,")"))return 0;
        a=eds_put(s,(EdsNode){.op="(U)",.type=TY_U32,.a=b});
    } else if(hloop_take(r,"true") || hloop_take(r,"false")) {
        a=eds_put(s,(EdsNode){.type=TY_BOOL,.k=*w=='t'});
    } else if(hloop_take(r,"!") || hloop_take(r,"~") || hloop_take(r,"-")) {
        int b=eds_expr(s,11,depth+1),t=*w=='!'?TY_BOOL:TY_U32;
        if(s->node[b].type!=t)return 0;
        a=eds_put(s,(EdsNode){.op=w,.type=t,.a=b});
    } else {
        for(int i=0;i<r->depth;i++)
            if(s->binding[i] && hloop_take(r,r->index[i])) {a=s->binding[i];break;}
    }
    while(a && priority(r->next->s)>=min) {
        const char *op=r->next++->s;
        int p=priority(op),b=eds_expr(s,p+1,depth+1);
        EdsNode rhs=s->node[b];
        int t=s->node[a].type;
        if(!b || t!=rhs.type || (p!=6 && t!=(p<=2?TY_BOOL:TY_U32)))return 0;
        if((*op=='/' || *op=='%') && (rhs.op || !rhs.k))return 0;
        if(p==8 && (rhs.op || rhs.k>=32))return 0;
        // Avoid a backend self-comparison diagnostic for a repeated let.
        if((p==6 || p==7) && a==b && !(b=eds_put(s,rhs)))return 0;
        a=eds_put(s,(EdsNode){.op=op,.type=(p==6 || p==7)?TY_BOOL:t,.a=a,.b=b});
    }
    return a;
}
static int eds_peak(EdsScan *s) {
    HLoopReader *r=&s->r;
    if(!s->peak || !hloop_take(r,"if"))return 0;
    int n=0;
    while(hloop_take(r,"("))++n;
    if(hloop_take(r,s->run)) {
        if(!(hloop_take(r,">") || hloop_take(r,">=")) || !hloop_take(r,s->peak))return 0;
    } else if(!hloop_take(r,s->peak) || !(hloop_take(r,"<") || hloop_take(r,"<=")) ||
              !hloop_take(r,s->run))return 0;
    while(n--)if(!hloop_take(r,")"))return 0;
    return hloop_take(r,"{") && hloop_take(r,s->peak) && hloop_take(r,"=") &&
        hloop_take(r,s->run) && hloop_take(r,";") && hloop_take(r,"}");
}

static int eds_unit(EdsScan *s,EdsNode w) {
    if(!w.op)return w.k<=1;
    if(equal(w.op,"(U)"))return 1; // conversion from bool only
    EdsNode b=s->node[w.b];
    return !b.op && ((equal(w.op,"&") && b.k<=1) ||
        (equal(w.op,"%") && b.k<=2) || (equal(w.op,">>") && b.k==31));
}

// Each path either preserves or discards the incoming count, then adds a
// pure event weight. A high-water mark requires a unit bound and a maximum
// update after every possible increase, either here or after the choice.
static int eds_step(EdsScan *s,EdsStep *out,int depth) {
    if(depth>=HLOOP_NESTING)return 0;
    HLoopReader *r=&s->r;
    if(hloop_take(r,"if")) {
        int test=eds_expr(s,1,0);
        EdsStep yes,no={EDS_ONE,EDS_ZERO,0}; // missing else preserves the count
        if(s->node[test].type!=TY_BOOL || !hloop_take(r,"{") ||
           !eds_step(s,&yes,depth+1) || !hloop_take(r,"}"))return 0;
        if(hloop_take(r,"else")) {
            int block=hloop_take(r,"{");
            if((!block && !equal(r->next->s,"if")) || !eds_step(s,&no,depth+1) ||
               (block && !hloop_take(r,"}")))return 0;
        }
        out->keep=eds_put(s,(EdsNode){"?",TY_U32,test,yes.keep,no.keep,0});
        out->add=eds_put(s,(EdsNode){"?",TY_U32,test,yes.add,no.add,0});
        out->unchecked=yes.unchecked || no.unchecked;
        return out->keep && out->add;
    }
    if(equal(r->next->s,"}")) { *out=(EdsStep){EDS_ONE,EDS_ZERO,0};return 1; }
    if(!s->run) {
        if(equal(r->next->s,r->acc)) {s->run=r->acc;s->peak=s->second;}
        else if(s->second && equal(r->next->s,s->second)) {s->run=s->second;s->peak=r->acc;}
        else return 0;
    }
    if(!hloop_take(r,s->run) || !hloop_take(r,"="))return 0;
    int keep=hloop_take(r,s->run),add;
    if(!keep && equal(r->next->s,"1u") && equal(r->next[1].s,"+") &&
       equal(r->next[2].s,s->run)) {
        r->next+=3;keep=1;add=EDS_ONE;
    } else {
        if(keep && !hloop_take(r,"+"))return 0;
        add=eds_expr(s,keep?priority("+")+1:1,0);
    }
    EdsNode w=s->node[add];
    if(w.type!=TY_U32 || !hloop_take(r,";"))return 0;
    if(s->peak && !eds_unit(s,w))return 0;
    *out=(EdsStep){keep?EDS_ONE:EDS_ZERO,add,s->peak && add!=EDS_ZERO};
    if(equal(r->next->s,"if")) {
        if(!eds_peak(s))return 0;
        out->unchecked=0;
    }
    return 1;
}
static const char *eds_bind(HLoopReader *r) {
    if(r->depth==HLOOP_INDICES)return NULL;
    const char *name=hloop_binding(r);
    if(name)r->index[r->depth++]=name;
    return name;
}
static int eds_parse(EdsScan *s,EdsStep *step) {
    HLoopReader *r=&s->r;
    if(find_decl("len") || equal(r->array,"len") || find_decl(r->array))return 0;
#define EDS_NEED(t) do { if(!hloop_take(r,(t)))return 0; } while(0)
    EDS_NEED("{"); EDS_NEED("var");
    r->acc=hloop_binding(r);
    if(!r->acc)return 0;
    if(hloop_take(r,":")) { EDS_NEED("u32"); }
    EDS_NEED("="); EDS_NEED("0u"); EDS_NEED(";");
    if(hloop_take(r,"var")) {
        s->second=eds_bind(r);
        if(!s->second)return 0;
        if(hloop_take(r,":")) { EDS_NEED("u32"); }
        EDS_NEED("="); EDS_NEED("0u"); EDS_NEED(";");
    }
    EDS_NEED("each"); s->idx=eds_bind(r);
    if(!s->idx)return 0;
    EDS_NEED("in"); EDS_NEED("len"); EDS_NEED("("); EDS_NEED(r->array); EDS_NEED(")"); EDS_NEED("{");
    s->n=EDS_ONE;
    s->node[EDS_ZERO]=(EdsNode){.type=TY_U32};
    s->node[EDS_ONE]=(EdsNode){.type=TY_U32,.k=1};
    while(hloop_take(r,"let")) {
        if(!eds_bind(r))return 0;
        int type=0;
        if(hloop_take(r,":")) {
            if(hloop_take(r,"bool"))type=TY_BOOL;
            else { EDS_NEED("u32");type=TY_U32; }
        }
        EDS_NEED("=");
        int value=eds_expr(s,1,0);
        if(!value || (type && type!=s->node[value].type))return 0;
        EDS_NEED(";"); s->binding[r->depth-1]=value;
    }
    if(!eds_step(s,step,0) || !s->run)return 0;
    if(equal(r->next->s,"if")) {
        if(!eds_peak(s))return 0;
        step->unchecked=0;
    }
    if(step->unchecked)return 0;
    EDS_NEED("}"); EDS_NEED("return"); EDS_NEED(s->peak?s->peak:s->run); EDS_NEED(";"); EDS_NEED("}");
#undef EDS_NEED
    return 1;
}

static int ed_scan(Decl *f,int id,int *words) {
    EdsScan s={.r={.next=f->body,.array=f->fields[0].name.s}};
    EdsStep step;
    if(!eds_parse(&s,&step))return 0;
    *words=s.peak?4:2;
    if(hexplain && !resolved && hmode==H_DISCOVER)fprintf(stderr,"  scan %s: %s, %d words per segment\n",
        f->name.s,s.peak?"unit counter with maximum":"resettable sum",*words);
    gen("static void ed_empty%d(U *dst){dst[0]=1u;dst[1]=0u;%s}\n",id,
        s.peak?"dst[2]=dst[3]=0u;":"");
    gen("static void ed_leaf%d(U *dst,U x){(void)x;\n",id);
    for(int i=1;i<=s.n;i++) {
        EdsNode e=s.node[i];
        gen("U e%d=",i);
        if(!e.op)gen("%uu",e.k);
        else if(e.c)gen("e%d?e%d:e%d",e.a,e.b,e.c);
        else if(e.b)gen("e%d %s e%d",e.a,e.op,e.b);
        else if(e.a)gen("%se%d",e.op,e.a);
        else gen("x");
        gen(";(void)e%d;\n",i);
    }
    gen("dst[0]=e%d;dst[1]=e%d;",step.keep,step.add);
    if(s.peak)gen("dst[2]=dst[0]?dst[1]:0u;dst[3]=dst[1];");
    gen("}\n");
    // Segment map on (count, best), with count <= best:
    // count' = (keep ? count : 0) + tail
    // best'  = max(best, count + prefix, peak). Compose left then right.
    // With unit weights every sum is bounded by the combined length.
    gen("static void ed_merge%d(U *dst,const U *l,const U *r){"
        "dst[0]=l[0]&r[0];dst[1]=r[1]+(r[0]?l[1]:0u);",id);
    if(s.peak)gen("dst[2]=l[2]+(l[0]?r[2]:0u);"
        "U cross=l[1]+r[2],best=l[3]>r[3]?l[3]:r[3];dst[3]=cross>best?cross:best;");
    gen("}\nstatic U ed_read%d(const U *p){return p[%d];}\n",id,*words-1);
    return 1;
}
