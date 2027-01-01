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
enum { D_FN, D_JOB, D_STRUCT };
typedef struct { const char *name, *c; int element, state; Decl *record; } Type;
typedef struct {
    Field field;
    int depth, writable;
    uint32_t max;
    int constant;
    struct Effect *born;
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

// Size and write small expressions in one pass. Retry only the long tail.
static const char *fmtstr(const char *fmt, ...) {
    char small[192];
    va_list a; va_start(a,fmt);
    int n=quick(small,sizeof small,fmt,a); va_end(a);
    if (n<0) { va_start(a,fmt); n=vsnprintf(small,sizeof small,fmt,a); va_end(a); }
    if (n<0) exit(1);
    size_t size=(size_t)n+1;
    char *v=take(size);
    if (size<=sizeof small) memcpy(v,small,size);
    else {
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
static int equal(const char *a,const char *b) { return *a==*b && !strcmp(a,b); }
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
static void collect_module(void) {
    if (nmodule==GB_DECLS) error(0,"too many source files");
    Module *m=&modules[nmodule++];
    m->data=take(sizeof(Word)*(nt+1));
    // One terminator per original token plus the EOF sentinel.
    char *pool=take((size_t)tokens[nt].pos+nt+1);
    int pos=0, start=0;
    for (int i=0;i<=nt;++i) {
        Token t=tokens[i];
        while (pos<t.pos) { if (source[pos]=='\n') start=pos+1; ++pos; }
        int n=t.size;
        // A field or method following a number is still a separate token.
        if (isdigit((unsigned char)source[t.pos]) && i+2<nt &&
            is(i+1,".") && tokens[i+1].pos==t.pos+n && tokens[i+2].pos==t.pos+n+1 &&
            isdigit((unsigned char)source[t.pos+n+1])) {
            n+=1+tokens[i+2].size;
            i+=2;
        }
        if (n==1 && i+1<nt && tokens[i+1].size==1 && tokens[i+1].pos==t.pos+1) {
            char c=source[t.pos], d=source[t.pos+1];
            if ((d=='=' && strchr("!=<>",c)) || (d==c && strchr("<>&|",c))) { ++n; ++i; }
        }
        char *str=pool; pool+=n+1;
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
            for (int t=TY_STR+1;t<TY_FIXED;++t)
                if (equal(ty[t].name,w.s)) problem(w,"reserved library type '%s'",w.s);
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
    locals[nlocal++]=(Local){f,level,writable,max,0,NULL};
}
static Local *lookup(Word w) {
    for (int i=nlocal-1;i>=0;--i) if (equal(locals[i].field.name.s,w.s)) return &locals[i];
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
#include "expressions.h"
#include "statements.h"
