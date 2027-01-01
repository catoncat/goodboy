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
    gen("if (%s)",c.value);
    int a=block(), b=0;
    if (eat("else")) {
        gen("else {\n");
        b=eat("if")?branch(depth+1):block();
        gen("}\n");
    }
    return a && b;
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
    int cleanup=scope.allocates && !scope.escapes, mark=++serial;
    if (cleanup) gen("RcMark m%d=rc_mark();\n",mark);
    if (each) gen("for (U v%d=0;v%d<%s;++v%d){\n",index.id,index.id,n.value,index.id);
    else gen("for (;;) {\n");
    if (cleanup) gen("rc_rewind(m%d);\n",mark);
    gen("%s}\n",body.s);
    if (cleanup) gen("rc_rewind(m%d);\n",mark);
    free(body.s);
}
static void ranking(Word w,int fold) {
    if (in_rank) problem(w,"nested rank or fold producers are not supported");
    Word key=identifier(), order={0}; int reverse=0;
    const char *initial="0u", *factor=NULL;
    if (fold) {
        if (eat("from")) {
            Expr seed=expression(1); require(w,seed.type,TY_U32); initial=seed.value;
        }
    } else {
        expect(","); order=identifier(); reverse=eat("reverse"); temporary_storage();
    }
    expect("by"); Word index=identifier(); expect("in");
    Expr len=expression(1); require(w,len.type,TY_U32);
    if (fold) {
        expect("times"); Expr mul=expression(1); require(w,mul.type,TY_U32);
        factor=mul.value;
    }
    expect("{");
    int k=++serial, p=++serial, i=++serial;
    if (fold) gen("U v%d;\n",k);
    else {
        gen("GbArray v%d={rc_vector(%s,sizeof(U)),%s};\n",k,len.value,len.value);
        gen("GbArray v%d={rc_vector(%s,sizeof(U)),%s};\n",p,len.value,len.value);
    }
    int saved=nlocal, loops=loop_level;
    ++level; loop_level=0; in_rank=1;
    bind_local((Field){index,TY_U32,i},0,UINT32_MAX);
    Effect scope={effect,0,0}; effect=&scope;
    Code producer={0}, *outer=sink; step=(Producer){0}; sink=&producer;
    while (!eat("yield")) {
        if (on("}")) problem(*at,"a producer needs a final yield");
        statement();
    }
    Expr e=expression(1); require(w,e.type,TY_U32); expect(";");
    expect("}");
    gen("gb_result=%s;\n",e.value);
    effect=scope.outer;
    int cleanup=scope.allocates && !scope.escapes;
    if (cleanup) gen("rc_rewind(m%d);\n",i);
    sink=outer; --level; nlocal=saved; loop_level=loops; in_rank=0;
    if (cleanup) gen("RcMark m%d=rc_mark();\n",i);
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
    if (eat("let") || eat("var")) {
        Word id=identifier();
        int mut=equal(w.s,"var"), specified=eat(":")?parse_type():TY_VOID;
        expect("="); Expr e=expression(1); not_void(id,e); expect(";");
        if (specified) require(id,e.type,specified);
        Field f={id,e.type,++serial};
        gen("%s v%d=%s;\n",ty[e.type].c,f.id,e.value);
        bind_local(f,mut,mut?UINT32_MAX:e.max);
        locals[nlocal-1].constant=!mut && e.constant;
    } else if (eat("return")) {
        if (in_rank) problem(w,"cannot return from a producer");
        if (eat(";")) { require(w,TY_VOID,active->type); gen("return;\n"); }
        else {
            Expr e=expression(1); not_void(w,e); require(w,e.type,active->type);
            expect(";"); gen("return %s;\n",e.value);
        }
        return 1;
    } else if (eat("if")) return branch(0);
    else if (eat("while")) loop(w,0);
    else if (eat("each")) loop(w,1);
    else if (eat("rank")) ranking(w,0);
    else if (eat("fold")) ranking(w,1);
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
static void checked_module(void) {
    if (!nmodule) return;
    register_decls();
    if (entry && njobs) problem(entry->name,"main and job entry points cannot be mixed");
    gen("#include \"checked_runtime.h\"\n#include \"proven_rank.h\"\n#include \"rc_fold.h\"\n");
    for (int t=TY_FIXED;t<ntypes;++t) record_type(t);
    for (int i=0;i<ndecl;++i) if (declarations[i].kind!=D_STRUCT) {
        signature(&declarations[i]); gen(";\n");
    }
    for (int i=0;i<ndecl;++i) {
        Decl *f=&declarations[i];
        if (f->kind==D_STRUCT) continue;
        at=f->body; active=f; nlocal=0; level=1;
        for (int j=0;j<f->nargs;++j) bind_local(f->fields[j],1,UINT32_MAX);
        signature(f); level=0;
        Effect summary={0}; effect=&summary;
        if (!block() && f->type!=TY_VOID) problem(f->name,"missing return from '%s'",f->name.s);
        f->allocates=summary.allocates; f->analyzed=1; effect=NULL;
        if (f->kind==D_JOB) {
            gen("static U __ra_job_%s(U a,U b,U c){return gb_fn%d(%s);}\n",f->name.s,f->id,
                f->nargs==1?"a":f->nargs==2?"a,b":"a,b,c");
        }
    }
    if (entry) {
        gen("int main(int argc,char **argv){gb_args(argc,argv);");
        if (entry->type==TY_VOID) gen("gb_fn%d();return 0;}\n",entry->id);
        else gen("return (int)gb_fn%d();}\n",entry->id);
    }
    fputs(program.s,out);
}
