// Each proposal buffers both the facts relied upon and the proposed changes.
// A phase transition and a lesson take effect only on successful validation.
static void town_end(WorldSyntax *s,Word pos,int rule,int probe,int radius) {
    int mode=1, phase=0, delay=0;
    if (!probe && eat("finish")) mode=2;
    else if (!probe && eat("cancel")) mode=3;
    else if (!probe && eat("again")) delay=1;
    else {
        expect("resume");
        phase=town_literal(get(),INT_MAX);
        if (probe && radius && !phase) problem(pos,"a neighbor probe needs a nonzero resume phase");
        expect("after");
        delay=town_literal(*at,INT_MAX);
        if (!delay) problem(*at,"resume needs a positive delay");
        ++at;
    }
    expect(";"); expect("}");
    town_text(s,pos,"return Proposal ("); town_u(s,pos,mode); town_text(s,pos,",");
    if (mode==1) town_u(s,pos,phase); else town_text(s,pos,"phase");
    town_text(s,pos,","); town_u(s,pos,delay); town_text(s,pos,","); town_u(s,pos,rule);
    town_text(s,pos,probe ? ", gb_reply , target ) ; }" : ", 0u , target ) ; }");
}
static void town_intent(WorldSyntax *s,int index) {
    at=s->intents[index]+1;
    Word name=identifier();
    int radius=0;
    if (eat("for")) {
        expect("each");
        if (eat("near")) {
            radius=town_literal(*at,s->rows/2);
            if (!radius) problem(*at,"near needs a positive radius");
            ++at;
        }
        expect("priority");
        s->priority[index]=town_literal(get(),INT_MAX);
        s->standing[index]=1;
        ++s->agents;
    }
    expect("{");
    if (!on("when") && !on("seek") && !on("before")) problem(*at,"expected a guarded intent rule");
    town_text(s,name,"if gb_kind =="); town_u(s,name,index+1); town_text(s,name,"{");
    // Select the entire active rule set before spending a single extension.
    // A disabled option inside a search could still change a clipped result.
    unsigned boundary=0;
    while (eat("before")) {
        Word start=*at;
        unsigned next=town_literal(get(),UINT32_MAX);
        if (next<=boundary) problem(start,"before ticks must be positive and increasing");
        boundary=next;
        expect("{"); expect("seek");
        town_text(s,start,"if tick <"); town_u(s,start,next); town_text(s,start,"{");
        town_seek(s,name,radius);
    }
    if (boundary && !on("seek")) problem(*at,"before needs a final seek");
    if (eat("seek")) {
        town_seek(s,name,radius);
        return;
    }
    if (radius) {
        // Existence is the contract. Rejected alternatives never contribute
        // effects or reads to the chosen witness. Resume keeps its partner.
        int count=radius*2;
        if (count==s->rows) --count;
        town_text(s,name,"var gb_n ="); town_u(s,name,count);
        town_text(s,name,"; if phase != 0u { gb_n = 1u ; } each gb_trial in gb_n { if phase == 0u {");
        town_text(s,name,"target = clock_neighbor ( self , tick , gb_trial ,");
        town_u(s,name,count); town_text(s,name,","); town_u(s,name,s->rows);
        town_text(s,name,") ; } turn_retry ( gb_tx ) ;");
    }
    // Capacity is a conservative upper bound. Only evaluated operands
    // make actual contacts, including a lazy read of the belief features.
    s->touches=s->features_read;
    while (!eat("}")) {
        Word w=*at; expect("when");
        ++s->rules;
        if (hexplain)
            fprintf(stderr,"intent %s rule %d at %s:%d\n",name.s,s->rules,w.path,w.line);
        town_text(s,w,"if"); town_expr(s,0,0); expect("{"); town_text(s,w,"{");
        if (on("probe") && !equal(at[1].s,"[")) {
            ++at;
            Word h=identifier();
            if (!s->model || !equal(h.s,s->belief.s)) problem(h,"unknown belief");
            expect("into");
            town_text(s,h,"let gb_guess = gb_forecast ( gb_tx , target , gb_mind , gb_x ) ; let gb_reply = turn_read ( gb_tx ,");
            town_word(s,s->fields[s->signal].name);
            town_text(s,h,"( target ) ) ; if gb_reply > 2u { : : panic ( \"invalid-signal\" ) ; } turn_write ( gb_tx ,");
            ++s->touches;
            s->loose |= UINT64_C(1)<<town_field(s,*at);
            town_cell(s,identifier(),0,1);
            town_text(s,h,", gb_reply ) ;");
            town_end(s,w,s->rules,1,radius);
        } else {
            while ((!on("finish") && !on("cancel") && !on("resume") && !on("again")) ||
                   equal(at[1].s,"[")) {
                if (on("}")) problem(*at,"end the rule with finish, cancel or resume");
                Word field=identifier();
                if (s->fields[town_field(s,field)].access==WS_LEDGER)
                    problem(field,"ledger changes require a balanced step");
                s->loose |= UINT64_C(1)<<town_field(s,field);
                town_text(s,field,"turn_write ( gb_tx ,");
                town_cell(s,field,0,0); expect("="); town_text(s,field,",");
                town_expr(s,0,0); expect(";"); town_text(s,field,") ;");
            }
            town_end(s,w,s->rules,0,radius);
        }
    }
    town_text(s,name,"}");
    if (radius) town_text(s,name,"}");
    if (s->touches>s->high) s->high=s->touches;
}
// A replay can change rule bodies, but it must preserve the meaning and
// ordering of stored columns, observations and goal kinds. Compare the
// actual declaration tokens, independent of whitespace and source paths.
static void town_layout(WorldSyntax *s) {
    size_t n=0;
    char *layout=NULL;
    for (int pass=0;pass<2;++pass) {
        if (pass) layout=take(n+3);
        n=0;
        for (int i=-2;i<s->ni;++i) {
            Word *p=i==-2 ? s->schema : i==-1 ? s->model : s->intents[i];
            if (!p) continue;
            for (;*p->s;++p) {
                if (i>=0 && equal(p->s,"{")) break;
                size_t len=strlen(p->s);
                if (strpbrk(p->s,"\"\\") || len+n+1>MAX_SOURCE) problem(*p,"invalid or oversized world layout");
                if (pass) {
                    layout[1+n]=' ';
                    memcpy(layout+2+n,p->s,len);
                }
                n+=1+len;
            }
        }
    }
    layout[0]='"'; layout[n+1]='"'; layout[n+2]=0;
    Word w=s->name;
    town_text(s,w,"fn world_receipt ( a : Agenda ) -> str { return clock_receipt ( a ,");
    w.s=layout;
    town_word(s,w);
    town_text(s,s->name,") ; }");
}

static void town_generate(WorldSyntax *s) {
    town_fields(s); town_model(s);
    Word w=s->name;
    town_text(s,w,"fn gb_propose ( gb_tx : Turn , gb_kind : u32 , target : u32 , phase : u32 , gb_mind : Belief , gb_x : [ u32 ] ) -> Proposal {");
    town_text(s,w,"let self = gb_tx . actor ; let tick = gb_tx . tick ;");
    for (int i=0;i<s->ni;++i) town_intent(s,i);
    town_text(s,w,"return Proposal ( 0u , phase , 1u , 0u , 0u , target ) ; }");
    town_text(s,w,"fn"); town_word(s,w);
    town_text(s,w,"( revisions : u32 , changes : u32 , slots : u32 ) -> Agenda {");
    if (s->agents>INT_MAX/s->rows) problem(w,"too many standing intents");
    town_text(s,w,"let gb_ag = clock_start (");
    town_u(s,w,s->cells); town_text(s,w,", revisions , changes , slots ,");
    town_u(s,w,s->features); town_text(s,w,","); town_u(s,w,s->keep); town_text(s,w,",");
    town_u(s,w,s->rows); town_text(s,w,","); town_u(s,w,s->high); town_text(s,w,",");
    town_u(s,w,s->agents*s->rows); town_text(s,w,","); town_u(s,w,s->seeds*s->rows);
    town_text(s,w,") ;");
    if (s->seeds) {
        town_text(s,w,"each self in"); town_u(s,w,s->rows); town_text(s,w,"{");
        for (int i=0;i<s->nf;i++) if (s->fields[i].initial) {
            Word field=s->fields[i].name;
            at=s->fields[i].initial;
            town_text(s,field,"world_seed ( gb_ag . world ,"); town_word(s,field);
            town_text(s,field,"( self ) ,");
            town_expr(s,2,0); expect(";");
            town_text(s,field,s->fields[i].access==WS_SIGNAL ? ", true ) ;" : ", false ) ;");
        }
        town_text(s,w,"}");
    }
    // Seed in descending priority order for linear agenda setup.
    for (int k=0;k<s->agents;++k) {
        int best=-1;
        for (int i=0;i<s->ni;++i)
            if (s->standing[i] && (best<0 || s->priority[i]>s->priority[best])) best=i;
        s->standing[best]=0;
        town_text(s,w,"each self in"); town_u(s,w,s->rows);
        town_text(s,w,"{ let gb_id = pursue ( gb_ag ,"); town_u(s,w,best+1);
        town_text(s,w,", self , self ,"); town_u(s,w,s->priority[best]);
        town_text(s,w,", 0u ) ; }");
    }
    town_text(s,w,"return gb_ag ; }");
    for (int i=0;i<s->ni;++i) {
        Word name=s->intents[i][1];
        town_text(s,name,"fn"); town_word(s,name);
        town_text(s,name,"( a : Agenda , actor : u32 , target : u32 , priority : u32 , deadline : u32 ) -> u32 { if target >=");
        town_u(s,name,s->rows);
        town_text(s,name,"{ return 0u ; } return pursue ( a ,");
        town_u(s,name,i+1); town_text(s,name,", actor , target , priority , deadline ) ; }");
    }
    if (s->moves) town_seek_functions(s);
    if (s->analyze) br_generate(s);
    town_layout(s);
    if (hexplain)
        fprintf(stderr,"world %s: %d entities, %d fields, %d intents, %d rules, %d observations, %d contacts per turn at most\n",
                w.s,s->rows,s->nf,s->ni,s->rules,s->features,s->high);
    w.s=""; town_word(s,w);
    if (nmodule==GB_DECLS) problem(w,"too many source files");
    modules[nmodule++]=s->code;
}
