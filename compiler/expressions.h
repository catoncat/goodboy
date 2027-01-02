// Expressions are lowered into typed temporaries in evaluation order. An
// assignable expression also retains a place, evaluated exactly once.
static Expr expression(int min);
static Expr materialize(int t,const char *value) {
    if (t==TY_VOID) { gen("%s;\n",value); return (Expr){0}; }
    const char *v=fmtstr("t%d",++serial);
    gen("%s %s=%s;\n",ty[t].c,v,value);
    return (Expr){t,v,NULL,UINT32_MAX,0,{0},NULL};
}
// Checked functions have no references to the caller's locals. Loading a
// binding can therefore stay in the expression, even across calls. Loading
// an array element still takes an ordered snapshot because aliases can write.
static Expr direct_value(int t,const char *v) {
    return (Expr){t,v,NULL,UINT32_MAX,0,{0},NULL};
}
// The final operation of a statement is consumed immediately and once.
static Expr temporary(int type,const char *s) {
    if (type!=TY_VOID && nesting==1 && on(";")) return direct_value(type,s);
    return materialize(type,s);
}
// Splice only nontrapping operations on already evaluated operands. Spill
// long chains periodically to bound parenthesis depth and copying costs.
static Expr pure_value(int type,const char *s) {
    return strlen(s)<=160 ? direct_value(type,s) : temporary(type,s);
}
static int numeric(int type) { return type==TY_INT || type==TY_U32; }
static void not_void(Word w,Expr e) {
    if (e.type==TY_VOID) problem(w,"a void call has no value");
}
static int priority(const char *op) {
    if (!op[0]) return 0;
    if (!op[1]) {
        switch (op[0]) {
        case '|': return 3;
        case '^': return 4;
        case '&': return 5;
        case '<': case '>': return 7;
        case '+': case '-': return 9;
        case '*': case '/': case '%': return 10;
        default: return 0;
        }
    }
    if (op[2]) return 0;
    if (op[0]==op[1]) {
        if (op[0]=='|') return 1;
        if (op[0]=='&') return 2;
        if (op[0]=='<' || op[0]=='>') return 8;
    }
    if (op[1]=='=') {
        if (op[0]=='=' || op[0]=='!') return 6;
        if (op[0]=='<' || op[0]=='>') return 7;
    }
    return 0;
}
static Expr binary(Word op,Expr a,Expr b) {
    const char *s=op.s, *l=a.value, *r=b.value;
    not_void(op,a); require(op,b.type,a.type);
    int t=a.type, p=priority(s);
    // Keep the two operands distinct for backends that diagnose x==x.
    if ((p==6 || p==7) && equal(l,r)) r=materialize(t,r).value;
    if (t==TY_STR && equal(s,"+")) {
        temporary_storage();
        return temporary(TY_STR,fmtstr("gb_concat(%s,%s)",l,r));
    }
    if (t==TY_STR && p==6)
        return temporary(TY_BOOL,fmtstr("%sgb_equal(%s,%s)",*s=='!'?"!":"",l,r));
    if (p==6 && t==TY_BOOL)
        return pure_value(TY_BOOL,fmtstr("(%s%s%s)",l,s,r));
    if (t==TY_F64) {
        if (p==6 || p==7) return pure_value(TY_BOOL,fmtstr("(%s%s%s)",l,s,r));
        if (p==9 || (p==10 && *s!='%')) return temporary(t,fmtstr("%s%s%s",l,s,r));
        problem(op,"invalid f64 operator '%s'",s);
    }
    if (!numeric(t)) problem(op,"operator '%s' has no meaning for %s",s,ty[t].name);
    if (p==6 || p==7) return pure_value(TY_BOOL,fmtstr("(%s%s%s)",l,s,r));
    if (p==8) {
        require(op,t,TY_U32);
        if (b.constant && b.max>=32) problem(op,"shift count outside 0..31");
        Expr e=b.constant?pure_value(t,fmtstr("(%s%s%s)",l,s,r)):
            temporary(t,fmtstr("%s %s gb_shift(%s)",l,s,r));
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
    Expr e=pure_value(t,*s=='^'?fmtstr("((U)(%s) ^ (%s))",l,r):fmtstr("(%s %s %s)",l,s,r));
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
    if (strchr(p,'.')) {
        if (p[strspn(p,"0123456789.")]) problem(w,"invalid decimal literal");
        char *end;
        double f=strtod(p,&end);
        if (*end || !isfinite(f) || (f==0 && strpbrk(p,"123456789")))
            problem(w,"decimal literal out of range");
        return direct_value(TY_F64,fmtstr("%.17e",f));
    }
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
    // Leading zeroes in Goodboy are decimal. Strip them before emitting C.
    while (n>1 && *p=='0') { --n; ++p; }
    Expr e=direct_value(u?TY_U32:TY_INT,u?p:fmtstr("%sLL",p));
    if (u) { e.constant=1; e.max=(uint32_t)x; e.form=literal_form(e.max); }
#ifdef GOODBOY_NATIVE
    if (gb_collect_numbers) e.value=gb_add_number(x,u);
#endif
    return e;
}
static Expr literal(Word w) {
    size_t n=strlen(w.s), len=0, used=0;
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
        ++len;
        if (c>=32 && c<=126 && c!='"' && c!='\\' && c!='?') bytes[used++]=(char)c;
        else {
            bytes[used++]='\\'; bytes[used++]='0'+(c>>6);
            bytes[used++]='0'+((c>>3)&7); bytes[used++]='0'+(c&7);
        }
    }
    bytes[used]=0;
    return temporary(TY_STR,fmtstr("(GbStr){\"%s\",%d}",bytes,(int)len));
}
enum { GB_ALLOC=1, GB_KEEP=2, GB_FRESH=4 };
typedef struct { const char *name, *symbol; int result, effects, argc, args[8]; } Builtin;
#define GB_ARRAY(t) (-(t))
#define GB_TYPE(...)
#define GB_BIND(name,fn,t,effects,n,...) {#name,#fn,t,effects,n,{__VA_ARGS__}},
static const Builtin builtins[]={
#include "interfaces.h"
    {NULL,NULL,0,0,0,{0}}
};
#undef GB_BIND
#undef GB_TYPE
#undef GB_ARRAY
static int bound_type(int code) { return code<0 ? array_type(-code) : code; }
static const Builtin *builtin(const char *name) {
    const Builtin *b=builtins;
    while (b->name && !equal(b->name,name)) ++b;
    return b->name?b:NULL;
}
static void arity(Word w,int actual,int count) {
    if (count!=actual) problem(w,"'%s' expects %d arguments, got %d",w.s,count,actual);
}
#include "snapshot.h"
static Expr call(Word w,const Expr *self,int standard,int trial) {
    Expr args[GB_ARGS]; int n=0;
    if (self) { not_void(w,*self); args[n++]=*self; }
    while (!on(")")) {
        if (n==GB_ARGS) problem(w,"too many arguments");
        Expr e=expression(1); not_void(w,e); args[n++]=e;
        if (!eat(",")) break;
    }
    expect(")");
    const char *name=w.s;
    Decl *d=standard ? NULL : find_decl(name);
    if (trial && (!d || d->kind!=D_FN || d->type==TY_VOID))
        problem(w,"trial requires a value-returning function");
    if (!d && equal(name,"snapshot")) {
        arity(w,n,1);
        ds_forbid(w);
        int t=args[0].type;
        snapshot_type(w,t);
        Expr result=materialize(t,args[0].value);
        if (snapshot_types[t]) {
            temporary_storage();
            gen("gb_snapshot(&%s,gb_walk%d);\n",result.value,t);
        }
        return result;
    }
    if (!d && (equal(name,"show") || equal(name,"len") || equal(name,"u32") || equal(name,"int") || equal(name,"f64"))) {
        arity(w,n,1);
        Expr x=args[0];
        if (equal(name,"len")) {
            if (ty[x.type].element) return direct_value(TY_U32,fmtstr("%s.size",x.value));
            require(w,x.type,TY_STR);
            return temporary(TY_U32,fmtstr("gb_size(%s)",x.value));
        }
        if (equal(name,"u32") && x.type==TY_BOOL)
            return temporary(TY_U32,fmtstr("(U)%s",x.value));
        if (x.type==TY_F64) {
            if (equal(name,"f64")) { x.place=NULL; return x; }
            if (equal(name,"int")) return temporary(TY_INT,fmtstr("gb_fint(%s)",x.value));
            if (equal(name,"u32")) return temporary(TY_U32,fmtstr("gb_fuint(%s)",x.value));
            temporary_storage();
            return temporary(TY_STR,fmtstr("gb_show_float(%s)",x.value));
        }
        if (!numeric(x.type)) problem(w,"'%s' expects an integer",name);
        if (equal(name,"f64")) return temporary(TY_F64,fmtstr("(double)%s",x.value));
        if (equal(name,"show")) {
            temporary_storage();
            return temporary(TY_STR,fmtstr("gb_show((int64_t)%s)",x.value));
        }
        int t=equal(name,"int")?TY_INT:TY_U32;
        if (t==x.type) { x.place=NULL; return x; }
        return temporary(t,fmtstr("(%s)%s",ty[t].c,x.value));
    }
    int result, fresh=0;
    const char *callee;
    int record=d && d->kind==D_STRUCT;
    if (d) {
        arity(w,n,d->nargs); result=d->type;
        if (!record && !trial) {
            call_effect(d);
            for (int i=0;i<n;++i) if (args[i].type>TY_STR) retaining_write();
        }
        for (int i=0;i<n;++i) require(w,args[i].type,d->fields[i].type);
        callee=record?fmtstr("(%s)",ty[result].c):fmtstr("gb_fn%d",d->id);
    } else {
        const Builtin *b=builtin(name);
        if (!b) problem(w,"unknown function '%s'",name);
        arity(w,n,b->argc);
        for (int i=0;i<n;++i) require(w,args[i].type,bound_type(b->args[i]));
        result=bound_type(b->result); callee=b->symbol;
        if (b->effects & GB_ALLOC) temporary_storage();
        if (b->effects & GB_KEEP) retained_by(args[0].born);
        fresh=b->effects & GB_FRESH;
    }
    int scope=0;
    if (trial) {
        uses_trial=1;
        scope=++serial;
        snapshot_type(w,result);
        if (retains(result)) temporary_storage();
        // Evaluate all arguments in the caller. One shared map preserves
        // aliases between arguments as well as cycles within each argument.
        for (int i=0;i<n;++i) {
            snapshot_type(w,args[i].type);
            args[i]=materialize(args[i].type,args[i].value);
        }
        gen("RcParent parent%d=rc_enter_trial(); GbCopies args%d={0};\n",scope,scope);
        for (int i=0;i<n;++i) if (snapshot_types[args[i].type])
            gen("gb_walk%d(&args%d,&%s);\n",args[i].type,scope,args[i].value);
        gen("gb_copies_finish(&args%d);\n",scope);
    }
    size_t bytes=1;
    for (int i=0;i<n;++i) bytes+=strlen(args[i].value)+1;
    char *params=take(bytes), *next=params;
    for (int i=0;i<n;++i) {
        if (i) *next++=',';
        size_t len=strlen(args[i].value);
        memcpy(next,args[i].value,len); next+=len;
    }
    *next=0;
    if (trial) {
        Expr value=materialize(result,fmtstr("%s(%s)",callee,params));
        gen("void *scratch%d=rc_leave_trial(parent%d);\n",scope,scope);
        if (retains(result))
            gen("gb_export_trial(&%s,%s);\n",value.value,snapshot_visitor(result));
        gen("rc_free_trial(scratch%d);\n",scope);
        return value;
    }
    Expr value=temporary(result,fmtstr("%s%c%s%c",callee,record?'{':'(',params,record?'}':')'));
    if (fresh) value.born=effect;
    return value;
}
static Expr primary(void) {
    Word w=get();
    const char *s=w.s;
    Expr e;
    if (equal(s,"(")) { e=expression(1); expect(")"); }
    else if (equal(s,"true") || equal(s,"false")) {
        e=direct_value(TY_BOOL,s); ds_put(DS_CONST,*s=='t');
    }
    else if (*s=='"') { ds_forbid(w); e=literal(w); }
    else if (isdigit((unsigned char)*s)) {
        e=number_value(w);
        if (e.type==TY_U32) ds_put(DS_CONST,e.max); else ds_forbid(w);
    }
    else if (equal(s,"new")) {
        ds_forbid(w);
        int t=parse_type();
        expect("["); Expr n=expression(1); expect("]"); require(w,n.type,TY_U32);
        temporary_storage();
        e=temporary(array_type(t),fmtstr("(GbArray){rc_vector(%s,sizeof(%s)),%s}",n.value,ty[t].c,n.value));
    } else if (equal(s,"!") || equal(s,"-") || equal(s,"~")) {
        if (equal(s,"-") && on("9223372036854775808")) {
            ds_forbid(w);
            get(); e=temporary(TY_INT,"INT64_MIN");
        } else {
            Expr a=expression(11);
            if (*s=='!') { require(w,a.type,TY_BOOL); ds_put(DS_NOT,0); e=temporary(TY_BOOL,fmtstr("!%s",a.value)); }
            else {
                ds_put(*s=='-'?DS_NEG:DS_INV,0);
                if (a.type==TY_F64 && *s=='-') return temporary(TY_F64,fmtstr("-%s",a.value));
                if (!numeric(a.type)) problem(w,"expected integer operand");
                e=temporary(a.type,fmtstr("(%s)(%s(%s)%s)",ty[a.type].c,s,
                                           a.type==TY_INT?"uint64_t":"U",a.value));
            }
        }
    } else if (equal(s,":") && eat(":")) {
        ds_forbid(w);
        Word key=get();
        if (!word_id(key.s)) problem(key,"expected a standard operation");
        expect("("); e=call(key,NULL,1,0);
    } else if (equal(s,"trial") && word_id(at->s) && !reserved(at->s) && equal(at[1].s,"(")) {
        ds_forbid(w);
        Word key=get();
        expect("("); e=call(key,NULL,0,1);
    } else if (!word_id(s)) problem(w,"expected expression, found '%s'",s);
    else if (eat("(")) { ds_forbid(w); e=call(w,NULL,0,0); }
    else {
        Local *v=lookup(w);
        ds_put(DS_READ,(uint32_t)(v-locals));
        const char *name=v->name;
        e=direct_value(v->field.type,name);
        e.place=v->writable?name:NULL;
        e.max=v->max;
        e.constant=v->constant;
        e.born=v->born;
        if (e.type==TY_U32) e.form=v->constant?literal_form(v->max):variable_form(v->field.id);
    }
    while (on("[") || on(".")) {
        ds_forbid(w);
        if (eat("[")) {
            Expr k=expression(1); expect("]"); require(w,k.type,TY_U32);
            if (e.type==TY_STR) {
                e=temporary(TY_U32,fmtstr("gb_at(%s,%s)",e.value,k.value)); e.max=255;
            } else {
                int el=ty[e.type].element;
                if (!el) problem(w,"cannot index %s",ty[e.type].name);
                // Parentheses and field selection preserve an assignment target.
                // Take the checked address before evaluating the RHS. Reads
                // copy the element immediately, before an alias can change it.
                Word *tail=at;
                while (equal(tail->s,")") || (equal(tail->s,".") && word_id(tail[1].s)))
                    tail+=equal(tail->s,")")?1:2;
                const char *slot=fmtstr("((%s*)%s.data)[rc_index(%s,%s.size)]",
                                        ty[el].c,e.value,k.value,e.value);
                if (equal(tail->s,"=")) {
                    int id=++serial;
                    gen("%s *p%d=&%s;\n",ty[el].c,id,slot);
                    e=direct_value(el,fmtstr("(*p%d)",id));
                    e.place=e.value;
                } else e=temporary(el,slot);
            }
        } else {
            get(); Word key=identifier();
            if (eat("(")) { e=call(key,&e,0,0); continue; }
            Decl *d=ty[e.type].record;
            if (!d) problem(key,"expected a record, got %s",ty[e.type].name);
            int i=0; while (i<d->nargs && !equal(d->fields[i].name.s,key.s)) ++i;
            if (i==d->nargs) problem(key,"no field '%s' in %s",key.s,d->name.s);
            Field f=d->fields[i];
            // A field is read from a local record copy. Array-backed record
            // values were captured above. Keep the original target for writes.
            const char *place=e.place?fmtstr("%s.f%d",e.place,f.id):NULL;
            e=pure_value(f.type,fmtstr("%s.f%d",e.value,f.id));
            e.place=place;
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
            int skip=ds_put(p==1?DS_OR:DS_AND,0);
            Expr right=expression(p+1); require(op,right.type,TY_BOOL);
            ds_patch(skip);
            gen("%s=%s;\n}\n",v.value,right.value);
            e=v;
        } else {
            Expr b=expression(p+1);
            e=binary(op,e,b);
            if (ds_live) ds_binary(op.s);
        }
    }
    --nesting; return e;
}
