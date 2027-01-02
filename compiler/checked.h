// Every generated identifier is assigned by the compiler.
#include <inttypes.h>
#include <stddef.h>
#include <stdarg.h>
#include <stdint.h>
#include <limits.h>
#include <math.h>
#include "affine.h"

enum { TY_VOID, TY_INT, TY_U32, TY_BOOL, TY_F64, TY_STR,
#define GB_TYPE(id,name,c) id,
#define GB_BIND(...)
#include "interfaces.h"
#undef GB_BIND
#undef GB_TYPE
    TY_FIXED
};
enum { GB_ARGS=64, GB_DECLS=1024, GB_LOCALS=4096, GB_TYPES=2048, GB_DEPTH=128 };
typedef struct { const char *s, *path; int line, col; } Word;
typedef struct { Word *data; int count; } Module;
typedef struct { Word name; int type, id; } Field;
typedef struct {
    Word name;
    int kind, type, nargs, id, allocates, replay;
    Field *fields;
    Word *body;
} Decl;
enum { D_FN, D_JOB, D_STRUCT, D_DECIDE };
typedef struct { const char *name, *c; int element, state; Decl *record; } Type;
typedef struct {
    Field field;
    int depth, writable;
    uint32_t max;
    int constant;
    struct Effect *born;
    const char *name;
    struct HWatch *history;
} Local;
typedef struct {
    int type;
    const char *value, *place;
    uint32_t max;
    int constant;
    Affine form;
    struct Effect *born;
} Expr;
typedef struct { char *s; size_t n, capacity; } Code;

static Type ty[GB_TYPES] = {
    {"void","void",0,0,NULL}, {"int","int64_t",0,0,NULL}, {"u32","U",0,0,NULL},
    {"bool","bool",0,0,NULL}, {"f64","double",0,0,NULL}, {"str","GbStr",0,0,NULL},
#define GB_TYPE(id,name,c) {#name,#c,0,0,NULL},
#define GB_BIND(...)
#include "interfaces.h"
#undef GB_BIND
#undef GB_TYPE
};
static int ntypes=TY_FIXED, nmodule, ndecl, nlocal, level, loop_level, in_rank, nesting, serial;
static Module modules[GB_DECLS];
static Decl declarations[GB_DECLS], *active, *entry;
// Indexed by the one-based declaration id. An all-zero row means no hint.
static uint32_t gd_dims[GB_DECLS+1][4];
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
// The emitter uses a handful of short formats thousands of times per file.
// Return -1 for uncommon formats or a full buffer. The caller retries with
// the original argument list via vsnprintf, including diagnostics and floats.
static int quick(char *dst,size_t room,const char *fmt,va_list ap) {
    if (!room) return -1;
    char *q=dst, *end=dst+room-1;
    while (*fmt) {
        if (q==end) return -1;
        if (*fmt!='%') { *q++=*fmt++; continue; }
        switch (*++fmt) {
        case 's': {
            const char *s=va_arg(ap,const char *);
            size_t n=strlen(s);
            if (n>(size_t)(end-q)) return -1;
            memcpy(q,s,n); q+=n;
            break;
        }
        case 'd': {
            int x=va_arg(ap,int);
            if (x<0 || end-q<10) return -1;
            char *first=q;
            do { *q++=(char)('0'+x%10); x/=10; } while (x);
            for (char *last=q-1;last>first;--last,++first) {
                char c=*last; *last=*first; *first=c;
            }
            break;
        }
        case 'c': *q++=(char)va_arg(ap,int); break;
        default: return -1;
        }
        ++fmt;
    }
    *q=0;
    return (int)(q-dst);
}

// Format in the arena's unused tail, then commit just the bytes written.
// If the value does not fit, take() switches to a fresh chunk and we retry.
static const char *fmtstr(const char *fmt, ...) {
    size_t room=chunk ? chunk->free : 0;
    char *dst=room ? (char *)chunk->bytes+chunk->used : NULL;
    va_list a; va_start(a,fmt);
    int n=quick(dst,room,fmt,a); va_end(a);
    if (n<0) { va_start(a,fmt); n=vsnprintf(dst,room,fmt,a); va_end(a); }
    if (n<0) exit(1);
    size_t size=(size_t)n+1;
    char *v=take(size);
    if (v!=dst) {
        va_start(a,fmt); vsnprintf(v,size,fmt,a); va_end(a);
    }
    return v;
}
static void gen(const char *fmt, ...) {
    size_t room=sink->capacity-sink->n;
    va_list a; va_start(a,fmt);
    char *dst=room?sink->s+sink->n:NULL;
    int n=quick(dst,room,fmt,a); va_end(a);
    if (n<0) { va_start(a,fmt); n=vsnprintf(dst,room,fmt,a); va_end(a); }
    if (n<0 || (size_t)n+sink->n > (64u<<20)) problem(*at,"generated code too large");
    if ((size_t)n>=room) {
        sink->capacity=(sink->n+(size_t)n+1)*2+4096;
        char *p=realloc(sink->s,sink->capacity);
        if (!p) { perror("goodboy"); exit(1); }
        sink->s=p;
        va_start(a,fmt); vsnprintf(p+sink->n,(size_t)n+1,fmt,a); va_end(a);
    }
    sink->n+=(size_t)n;
}
static int equal(const char *a,const char *b) {
    if (*a!=*b) return 0;
    if (!*a || !a[1]) return !*a || !b[1];
    return strcmp(a+1,b+1)==0;
}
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
        "int","u32","bool","str","f64","void",NULL};
    for (int i=0;keywords[i];++i) if (equal(s,keywords[i])) return 1;
    return 0;
}
static Word identifier(void) {
    Word w=get();
    if (!word_id(w.s) || strlen(w.s)>=96 || reserved(w.s)) problem(w,"expected identifier, found '%s'",w.s);
    return w;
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
static uint32_t gd_extent(Word w,uint32_t limit) {
    size_t n=strspn(w.s,"0123456789");
    if (!n || !equal(w.s+n,"u")) problem(w,"expected a u32 extent");
    uint32_t x=0;
    for (size_t j=0;j<n;++j) {
        x=x*10u+(uint32_t)(w.s[j]-'0');
        if (x>limit) problem(w,"discover domain product exceeds 4096");
    }
    if (!x) problem(w,"discover extents must be nonzero");
    return x;
}
static void gd_domain(Decl *f) {
    expect("over"); expect("(");
    uint32_t dims[4]={1,1,1,1}, total=1;
    for (int i=0;i<f->nargs;++i) {
        if (i && !on(")")) expect(",");
        if (on(")")) problem(*at,"too few extents in 'over' for %d arguments",f->nargs);
        Word w=get();
        uint32_t x=gd_extent(w,4096u/total);
        dims[i]=x;
        total*=x;
    }
    if (eat(",")) problem(*at,"unexpected extra extent or trailing comma in 'over'");
    expect(")");
    memcpy(gd_dims[f->id],dims,sizeof dims);
}
static void decide_signature(Decl *f);
static void register_decls(void) {
    unsigned char discover[GB_DECLS+1]={0};
    for (int i=0;i<nmodule;++i) {
        at=modules[i].data;
        while (*at->s) {
            int kind;
            int marked=eat("discover");
            if (marked && !on("fn")) problem(*at,"expected 'fn' after 'discover'");
            if (eat("struct")) kind=D_STRUCT;
            else if (eat("fn")) kind=D_FN;
            else if (eat("job")) kind=D_JOB;
            else if (eat("decide")) kind=D_DECIDE;
            else if (on("use")) problem(*at,"place use before all declarations in this file");
            else problem(*at,"expected 'fn', 'job', 'struct' or 'decide'");
            Word w=identifier();
            for (int t=TY_STR+1;t<TY_FIXED;++t)
                if (equal(ty[t].name,w.s)) problem(w,"reserved library type '%s'",w.s);
            if (find_decl(w.s)) problem(w,"duplicate declaration '%s'",w.s);
            if (ndecl>=GB_DECLS) problem(w,"too many declarations");
            Decl *f=&declarations[ndecl++];
            f->name=w; f->kind=kind; f->id=ndecl; f->body=at;
            discover[f->id]=marked;
            if (kind==D_STRUCT) {
                if (ntypes==GB_TYPES) problem(w,"too many types");
                f->type=ntypes;
                ty[ntypes++]=(Type){w.s,fmtstr("gb_record%d",f->id),0,0,f};
            }
            // Braces are always single-byte tokens. The lexer already
            // checked nesting and matched every closing delimiter.
            while (*at->s!='{') get();
            int depth=1;
            ++at;
            while (depth) {
                depth+=(*at->s=='{')-(*at->s=='}');
                ++at;
            }
        }
    }
    for (int i=0;i<ndecl;++i) {
        Decl *f=&declarations[i]; at=f->body;
        if (f->kind==D_DECIDE) { decide_signature(f); continue; }
        int marked=discover[f->id];
        int record=f->kind==D_STRUCT;
        const char *end=record?"}":")";
        expect(record?"{":"(");
        Field fields[GB_ARGS];
        while (!on(end)) {
            if (marked && f->nargs==4) problem(*at,"discover fn takes 1..4 arguments");
            Word w=identifier();
            for (int j=0;j<f->nargs;++j)
                if (equal(fields[j].name.s,w.s)) problem(w,"duplicate name '%s'",w.s);
            if (f->nargs==GB_ARGS) problem(w,"too many fields or parameters");
            expect(":");
            Word param_type=*at;
            int type=parse_type();
            if (marked) require(param_type,type,TY_U32);
            fields[f->nargs++]=(Field){w,type,++serial};
            if (!eat(",")) break;
        }
        if (marked && !f->nargs) problem(*at,"discover fn takes 1..4 arguments");
        expect(end);
        if (f->nargs) {
            size_t n=sizeof(Field)*f->nargs;
            f->fields=take(n); memcpy(f->fields,fields,n);
        }
        if (record) {
            if (!f->nargs) problem(f->name,"empty record");
            continue;
        }
        if (marked && !on("->")) problem(*at,"discover fn requires '-> u32'");
        if (eat("->")) {
            Word result_type=*at;
            f->type=parse_type();
            if (marked) require(result_type,f->type,TY_U32);
        }
        if (marked) gd_domain(f);
        else if (on("over")) problem(*at,"'over' requires 'discover fn'");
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
    locals[nlocal++]=(Local){f,level,writable,max,0,NULL,fmtstr("v%d",f.id),NULL};
}
static Local *lookup(Word w) {
    for (int i=nlocal-1;i>=0;--i) if (equal(locals[i].field.name.s,w.s)) return &locals[i];
    if (in_rank && equal(w.s,"yield")) problem(w,"yield must end the outer producer block");
    problem(w,"unknown variable '%s'",w.s);
}
#ifdef GOODBOY_NATIVE
// The development backend can separate integer literal data from code.
// Range proofs still see the exact value. Any folded or specialized code
// containing a derived constant is part of the object identity.
int gb_collect_numbers;
int gb_number_count;
uint64_t *gb_numbers;
static inline const char *gb_add_number(uint64_t value,int u) {
    static int capacity;
    if (gb_number_count==capacity) {
        capacity=capacity?2*capacity:256;
        gb_numbers=realloc(gb_numbers,sizeof(*gb_numbers)*(size_t)capacity);
        if (!gb_numbers) { perror("literal pool"); exit(1); }
    }
    int id=gb_number_count++;
    gb_numbers[id]=value;
    return fmtstr("((%s)gb_literals[%d])",u?"U":"int64_t",id);
}
#endif
#include "loops.h"
#include "gd_capture.h"
#include "expressions.h"
#include "history.h"
#include "decide.h"
#include "statements.h"
