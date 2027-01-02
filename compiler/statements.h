static int statement(void);
static int block(void) {
    if (++level>GB_DEPTH) problem(*at,"block nesting limit");
    int saved=nlocal, returned=0;
    expect("{"); gen("{\n");
    while (!eat("}")) {
        if (returned) problem(*at,"unreachable statement");
        returned=statement();
    }
    gen("}\n"); nlocal=saved; --level;
    return returned;
}
static int branch(int depth) {
    if (depth>GB_DEPTH) problem(*at,"conditional nesting limit");
    Word start=*at;
    Expr c=expression(1); require(start,c.type,TY_BOOL);
    // Keep Clang from treating an inlined (x == y) as an assignment typo.
    gen("if (!!%s)",c.value);
    int skip=ds_put(DS_FALSE,0);
    int a=block(), b=0;
    if (eat("else")) {
        int end=ds_put(DS_JUMP,0); ds_patch(skip); skip=end;
        gen("else {\n");
        b=eat("if")?branch(depth+1):block();
        gen("}\n");
    }
    ds_patch(skip);
    return a && b;
}
// A function cannot capture its caller's bindings. Without an incoming
// reference, writes through local aliases cannot outlive an iteration.
// A watch exposes a number but can retain a hidden history log.
static int reusable(const Effect *scope,int saved) {
    if (!scope->allocates || !scope->escapes) return scope->allocates;
    for (int j=0;j<saved;++j)
        if (retains(locals[j].field.type) || locals[j].history) return 0;
    return 1;
}
static void loop(Word w,int each) {
    Field index={0}; Expr n={0};
    if (each) {
        Word id=identifier(); expect("in");
        n=expression(1); require(w,n.type,TY_U32);
        index=(Field){id,TY_U32,++serial};
    }
    int saved=nlocal;
    Effect scope={effect,0,0}; effect=&scope;
    Code body={0}, *outer=sink; sink=&body;
    if (each) {
        ++level; bind_local(index,0,n.max?n.max-1:0); --level;
    } else {
        Expr c=expression(1); require(w,c.type,TY_BOOL);
        gen("if (!%s) break;\n",c.value);
    }
    ++loop_level; block(); --loop_level; nlocal=saved;
    effect=scope.outer; sink=outer;
    int cleanup=reusable(&scope,saved), mark=++serial;
    if (cleanup) gen("RcMark m%d=rc_mark();\n",mark);
    // Snapshot the bound before the first iteration, even for a bare var.
    if (each) gen("for (U v%d=0,b%d=%s;v%d<b%d;++v%d){\n",
                  index.id,index.id,n.value,index.id,index.id,index.id);
    else gen("for (;;) {\n");
    if (cleanup) gen("rc_rewind(m%d);\n",mark);
    gen("%s}\n",body.s);
    if (cleanup) gen("rc_rewind(m%d);\n",mark);
    free(body.s);
}
enum { MAKE_ORDER, MAKE_SUM, MAKE_BYTES, MAKE_SHRINK, MAKE_SIFT, MAKE_CLASSES };
static void producer_statement(Word w,int kind) {
    int fold=kind==MAKE_SUM, bytes=kind==MAKE_BYTES, shrink=kind==MAKE_SHRINK;
    int sift=kind==MAKE_SIFT, classes=kind==MAKE_CLASSES;
    if (in_rank) problem(w,"nested rank, fold, bytes, shrink, sift or distinguish producers are not supported");
    Word key=identifier(), order={0}, extra={0}, test={0}; int reverse=0;
    const char *initial="0u", *factor=NULL;
    if (fold) {
        if (eat("from")) {
            Expr seed=expression(1); require(w,seed.type,TY_U32); initial=seed.value;
        }
    } else {
        if (!bytes) { expect(","); order=identifier(); reverse=kind==MAKE_ORDER && eat("reverse"); }
        if (sift || classes) { expect(","); extra=identifier(); }
        temporary_storage();
    }
    if (classes) {
        expect("from"); Word source=*at; Expr colors=expression(1);
        require(source,colors.type,array_type(TY_U32));
        initial=materialize(colors.type,colors.value).value;
    }
    expect("by"); Word index=identifier();
    if (classes) { expect(","); test=identifier(); }
    expect("in"); Word limit=*at; Expr len=expression(1); require(classes?limit:w,len.type,TY_U32);
    if (sift) {
        len=materialize(TY_U32,len.value);
        expect(","); test=identifier(); expect("in");
        Expr tests=expression(1); require(w,tests.type,TY_U32);
        factor=tests.value;
    }
    if (fold) {
        expect("times"); Expr mul=expression(1); require(w,mul.type,TY_U32);
        factor=mul.value;
    }
    expect("{");
    int k=++serial, p=++serial, i=++serial;
    int j=(sift||classes)?++serial:0, f=(sift||classes)?++serial:0;
    if (fold) gen("U v%d;\n",k);
    else if (classes) gen("GbClasses s%d=gb_classes_start(%s,%s);\n",k,initial,len.value);
    else if (sift) gen("GbSift s%d=gb_sift_start(%s,%s);\n",k,len.value,factor);
    else if (shrink) gen("GbShrink s%d=gb_shrink_start(%s);\n",k,len.value);
    else if (bytes) {
        // Allocate the final immutable string once, before any scratch marks.
        gen("U n%d=%s; char *b%d=rc_vector(n%d,1);\n",k,len.value,k,k);
    }
    else {
        gen("GbArray v%d={rc_vector(%s,sizeof(U)),%s};\n",k,len.value,len.value);
        gen("GbArray v%d={rc_vector(%s,sizeof(U)),%s};\n",p,len.value,len.value);
    }
    int saved=nlocal, loops=loop_level;
    ++level; loop_level=0; in_rank=1;
    int input=shrink?array_type(TY_U32):TY_U32;
    bind_local((Field){index,input,i},0,UINT32_MAX);
    if (sift || classes) bind_local((Field){test,TY_U32,j},0,UINT32_MAX);
    // A shrink trial allocates its own sample even for a literal predicate.
    Effect scope={effect,shrink,0}; effect=&scope;
    Code producer={0}, *outer=sink; step=(Producer){0}; sink=&producer;
    while (!eat("yield")) {
        if (on("}")) problem(*at,"a producer needs a final yield");
        statement();
    }
    Word value=*at; Expr e=expression(1);
    require(classes?value:w,e.type,shrink||sift?TY_BOOL:TY_U32); expect(";");
    expect("}");
    gen("gb_result=%s;\n",e.value);
    effect=scope.outer;
    int cleanup=reusable(&scope,saved);
    if (cleanup) gen("rc_rewind(m%d);\n",i);
    sink=outer; --level; nlocal=saved; loop_level=loops; in_rank=0;
    if (cleanup) gen("RcMark m%d=rc_mark();\n",i);
    if (classes) {
        gen("for(U v%d=0;v%d<s%d.n;++v%d)\n",i,i,k,i);
        gen("for(U v%d=0;v%d<s%d.width;++v%d){U gb_result;\n",j,j,k,j);
        gen("%sgb_classes_edge(&s%d,v%d,v%d,gb_result);}\n",producer.s,k,i,j);
        free(producer.s);
        gen("gb_classes_finish(&s%d);\n",k);
        gen("GbArray v%d={s%d.id,s%d.n},v%d={s%d.rep,s%d.count},",
            k,k,k,p,k,k);
        gen("v%d={s%d.edge,s%d.count*s%d.width};\n",f,k,k,k);
        int t=array_type(TY_U32);
        bind_local((Field){key,t,k},0,UINT32_MAX);
        bind_local((Field){order,t,p},0,UINT32_MAX);
        bind_local((Field){extra,t,f},0,UINT32_MAX);
        return;
    }
    if (sift) {
        gen("while (s%d.candidate<s%d.proposals && s%d.index<s%d.tests) {\n",k,k,k,k);
        gen("U v%d=s%d.candidate,v%d=s%d.order[s%d.index]; bool gb_result;\n",i,k,j,k,k);
        gen("%sgb_sift_check(&s%d,gb_result);}\n",producer.s,k);
        free(producer.s);
        gen("U v%d=s%d.candidate; bool v%d=v%d<s%d.proposals;\n",k,k,p,k,k);
        gen("GbArray v%d={s%d.order,s%d.prefix};\n",f,k,k);
        bind_local((Field){key,TY_U32,k},0,UINT32_MAX);
        bind_local((Field){order,TY_BOOL,p},0,UINT32_MAX);
        bind_local((Field){extra,array_type(TY_U32),f},0,UINT32_MAX);
        return;
    }
    if (shrink) {
        gen("for (;;) {bool gb_result; GbArray v%d=gb_shrink_sample(&s%d);\n",i,k);
        gen("%sif (!gb_shrink_next(&s%d,gb_result)) break;}\n",producer.s,k);
        free(producer.s);
        gen("GbArray v%d=s%d.kept; bool v%d=s%d.found;\n",k,k,p,k);
        bind_local((Field){key,input,k},0,UINT32_MAX);
        bind_local((Field){order,TY_BOOL,p},0,UINT32_MAX);
        return;
    }
    if (bytes) {
        gen("for(U v%d=0;v%d<n%d;++v%d){U gb_result;\n",i,i,k,i);
        gen("%s",producer.s);
        gen("if(gb_result>255u)fail(\"invalid byte\");\n");
        gen("b%d[v%d]=(char)gb_result;}\nGbStr v%d={b%d,n%d};\n",k,i,k,k,k);
        free(producer.s);
        bind_local((Field){key,TY_STR,k},0,UINT32_MAX);
        return;
    }
    uint64_t width=(uint64_t)e.max+1;
    if (fold) {
        gen("RC_FOLD_WITH(v%d,%s,%s,%s,v%d,gb_result,\n",k,initial,len.value,factor,i);
        gen("%s);\n",producer.s);
        free(producer.s);
        bind_local((Field){key,TY_U32,k},0,UINT32_MAX);
        return;
    }
    if (can_advance(e.form)) {
        gen("RC_PROVEN_AFFINE(v%d.data,v%d.data,%s,%" PRIu64 "ULL,%d,v%d,v%d,%uu,%uu,%uu);\n",
            k,p,len.value,width,reverse,i,step.target,step.update.a,step.update.b,e.form.shift);
    } else {
        gen("RC_PROVEN_RANK_WITH(v%d.data,v%d.data,%s,%" PRIu64 "ULL,%d,v%d,gb_result,\n",
            k,p,len.value,width,reverse,i);
        gen("%s);\n",producer.s);
    }
    free(producer.s);
    int t=array_type(TY_U32);
    bind_local((Field){key,t,k},0,UINT32_MAX);
    bind_local((Field){order,t,p},0,UINT32_MAX);
}
static int statement(void) {
    if (in_rank) ++step.statements;
    Word w=*at;
    if (ds_live && !on("if") && !on("return") && !on("let")) ds_forbid(w);
    if (on("watch") && word_id(at[1].s)) {get();history_declare(w);}
    else if (on("replace") && word_id(at[1].s)) {get();history_change(w,2);}
    else if ((on("append") || on("undo")) && word_id(at[1].s)) {get();history_change(w,equal(w.s,"undo"));}
    else if (eat("let") || eat("var")) {
        Word id=identifier();
        int mut=equal(w.s,"var"), specified=eat(":")?parse_type():TY_VOID;
        expect("="); Expr e=expression(1); not_void(id,e); expect(";");
        if (specified) require(id,e.type,specified);
        Field f={id,e.type,++serial};
        gen("%s v%d=%s;\n",ty[e.type].c,f.id,e.value);
        bind_local(f,mut,mut?UINT32_MAX:e.max);
        ds_put(DS_BIND,(uint32_t)(nlocal-1));
        locals[nlocal-1].constant=!mut && e.constant;
        if (!mut) locals[nlocal-1].born=e.born;
    } else if (eat("return")) {
        if (in_rank) problem(w,"cannot return from a producer");
        if (eat(";")) { require(w,TY_VOID,active->type); gen("return;\n"); }
        else {
            Expr e=expression(1); not_void(w,e); require(w,e.type,active->type);
            ds_put(DS_RET,0);
            expect(";"); gen("return %s;\n",e.value);
        }
        return 1;
    } else if (eat("if")) return branch(0);
    else if (eat("while")) loop(w,0);
    else if (eat("each")) loop(w,1);
    else if (eat("rank")) producer_statement(w,MAKE_ORDER);
    else if (eat("fold")) producer_statement(w,MAKE_SUM);
    else if (on("distinguish") && word_id(at[1].s)) {
        ds_forbid(w); get(); producer_statement(w,MAKE_CLASSES);
    }
    else if (on("sift") && word_id(at[1].s)) {
        ds_forbid(w); get(); producer_statement(w,MAKE_SIFT);
    }
    else if (on("shrink") && word_id(at[1].s)) {
        ds_forbid(w); get(); producer_statement(w,MAKE_SHRINK);
    }
    else if (on("bytes") && word_id(at[1].s) && equal(at[2].s,"by")) {
        get(); producer_statement(w,MAKE_BYTES);
    }
    else if (eat("continue") || eat("break")) {
        if (!loop_level) problem(w,"'%s' outside a loop",w.s);
        expect(";"); gen("%s;\n",w.s);
    } else if (on("{")) return block();
    else {
        Expr left=expression(1);
        if (eat("=")) {
            if (!left.place) problem(w,"assignment requires a mutable binding, field or array element");
            Expr right=expression(1);
            require(w,right.type,left.type);
            if (retains(left.type)) retaining_write();
            if (in_rank && left.type==TY_U32 && left.form.base>0) {
                step.target=left.form.base;
                step.update=right.form;
            }
            gen("%s=%s;\n",left.place,right.value);
        } else if (left.type) problem(w,"unused value");
        expect(";");
    }
    return 0;
}
static void emit_body(Decl *f,Code *body) {
    sink=body; sink->n=0;
    at=f->body; active=f; nlocal=0; level=1;
    if (f->kind==D_DECIDE) { level=0; decide_body(f); return; }
    for (int j=0;j<f->nargs;++j) bind_local(f->fields[j],1,UINT32_MAX);
    signature(f); level=0;
    size_t sig=body->n;
    ds_live=gd_dims[f->id][0] || ws_kernel[f->id];
    if(ds_live) { ds_prog.arity=f->nargs;ds_prog.limit=0;ds_prog.n=0; }
    Effect summary={0}; effect=&summary;
    if(gd_dims[f->id][0] && equal(at[1].s,"first") && word_id(at[2].s))gd_first(f);
    else if(hsource[f->id-1])hbatch_body(f,hsource[f->id-1]);
    else if (!block() && f->type!=TY_VOID) problem(f->name,"missing return from '%s'",f->name.s);
    if (ds_live) {
        ds_live=0;
        if(ws_kernel[f->id])ws_save(f);
        if(gd_dims[f->id][0])gd_specialize(f,body,sig);
    }
    f->allocates=summary.allocates; effect=NULL;
    if (f->kind==D_JOB) {
        gen("static U __ra_job_%s(U a,U b,U c){return gb_fn%d(%s);}\n",f->name.s,f->id,
            f->nargs==1?"a":f->nargs==2?"a,b":"a,b,c");
    }
}

static void checked_module(void) {
    if (!nmodule) return;
    register_decls();
    hcollect();
    ws_collect();
    if (entry && njobs) problem(entry->name,"main and job entry points cannot be mixed");
    gen("#include \"checked_runtime.h\"\n#include \"proven_rank.h\"\n#include \"rc_fold.h\"\n#include \"history_log.h\"\n");
    gen("#include \"shrink.h\"\n");
    gen("#include \"sift.h\"\n");
    gen("#include \"classes.h\"\n");
    for (int t=TY_FIXED;t<ntypes;++t) record_type(t);
    for (int i=0;i<ndecl;++i) if (declarations[i].kind!=D_STRUCT) {
        signature(&declarations[i]); gen(";\n");
    }
    Code bodies[GB_DECLS]={0};
    for (int pass=1;pass>=0;--pass)
        for (int i=0;i<ndecl;++i)
            if (declarations[i].kind!=D_STRUCT && ws_kernel[declarations[i].id]==pass)
                emit_body(&declarations[i],&bodies[i]);
    resolve_effects();
    sink=&program; snapshot_visitors();
    fputs(program.s,out);
    program.n=0; program.s[0]=0;
    for (int i=0;i<ndecl;++i) {
        Code *body=&bodies[i];
        if (declarations[i].replay) emit_body(&declarations[i],body);
        if (body->s) { fputs(body->s,out); free(body->s); }
    }
    sink=&program;
    if (entry) {
        gen("int main(int argc,char **argv){gb_args(argc,argv);");
        if (entry->type==TY_VOID) gen("gb_fn%d();rc_reset();return 0;}\n",entry->id);
        else gen("int code=(int)gb_fn%d();rc_reset();return code;}\n",entry->id);
    }
    fputs(program.s,out);
}
