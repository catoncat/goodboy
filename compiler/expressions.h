// Expressions are lowered into typed temporaries in evaluation order. An
// assignable expression also retains a place, evaluated exactly once.
static Expr expression(int min);
static Expr temporary(int t,const char *value) {
    if (t==TY_VOID) { gen("%s;\n",value); return (Expr){0}; }
    const char *v=fmtstr("t%d",++serial);
    gen("%s %s=%s;\n",ty[t].c,v,value);
    return (Expr){t,v,NULL,UINT32_MAX,0,{0}};
}
static Expr capture(int t,const char *v,const char *place) {
    Expr e=temporary(t,v);
    e.place=place;
    return e;
}
static int numeric(int type) { return type==TY_INT || type==TY_U32; }
static void not_void(Word w,Expr e) {
    if (e.type==TY_VOID) problem(w,"a void call has no value");
}
static int priority(const char *op) {
    static const char *const ops[][5]={
        {NULL},{"||",NULL},{"&&",NULL},{"|",NULL},{"^",NULL},{"&",NULL},
        {"==","!=",NULL},{"<","<=",">",">=",NULL},{"<<",">>",NULL},
        {"+","-",NULL},{"*","/","%",NULL}};
    for (int p=1;p<=10;++p)
        for (int j=0;ops[p][j];++j) if (equal(ops[p][j],op)) return p;
    return 0;
}
static Expr binary(Word op,Expr a,Expr b) {
    const char *s=op.s, *l=a.value, *r=b.value;
    not_void(op,a); require(op,b.type,a.type);
    int t=a.type, p=priority(s);
    if (t==TY_STR && equal(s,"+")) {
        temporary_storage();
        return temporary(TY_STR,fmtstr("gb_concat(%s,%s)",l,r));
    }
    if (t==TY_STR && p==6)
        return temporary(TY_BOOL,fmtstr("%sgb_equal(%s,%s)",*s=='!'?"!":"",l,r));
    if (p==6 && t==TY_BOOL)
        return temporary(TY_BOOL,fmtstr("%s%s%s",l,s,r));
    if (!numeric(t)) problem(op,"operator '%s' has no meaning for %s",s,ty[t].name);
    if (p==6 || p==7) return temporary(TY_BOOL,fmtstr("%s%s%s",l,s,r));
    if (p==8) {
        require(op,t,TY_U32);
        if (b.constant && b.max>=32) problem(op,"shift count outside 0..31");
        Expr e=temporary(t,fmtstr("%s %s gb_shift(%s)",l,s,r));
        if (b.constant && *s=='>') {
            e.max=a.max>>b.max;
            if (a.form.base && a.form.shift+b.max<32) {
                e.form=a.form;
                e.form.shift+=b.max;
            }
        }
        if (b.constant && *s=='<' && a.max<=(UINT32_MAX>>b.max)) e.max=a.max<<b.max;
        return e;
    }
    if (*s=='/' || *s=='%') {
        Expr e=temporary(t,fmtstr("gb_%cdiv(%s,%s,%d)",t==TY_INT?'i':'u',l,r,*s=='%'));
        if (t==TY_U32 && b.constant && b.max)
            e.max=(*s=='%')?b.max-1:a.max/b.max;
        return e;
    }
    if (t==TY_INT)
        return temporary(t,fmtstr("(int64_t)((uint64_t)%s%s(uint64_t)%s)",l,s,r));
    Expr e=temporary(t,fmtstr("(U)(%s %s %s)",l,s,r));
    e.form=combine_form(*s,a.form,b.form);
    if (e.form.base==-1) { e.max=e.form.b; e.constant=1; return e; }
    // These intervals are mathematical upper bounds, never profile hints.
    // Saturate at the type maximum if unsigned arithmetic might wrap.
    if (*s=='&') e.max=a.max<b.max?a.max:b.max;
    if (*s=='+' && a.max<=UINT32_MAX-b.max) e.max=a.max+b.max;
    if (*s=='*' && (!b.max || a.max<=UINT32_MAX/b.max)) e.max=a.max*b.max;
    return e;
}
static Expr number_value(Word w) {
    const char *p=w.s;
    size_t n=strlen(p);
    int u=p[n-1]=='u';
    n-=u;
    uint64_t limit=u ? UINT32_MAX : INT64_MAX, x=0;
    for (size_t i=0;i<n;++i) {
        if (p[i]<'0' || p[i]>'9') problem(w,"invalid integer '%s'",p);
        unsigned v=(unsigned)(p[i]-'0');
        if (x>(limit-v)/10) problem(w,"integer out of range");
        x=10*x+v;
    }
    Expr e=temporary(u?TY_U32:TY_INT,fmtstr("%" PRIu64 "%s",x,u?"u":"LL"));
    if (u) { e.constant=1; e.max=(uint32_t)x; e.form=literal_form(e.max); }
    return e;
}
static Expr literal(Word w) {
    size_t n=strlen(w.s), len=0;
    char *bytes=take(4*n+1);
    for (size_t i=1;i+1<n;++i) {
        unsigned char c=(unsigned char)w.s[i];
        if (c=='\\') {
            switch (w.s[++i]) {
            case 'n': c='\n'; break;
            case 'r': c='\r'; break;
            case 't': c='\t'; break;
            case '0': c=0; break;
            case '"': c='"'; break;
            case '\\': c='\\'; break;
            default: problem(w,"invalid escape sequence");
            }
        }
        snprintf(bytes+4*len++,5,"\\%03o",c);
    }
    return temporary(TY_STR,fmtstr("(GbStr){\"%s\",%zu}",bytes,len));
}
typedef struct { const char *name, *symbol; int result, argc, args[3]; } Builtin;
static const Builtin builtins[]={
    {"argc","gb_argc",TY_U32,0,{0}}, {"arg","gb_arg",TY_STR,1,{TY_U32}},
    {"read_line","gb_read_line",TY_STR,0,{0}}, {"eof","gb_eof",TY_BOOL,0,{0}},
    {"slice","gb_slice",TY_STR,3,{TY_STR,TY_U32,TY_U32}},
    {"parse","gb_parse",TY_INT,1,{TY_STR}}, {"print","gb_print",TY_VOID,1,{TY_STR}},
    {"write","gb_write",TY_VOID,1,{TY_STR}}, {"byte","gb_byte",TY_U32,2,{TY_STR,TY_U32}},
    {NULL,NULL,0,0,{0}}
};
static void arity(Word w,int actual,int count) {
    if (count!=actual) problem(w,"'%s' expects %d arguments, got %d",w.s,count,actual);
}
static Expr call(Word w) {
    Expr args[GB_ARGS]; int n=0;
    while (!on(")")) {
        if (n==GB_ARGS) problem(w,"too many arguments");
        Expr e=expression(1); not_void(w,e); args[n++]=e;
        if (!eat(",")) break;
    }
    expect(")");
    const char *name=w.s;
    Decl *d=find_decl(name);
    if (!d && (equal(name,"show") || equal(name,"len") || equal(name,"u32") || equal(name,"int"))) {
        arity(w,n,1);
        Expr x=args[0];
        if (equal(name,"len")) {
            if (ty[x.type].element) return temporary(TY_U32,fmtstr("%s.size",x.value));
            require(w,x.type,TY_STR);
            return temporary(TY_U32,fmtstr("gb_length(%s)",x.value));
        }
        if (!numeric(x.type)) problem(w,"'%s' expects an integer",name);
        if (equal(name,"show")) {
            temporary_storage();
            return temporary(TY_STR,fmtstr("gb_show((int64_t)%s)",x.value));
        }
        int t=equal(name,"int")?TY_INT:TY_U32;
        if (t==x.type) { x.place=NULL; return x; }
        return temporary(t,fmtstr("(%s)%s",ty[t].c,x.value));
    }
    int result;
    const char *callee;
    int record=d && d->kind==D_STRUCT;
    if (d) {
        arity(w,n,d->nargs); result=d->type;
        if (!record) {
            // Unknown or recursive callees may allocate, even with a scalar
            // result (e.g. a helper returning the length of the next line).
            if (!d->analyzed || d->allocates) temporary_storage();
            for (int i=0;i<n;++i) if (args[i].type>=TY_FIXED) retaining_write();
        }
        for (int i=0;i<n;++i) require(w,args[i].type,d->fields[i].type);
        callee=record?fmtstr("(%s)",ty[result].c):fmtstr("gb_fn%d",d->id);
    } else {
        const Builtin *b=builtins;
        while (b->name && !equal(b->name,name)) ++b;
        if (!b->name) problem(w,"unknown function '%s'",name);
        arity(w,n,b->argc);
        for (int i=0;i<n;++i) require(w,args[i].type,b->args[i]);
        result=b->result; callee=b->symbol;
        if (equal(name,"read_line")) temporary_storage();
    }
    char *params=take((size_t)n*20+1);
    for (int i=0;i<n;++i) {
        if (i) strcat(params,",");
        strcat(params,args[i].value);
    }
    return temporary(result,fmtstr("%s%c%s%c",callee,record?'{':'(',params,record?'}':')'));
}
static Expr primary(void) {
    Word w=get();
    const char *s=w.s;
    Expr e;
    if (equal(s,"(")) { e=expression(1); expect(")"); }
    else if (equal(s,"true") || equal(s,"false")) e=temporary(TY_BOOL,s);
    else if (*s=='"') e=literal(w);
    else if (isdigit((unsigned char)*s)) e=number_value(w);
    else if (equal(s,"new")) {
        int t=parse_type();
        expect("["); Expr n=expression(1); expect("]"); require(w,n.type,TY_U32);
        temporary_storage();
        e=temporary(array_type(t),fmtstr("(GbArray){rc_vector(%s,sizeof(%s)),%s}",n.value,ty[t].c,n.value));
    } else if (equal(s,"!") || equal(s,"-") || equal(s,"~")) {
        if (equal(s,"-") && on("9223372036854775808")) {
            get(); e=temporary(TY_INT,"INT64_MIN");
        } else {
            Expr a=expression(11);
            if (*s=='!') { require(w,a.type,TY_BOOL); e=temporary(TY_BOOL,fmtstr("!%s",a.value)); }
            else {
                if (!numeric(a.type)) problem(w,"expected integer operand");
                e=temporary(a.type,fmtstr("(%s)(%s(%s)%s)",ty[a.type].c,s,
                                           a.type==TY_INT?"uint64_t":"U",a.value));
            }
        }
    } else if (!word_id(s)) problem(w,"expected expression, found '%s'",s);
    else if (eat("(")) e=call(w);
    else {
        Local *v=lookup(w);
        const char *name=fmtstr("v%d",v->field.id);
        e=capture(v->field.type,name,v->writable?name:NULL);
        e.max=v->max;
        e.constant=v->constant;
        if (e.type==TY_U32) e.form=v->constant?literal_form(v->max):variable_form(v->field.id);
    }
    while (on("[") || on(".")) {
        if (eat("[")) {
            Expr k=expression(1); expect("]"); require(w,k.type,TY_U32);
            if (e.type==TY_STR) {
                e=temporary(TY_U32,fmtstr("gb_byte(%s,%s)",e.value,k.value)); e.max=255;
            } else {
                int el=ty[e.type].element;
                if (!el) problem(w,"cannot index %s",ty[e.type].name);
                const char *loc=fmtstr("p%d",++serial);
                gen("%s *%s=&((%s *)%s.data)[rc_index(%s,%s.size)];\n",
                    ty[el].c,loc,ty[el].c,e.value,k.value,e.value);
                const char *slot=fmtstr("(*%s)",loc);
                e=capture(el,slot,slot);
            }
        } else {
            get(); Word key=identifier(); Decl *d=ty[e.type].record;
            if (!d) problem(key,"expected a record, got %s",ty[e.type].name);
            int i=0; while (i<d->nargs && !equal(d->fields[i].name.s,key.s)) ++i;
            if (i==d->nargs) problem(key,"no field '%s' in %s",key.s,d->name.s);
            Field f=d->fields[i];
            e=capture(f.type,fmtstr("%s.f%d",e.value,f.id),
                      e.place?fmtstr("%s.f%d",e.place,f.id):NULL);
        }
    }
    return e;
}
static Expr expression(int min) {
    if (++nesting>GB_DEPTH) problem(*at,"expression nesting limit");
    Expr e=primary();
    for (;;) {
        int p=priority(at->s);
        if (p<min) break;
        Word op=get();
        if (p==1 || p==2) {
            require(op,e.type,TY_BOOL);
            Expr v=temporary(TY_BOOL,e.value);
            gen("if (%s%s) {\n",p==1?"!":"",v.value);
            Expr right=expression(p+1); require(op,right.type,TY_BOOL);
            gen("%s=%s;\n}\n",v.value,right.value);
            e=v;
        } else {
            Expr b=expression(p+1);
            e=binary(op,e,b);
        }
    }
    --nesting; return e;
}
