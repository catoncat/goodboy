// The checked language shares the lexer with compatibility modules. Every
// identifier in the generated C is chosen by the compiler. No source text
// is copied into an expression, declaration, or statement.
#include <inttypes.h>
#include <stddef.h>
#include <stdarg.h>
#include <stdint.h>
#include <limits.h>
#include "affine.h"

enum { TY_VOID, TY_INT, TY_U32, TY_BOOL, TY_STR, TY_FIXED };
enum { GB_ARGS=64, GB_DECLS=1024, GB_LOCALS=4096, GB_TYPES=2048, GB_DEPTH=128 };
typedef struct { const char *s, *path; int line, col; } Word;
typedef struct { Word *data; int count; } Module;
typedef struct { Word name; int type, id; } Field;
typedef struct {
    Word name;
    int kind, type, nargs, id, analyzed, allocates;
    Field *fields;
    Word *body;
} Decl;
enum { D_FN, D_JOB, D_STRUCT };
typedef struct { const char *name, *c; int element, state; Decl *record; } Type;
typedef struct {
    Field field;
    int depth, writable;
    uint32_t max;
    int constant;
} Local;
typedef struct {
    int type;
    const char *value, *place;
    uint32_t max;
    int constant;
    Affine form;
} Expr;
typedef struct { char *s; size_t n, capacity; } Code;

static Type ty[GB_TYPES] = {
    {"void","void",0,0,NULL}, {"int","int64_t",0,0,NULL}, {"u32","U",0,0,NULL},
    {"bool","bool",0,0,NULL}, {"str","GbStr",0,0,NULL}
};
static int ntypes=TY_FIXED, nmodule, ndecl, nlocal, level, loop_level, in_rank, nesting, serial;
static Module modules[GB_DECLS];
static Decl declarations[GB_DECLS], *active, *entry;
static Local locals[GB_LOCALS];
static Word *at;
static Code program;
static Code *sink = &program;

// The compiler processes one module graph per invocation. Allocate from a
// monotone arena to keep formatting and token allocations cheap.
typedef struct Chunk { struct Chunk *prev; size_t used, free; max_align_t bytes[]; } Chunk;
static Chunk *chunk;
static size_t allocated;

static void release_chunks(void) {
    while (chunk) { Chunk *prev=chunk->prev; free(chunk); chunk=prev; }
    free(program.s);
}
static void *take(size_t n) {
    size_t a = sizeof(max_align_t);
    n = ((n+a-1)/a)*a;
    if (!chunk || chunk->free < n) {
        if (!chunk) atexit(release_chunks);
        size_t size = n > 65536 ? n : 65536;
        if (size > (128u<<20)-allocated) { fputs("goodboy: module too large\n",stderr); exit(1); }
        Chunk *q=calloc(1,sizeof *q+size);
        if (!q) { perror("goodboy"); exit(1); }
        q->prev=chunk; q->free=size; chunk=q; allocated+=size;
    }
    char *p=(char *)chunk->bytes+chunk->used;
    chunk->used+=n; chunk->free-=n;
    return p;
}
static _Noreturn void problem(Word w, const char *fmt, ...) {
    fprintf(stderr,"%s:%d:%d: error: ",w.path,w.line,w.col);
    va_list a; va_start(a,fmt); vfprintf(stderr,fmt,a); va_end(a);
    fputc('\n',stderr); exit(1);
}
static const char *fmtstr(const char *fmt, ...) {
    va_list a,b; va_start(a,fmt); va_copy(b,a);
    int n=vsnprintf(NULL,0,fmt,a); va_end(a);
    if (n<0) exit(1);
    char *v=take((size_t)n+1); vsnprintf(v,(size_t)n+1,fmt,b); va_end(b);
    return v;
}
static void gen(const char *fmt, ...) {
    va_list a,b; va_start(a,fmt); va_copy(b,a);
    int n=vsnprintf(NULL,0,fmt,a); va_end(a);
    if (n<0 || (size_t)n+sink->n > (64u<<20)) problem(*at,"generated code too large");
    size_t need=sink->n+(size_t)n+1;
    if (need>sink->capacity) {
        sink->capacity=need*2+4096;
        char *p=realloc(sink->s,sink->capacity);
        if (!p) { perror("goodboy"); exit(1); }
        sink->s=p;
    }
    vsnprintf(sink->s+sink->n,(size_t)n+1,fmt,b); va_end(b); sink->n+=(size_t)n;
}
static int equal(const char *a,const char *b) { return strcmp(a,b)==0; }
static int on(const char *s) { return equal(at->s,s); }
static int eat(const char *s) { if (!on(s)) return 0; ++at; return 1; }
static Word get(void) {
    if (!*at->s) problem(*at,"unexpected end of file");
    return *at++;
}
static void expect(const char *s) { if (!eat(s)) problem(*at,"expected '%s', found '%s'",s,at->s); }
static int word_id(const char *s) { return isalpha((unsigned char)*s) || *s=='_'; }
static int reserved(const char *s) {
    static const char *const keywords[]={"fn","struct","job","let","var","if","else","while","each",
        "in","new","return","true","false","break","continue","rank","reverse","by","yield","fold","from","times",
        "int","u32","bool","str","void",NULL};
    for (int i=0;keywords[i];++i) if (equal(s,keywords[i])) return 1;
    return 0;
}
static Word identifier(void) {
    Word w=get();
    if (!word_id(w.s) || strlen(w.s)>=96 || reserved(w.s)) problem(w,"expected identifier, found '%s'",w.s);
    return w;
}
static int typed_source(void) {
    // The colon in a job signature opts in. Old jobs have only bare names.
    // A standalone struct with named fields is unambiguous as well.
    if (is(0,"fn") || (is(0,"job") && (is(4,":") || is(3,")")))) return 1;
    if (is(0,"struct") && is(2,"{")) {
        // Compatibility structs are terminated by a C semicolon.
        return is(4,":") || !is(tokens[2].match+1,";");
    }
    return 0;
}
static void collect_module(void) {
    if (nmodule==GB_DECLS) error(0,"too many source files");
    Module *m=&modules[nmodule++];
    m->data=take(sizeof(Word)*(2*nt+2));
    int pos=0, start=0;
    for (int i=0;i<=nt;++i) {
        Token t=tokens[i];
        while (pos<t.pos) { if (source[pos]=='\n') start=pos+1; ++pos; }
        if (is(i,"--")) {
            for (int j=0;j<2;++j)
                m->data[m->count++]=(Word){"-",file,t.line,t.pos-start+1+j};
            continue;
        }
        int n=t.size;
        if (n==1 && i+1<nt && tokens[i+1].size==1 && tokens[i+1].pos==t.pos+1) {
            char c=source[t.pos], d=source[t.pos+1];
            if ((d=='=' && strchr("!=<>",c)) || (d==c && strchr("<>&|",c))) { ++n; ++i; }
        }
        char *str=take(n+1);
        memcpy(str,source+t.pos,n); str[n]=0;
        m->data[m->count++]=(Word){str,file,t.line,t.pos-start+1};
    }
}
static Decl *find_decl(const char *s) {
    for (int i=0;i<ndecl;++i) if (equal(declarations[i].name.s,s)) return &declarations[i];
    return NULL;
}
static int array_type(int element) {
    for (int i=TY_FIXED;i<ntypes;++i) if (ty[i].element==element) return i;
    if (ntypes==GB_TYPES) problem(*at,"too many types");
    ty[ntypes]=(Type){fmtstr("[%s]",ty[element].name),"GbArray",element,0,NULL};
    return ntypes++;
}
static int parse_type(void) {
    if (eat("[")) {
        int e=parse_type(); expect("]"); return array_type(e);
    }
    Word w=get();
    for (int i=1;i<ntypes;++i) if (equal(ty[i].name,w.s)) return i;
    problem(w,"unknown type '%s'",w.s);
}
static void require(Word w,int actual,int expected) {
    if (actual!=expected) problem(w,"expected %s, got %s",ty[expected].name,ty[actual].name);
}
static void register_decls(void) {
    for (int i=0;i<nmodule;++i) {
        at=modules[i].data;
        while (*at->s) {
            int kind;
            if (eat("struct")) kind=D_STRUCT;
            else if (eat("fn")) kind=D_FN;
            else if (eat("job")) kind=D_JOB;
            else problem(*at,"expected 'fn', 'job' or 'struct'");
            Word w=identifier();
            if (find_decl(w.s)) problem(w,"duplicate declaration '%s'",w.s);
            if (ndecl>=GB_DECLS) problem(w,"too many declarations");
            Decl *f=&declarations[ndecl++];
            f->name=w; f->kind=kind; f->id=ndecl; f->body=at;
            if (kind==D_STRUCT) {
                if (ntypes==GB_TYPES) problem(w,"too many types");
                f->type=ntypes;
                ty[ntypes++]=(Type){w.s,fmtstr("gb_record%d",f->id),0,0,f};
            }
            while (!on("{")) get();
            int depth=0;
            do {
                if (on("{")) ++depth;
                if (on("}")) --depth;
                get();
            } while (depth);
        }
    }
    for (int i=0;i<ndecl;++i) {
        Decl *f=&declarations[i]; at=f->body;
        int record=f->kind==D_STRUCT;
        const char *end=record?"}":")";
        expect(record?"{":"(");
        Field fields[GB_ARGS];
        while (!on(end)) {
            Word w=identifier();
            for (int j=0;j<f->nargs;++j)
                if (equal(fields[j].name.s,w.s)) problem(w,"duplicate name '%s'",w.s);
            if (f->nargs==GB_ARGS) problem(w,"too many fields or parameters");
            expect(":");
            fields[f->nargs++]=(Field){w,parse_type(),++serial};
            if (!eat(",")) break;
        }
        expect(end);
        if (f->nargs) {
            size_t n=sizeof(Field)*f->nargs;
            f->fields=take(n); memcpy(f->fields,fields,n);
        }
        if (record) {
            if (!f->nargs) problem(f->name,"empty record");
            continue;
        }
        if (eat("->")) f->type=parse_type();
        if (!on("{")) problem(*at,"expected function body");
        f->body=at;
        if (f->kind==D_JOB) {
            if (!f->nargs || f->nargs>3) problem(f->name,"jobs take one to three u32 arguments");
            for (int j=0;j<f->nargs;++j) require(f->fields[j].name,f->fields[j].type,TY_U32);
            require(f->name,f->type,TY_U32);
            if (njobs==MAX_NAMES) problem(f->name,"too many jobs");
            for (int j=0;j<njobs;++j)
                if (equal(jobs[j].name,f->name.s)) problem(f->name,"duplicate job");
            Symbol *sym=&jobs[njobs++]; strcpy(sym->name,f->name.s); sym->n=f->nargs;
        } else if (equal(f->name.s,"main")) {
            if (f->nargs || (f->type!=TY_VOID && f->type!=TY_INT))
                problem(f->name,"main takes no arguments and returns int or nothing");
            entry=f;
        }
    }
}
static void record_type(int t) {
    Type *r=&ty[t];
    if (!r->record || r->state==2) return;
    Decl *d=r->record;
    if (r->state==1) problem(d->name,"recursive record needs an array indirection");
    r->state=1;
    for (int i=0;i<d->nargs;++i) record_type(d->fields[i].type);
    gen("typedef struct {");
    for (int i=0;i<d->nargs;++i)
        gen("%s f%d;",ty[d->fields[i].type].c,d->fields[i].id);
    gen("} %s;\n",r->c); r->state=2;
}
static void signature(Decl *d) {
    gen("static %s gb_fn%d(",ty[d->type].c,d->id);
    if (!d->nargs) gen("void");
    for (int i=0;i<d->nargs;++i)
        gen("%s%s v%d",i?",":"",ty[d->fields[i].type].c,d->fields[i].id);
    gen(")");
}
static void bind_local(Field f,int writable,uint32_t max) {
    if (nlocal==GB_LOCALS) problem(f.name,"too many locals");
    for (int i=nlocal-1;i>=0 && locals[i].depth==level;--i)
        if (equal(locals[i].field.name.s,f.name.s)) problem(f.name,"duplicate binding '%s'",f.name.s);
    locals[nlocal++]=(Local){f,level,writable,max,0};
}
static Local *lookup(Word w) {
    for (int i=nlocal-1;i>=0;--i) if (equal(locals[i].field.name.s,w.s)) return &locals[i];
    problem(w,"unknown variable '%s'",w.s);
}
#include "loops.h"
#include "expressions.h"
#include "statements.h"
