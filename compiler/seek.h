// A step declares quantities, never an implementation of a search. The planner
// can explore only the same checked transformations used to commit its answer.
enum { SEEK_MAX=64, SEEK_DEPTH=8 };
typedef struct {
    Word name;
    unsigned reward;
    int distance, peer, cause;
    uint64_t reads, changes;
} SeekRule;

static void seek_side(WorldSyntax *s, int produce, int64_t *net) {
    if (on("->") || on(";") || (produce && on("worth") && isdigit((unsigned char)*at[1].s))) return;
    do {
        unsigned qty=1;
        if (isdigit((unsigned char)*at->s)) qty=town_literal(get(),UINT32_MAX);
        if (!qty) problem(*at,"step quantities must be positive");
        int other=!!eat("target");
        if (other) { expect("."); s->partner=1; }
        Word name=identifier();
        int k=town_field(s,name), access=s->fields[k].access;
        if (access==WS_SIGNAL) problem(name,"hidden signal requires a probe");
        if (other && access==WS_PRIVATE) problem(name,"private field requires self");
        if (access==WS_EDGE) s->partner=1;
        if (s->analyze)
            br_term(s,k,other?BR_PEER:BR_SELF,access!=WS_EDGE?BR_NONE:other?BR_SELF:BR_PEER,
                    produce?0:qty,UINT32_MAX,produce?2:1);
        net[k]+=produce ? (int64_t)qty : -(int64_t)qty;
        s->mentions|=UINT64_C(1)<<k;
        ++s->touches;
        town_text(s,name,produce?"if ! seek_put ( gb_tx ,":"if ! seek_take ( gb_tx ,");
        town_word(s,name);
        if (access==WS_EDGE)
            town_text(s,name,other?"( target , self ) ,":"( self , target ) ,");
        else town_text(s,name,other?"( target ) ,":"( self ) ,");
        town_u(s,name,qty); town_text(s,name,") { return false ; }");
    } while (eat("+"));
}
static void seek_body(WorldSyntax *s, SeekRule *r, int radius) {
    Word name=r->name=identifier();
    s->touches=s->partner=0; s->mentions=0;
    r->cause=++s->rules;
    town_text(s,name,"if op =="); town_u(s,name,r->cause); town_text(s,name,"{");
    if (eat("when")) {
        Word *begin=at;
        town_text(s,name,"if ! ("); town_expr(s,0,0);
        if (s->analyze) br_guard(s,begin,at);
        town_text(s,name,") { return false ; }");
    }
    town_text(s,name,"if ! seek_spend ( gb_tx ,");
    if (eat("cost")) town_expr(s,0,0);
    else town_u(s,name,1);
    town_text(s,name,") { return false ; }");
    expect(":");
    int64_t net[GB_ARGS]={0};
    int before=s->touches;
    uint64_t guards=s->mentions;
    s->mentions=0;
    seek_side(s,0,net); expect("->"); seek_side(s,1,net);
    if (s->touches==before) problem(name,"a step must consume or produce something");
    if (eat("worth")) {
        r->reward=town_literal(get(),UINT32_MAX);
        if (!r->reward) problem(name,"a terminal step needs a positive worth");
    }
    expect(";");
    r->peer=s->partner;
    if (r->peer && !radius) problem(name,"a partner step requires a neighborhood");
    for (int k=0;k<s->nf;++k)
        if (s->fields[k].access==WS_LEDGER && net[k])
            problem(name,"step does not balance ledger '%s'",s->fields[k].name.s);
    r->changes=s->mentions; r->reads=guards|r->changes;
    r->distance=r->reward?1:SEEK_DEPTH+1;
    town_text(s,name,"return true ; }");
}
static void town_seek(WorldSyntax *s,Word name,int radius) {
    int depth=town_literal(get(),SEEK_DEPTH);
    expect("limit");
    int limit=town_literal(get(),1000000);
    if (!depth || !limit) problem(name,"seek needs positive depth and limit");
    expect("{");
    SeekRule r[SEEK_MAX]={0};
    int count=0, peak=0;
    unsigned top=0;
    Module driver=s->code;
    s->code=s->play; s->seeking=1;
    while (!eat("}")) {
        if (count==SEEK_MAX) problem(*at,"too many steps in seek");
        int start=s->nterms;
        seek_body(s,&r[count],radius);
        if (s->analyze) br_emit(s,r[count].name,fmtstr(
            "rules [ %uu ] = BarrierRule ( %uu , %uu , %uu , %uu ) ;",
            s->moves+count,r[count].cause,r[count].peer?radius:0,start,s->nterms));
        for (int j=0;j<count;++j)
            if (equal(r[j].name.s,r[count].name.s)) problem(r[count].name,"duplicate step");
        if (s->touches>peak) peak=s->touches;
        if (r[count].reward>top) top=r[count].reward;
        ++count;
    }
    expect("}");
    if (!top) problem(name,"seek has no terminal step");
    s->seeking=0; s->play=s->code; s->code=s->options;
    // Lower bound on steps to a reward. Ignore direction, row identity and
    // quantity. If a write cannot affect any later step, removing it gives
    // a shorter valid path. A column used by a guard is a dependency too.
    for (int d=1;d<depth;++d)
        for (int i=0;i<count;++i) if (r[i].distance>d+1)
            for (int j=0;j<count;++j)
                if (r[j].distance==d && (r[i].changes & r[j].reads)) {
                    r[i].distance=d+1; break;
                }
    for (int i=0;i<count;++i) {
        Word w=r[i].name;
        town_text(s,w,"if index =="); town_u(s,w,s->moves+i);
        town_text(s,w,"{ return SeekOption ("); town_u(s,w,r[i].cause);
        town_text(s,w,","); town_u(s,w,r[i].reward);
        town_text(s,w,","); town_u(s,w,r[i].distance);
        town_text(s,w,r[i].peer?", true ,":", false ,");
        w.s=fmtstr("\"%s\"",w.s); town_word(s,w);
        town_text(s,name,") ; }");
        if (hexplain)
            fprintf(stderr,"step %s rule %d at %s:%d, %s\n",r[i].name.s,r[i].cause,
                    name.path,r[i].name.line,r[i].distance<=depth?"in horizon":"outside horizon");
    }
    s->options=s->code; s->code=driver;
    if (peak*depth>s->high) s->high=peak*depth;
    int neighbors=radius*2;
    if (neighbors==s->rows) --neighbors;
    town_text(s,name,"return seek_plan ( gb_tx ,");
    unsigned args[]={s->moves,count,depth,limit,top,neighbors,s->rows};
    for (int i=0;i<7;++i) {
        if (i) town_text(s,name,",");
        town_u(s,name,args[i]);
    }
    town_text(s,name,") ; }");
    s->moves+=count;
}
static void town_seek_functions(WorldSyntax *s) {
    Word w=s->name;
    town_text(s,w,"fn gb_step ( gb_tx : Turn , op : u32 , target : u32 ) -> bool { let self = gb_tx . actor ; let tick = gb_tx . tick ; let phase = 0u ;");
    for (int i=0;i<s->play.count;++i) town_word(s,s->play.data[i]);
    town_text(s,w,"return false ; } fn gb_option ( index : u32 ) -> SeekOption {");
    for (int i=0;i<s->options.count;++i) town_word(s,s->options.data[i]);
    town_text(s,w,"return SeekOption ( 0u , 0u , 0u , false , \"\" ) ; }");
    town_text(s,w,"fn step_name ( rule : u32 ) -> str { each i in");
    town_u(s,w,s->moves);
    town_text(s,w,"{ let o = gb_option ( i ) ; if o . op == rule { return o . name ; } } return \"\" ; }");
}
