// An ordinary declaration or generated field locator with the same name
// must not accidentally import the analysis library.
static int br_requested(WorldSyntax *s) {
    const char *names[]={"barriers","widening","barrier_analyze","barrier_model"};
    for (int k=0;k<4;++k) {
        const char *id=names[k];
        int used=0, declared=equal(s->name.s,id);
        for (int i=0;i<s->nf;++i) declared |= equal(s->fields[i].name.s,id);
        for (int i=0;i<s->ni;++i) declared |= equal(s->intents[i][1].s,id);
        for (int m=0;m<nmodule && !declared;++m) {
            Module *mod=&modules[m];
            int depth=0;
            for (int i=0;i+1<mod->count;++i) {
                Word *q=mod->data+i;
                depth+=equal(q->s,"{")-equal(q->s,"}");
                if (!equal(q->s,id)) continue;
                if (!depth && i && (equal(q[-1].s,"fn") || equal(q[-1].s,"struct") ||
                                   equal(q[-1].s,"decide") || equal(q[-1].s,"job"))) declared=1;
                if (depth && equal(q[1].s,"(")) used=1;
            }
        }
        if (used && !declared) return 1;
    }
    return 0;
}

// Extract necessary conditions while lowering the real steps. The analysis
// can forget a condition, but must never add one. Rows below 2^24 are literal.
#define BR_SELF UINT32_MAX
#define BR_PEER (UINT32_MAX-1)
#define BR_NONE (UINT32_MAX-2)
static unsigned br_index(WorldSyntax *s,Word w) {
    w=town_view(s,w);
    if (equal(w.s,"self")) return BR_SELF;
    if (equal(w.s,"target")) return BR_PEER;
    return town_literal(w,UINT32_MAX);
}
static void br_emit(WorldSyntax *s,Word w,const char *text) {
    Module code=s->code;
    s->code=s->bounds; town_text(s,w,text);
    s->bounds=s->code; s->code=code;
}
static void br_term(WorldSyntax *s,int col,unsigned row,unsigned peer,
                    unsigned low,unsigned high,unsigned effect) {
    WField f=s->fields[col];
    br_emit(s,f.name,fmtstr(
        "terms [ %uu ] = BarrierTerm ( %uu , %uu , %uu , %uu , %uu , %uu , %uu ) ;",
        s->nterms++,col,f.offset,row,peer,low,high,effect));
}
// A simple comparison against a literal constrains one cell. Widen all
// other expressions, including disjunctions, to true. Never inspect a
// subexpression unless it is an entire conjunct.
static void br_guard(WorldSyntax *s,Word *p,Word *end) {
    int depth=0;
    Word *first=NULL;
    for (Word *q=p;q<end;++q) {
        if (equal(q->s,"(")) ++depth;
        if (equal(q->s,")")) --depth;
        if (!depth && equal(q->s,"||")) return;
        if (!depth && equal(q->s,"&&") && !first) first=q;
    }
    if (first) {
        // Split all top-level conjuncts in one pass, even for long chains.
        Word *start=p;
        for (Word *q=first;q<end;++q) {
            if (equal(q->s,"(")) ++depth;
            if (equal(q->s,")")) --depth;
            if (!depth && equal(q->s,"&&")) { br_guard(s,start,q); start=q+1; }
        }
        br_guard(s,start,end); return;
    }
    if (end-p>=2 && equal(p->s,"(") && equal(end[-1].s,")")) {
        for (Word *q=p;q<end-1;++q) {
            depth+=equal(q->s,"(")-equal(q->s,")");
            if (!depth) return;
        }
        br_guard(s,p+1,end-1); return;
    }
    if ((end-p!=6 && end-p!=8) || !equal(p[1].s,"[") || !equal(end[-3].s,"]")) return;
    const char *v=end[-1].s,*op=end[-2].s;
    if (!isdigit((unsigned char)*v) || !equal(v+strspn(v,"0123456789"),"u")) return;
    int k=town_field(s,*p);
    if ((s->fields[k].access==WS_EDGE)!=(end-p==8)) return;
    unsigned n=town_literal(end[-1],UINT32_MAX),low=0,high=UINT32_MAX;
    if (equal(op,"==")) low=high=n;
    else if (equal(op,">=")) low=n;
    else if (equal(op,"<=")) high=n;
    else if (equal(op,">") && n<UINT32_MAX) low=n+1;
    else if (equal(op,"<") && n) high=n-1;
    else if (equal(op,"!=") && !n) low=1;
    else return;
    br_term(s,k,br_index(s,p[2]),end-p==8?br_index(s,p[4]):BR_NONE,low,high,0);
}
static void br_generate(WorldSyntax *s) {
    Word w=s->name;
    town_text(s,w,fmtstr(
        "fn gb_barrier_map ( ) -> BarrierMap { let terms = new BarrierTerm [ %uu ] ; "
        "let rules = new BarrierRule [ %uu ] ;",s->nterms,s->moves));
    for (int i=0;i<s->bounds.count;++i) town_word(s,s->bounds.data[i]);
    town_text(s,w,fmtstr("let fields = new BarrierField [ %uu ] ;",s->nf));
    for (int i=0;i<s->nf;++i) {
        WField f=s->fields[i];
        int to=i+1<s->nf?s->fields[i+1].offset:s->cells;
        town_text(s,f.name,fmtstr("fields [ %uu ] = BarrierField ( \"%s\" , %uu , %uu , %s ) ;",
            i,f.name.s,f.offset,to-f.offset,(s->loose & (UINT64_C(1)<<i))?"true":"false"));
    }
    town_text(s,w,fmtstr("return BarrierMap ( %uu , %uu , terms , rules , fields ) ; }",
                         s->rows,s->cells));
}
