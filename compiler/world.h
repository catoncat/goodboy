// Lower a world, its observations and its guarded intents into the ordinary
// typed front end. Source rules have no access to host functions or arrays.
// Only the translation of a field reference can introduce a read or write.
enum { WS_SHARED, WS_PRIVATE, WS_SIGNAL, WS_LEDGER, WS_EDGE };
typedef struct { Word name; int access, offset; Word *initial; } WField;
typedef struct {
    Word name, belief, *schema, *model, *intents[GB_DECLS];
    WField fields[GB_ARGS];
    int standing[GB_DECLS], priority[GB_DECLS], agents, seeds;
    int nf, ni, rows, cells, features, keep, signal, touches, features_read, high, rules;
    int seeking, granting, moves;
    Module code, play, options, bounds;
    int analyze, nterms;
    uint64_t loose;
    uint64_t mentions;
    int partner;
} WorldSyntax;

static void town_word(WorldSyntax *s, Word w) {
    if (s->code.count==MAX_TOKENS) problem(w,"world expansion too large");
    if (!s->code.count || (s->code.count>=256 && !(s->code.count & (s->code.count-1)))) {
        int n=s->code.count;
        Word *p=take((size_t)(n ? 2*n : 256)*sizeof(Word));
        if (n) memcpy(p,s->code.data,(size_t)n*sizeof(Word));
        s->code.data=p;
    }
    s->code.data[s->code.count++]=w;
}
// Templates are whitespace-separated token sequences. Payloads supplied by
// the program remain individual tokens with their original source locations.
static void town_text(WorldSyntax *s, Word pos, const char *text) {
    while (*text) {
        while (*text==' ') ++text;
        if (!*text) break;
        const char *end=strchr(text,' ');
        if (!end) end=text+strlen(text);
        size_t n=(size_t)(end-text);
        char *v=take(n+1);
        memcpy(v,text,n); v[n]=0;
        pos.s=v; town_word(s,pos); text=end;
    }
}
static void town_u(WorldSyntax *s, Word w, unsigned value) {
    w.s=fmtstr("%uu",value); town_word(s,w);
}
static unsigned town_literal(Word w,unsigned limit) {
    size_t len=strspn(w.s,"0123456789");
    if (!len || !equal(w.s+len,"u")) problem(w,"expected a u32 literal");
    unsigned v=0;
    for (size_t i=0;i<len;++i) {
        unsigned d=w.s[i]-'0';
        if (v>limit/10 || (v==limit/10 && d>limit%10)) problem(w,"extent exceeds %u",limit);
        v=10*v+d;
    }
    return v;
}
static int town_field(WorldSyntax *s,Word w) {
    for (int i=0;i<s->nf;++i) if (equal(w.s,s->fields[i].name.s)) return i;
    problem(w,"unknown world field '%s'",w.s);
}
static int town_binding(Word w) {
    return equal(w.s,"target") || equal(w.s,"self") || equal(w.s,"phase") || equal(w.s,"tick");
}
// A grant is written by the peer. Check access in that vocabulary before
// translating bindings to the proposer's turn, including both ends of edges.
static Word town_view(WorldSyntax *s,Word w) {
    if (s->granting) {
        if (equal(w.s,"self")) w.s="target";
        else if (equal(w.s,"target")) w.s="self";
    }
    return w;
}
static int br_requested(WorldSyntax *s);
static void town_fields(WorldSyntax *s) {
    at=s->schema+1;
    s->name=identifier(); expect("(");
    s->rows=town_literal(*at,1<<24);
    if (!s->rows) problem(*at,"a world needs at least one entity");
    ++at; expect(")"); expect("{");
    while (!eat("}")) {
        int access=WS_SHARED;
        if (eat("private")) access=WS_PRIVATE;
        else if (eat("signal")) access=WS_SIGNAL;
        else if (eat("ledger")) access=WS_LEDGER;
        else if (eat("edge")) access=WS_EDGE;
        else if (!eat("shared")) problem(*at,"expected shared, ledger, edge, private or signal field");
        Word w=identifier();
        Word *initial=NULL;
        if (eat("=")) {
            if (access==WS_EDGE) problem(w,"edges start empty");
            initial=at;
            while (!on(";")) get();
            ++s->seeds;
        }
        expect(";");
        if (town_binding(w)) problem(w,"reserved intent binding");
        if (s->nf==GB_ARGS) problem(w,"too many world fields");
        for (int i=0;i<s->nf;++i) if (equal(w.s,s->fields[i].name.s)) problem(w,"duplicate world field");
        int offset=s->cells;
        int width=access==WS_EDGE?s->rows:1;
        if (width>(INT_MAX-offset)/s->rows) problem(w,"world address space exhausted");
        s->cells+=width*s->rows;
        s->fields[s->nf++]=(WField){w,access,offset,initial};
        town_text(s,w,"fn"); town_word(s,w);
        town_text(s,w,"( entity : u32");
        if (access==WS_EDGE) town_text(s,w,", peer : u32");
        town_text(s,w,") -> u32 { if entity >=");
        if (access==WS_EDGE) {
            town_u(s,w,s->rows);
            town_text(s,w,"|| peer >=");
        }
        town_u(s,w,s->rows);
        town_text(s,w,"{ : : panic ( \"entity-out-of-range\" ) ; } return entity");
        if (access==WS_EDGE) {
            town_text(s,w,"*"); town_u(s,w,s->rows); town_text(s,w,"+ peer");
        }
        town_text(s,w,"+"); town_u(s,w,offset); town_text(s,w,"; }");
    }
    if (!s->nf) problem(s->name,"empty world");
    s->analyze=br_requested(s);
}
static void town_cell(WorldSyntax *s,Word field,int features,int owner_only) {
    int column=town_field(s,field);
    int access=s->fields[column].access;
    s->mentions |= UINT64_C(1)<<column;
    if (access==WS_SIGNAL) problem(field,"hidden signal requires a probe");
    if (features && access!=WS_SHARED && access!=WS_LEDGER && access!=WS_EDGE) problem(field,"a shared belief needs public observations");
    if (owner_only && access!=WS_PRIVATE) problem(field,"store a probe reply in a private field");
    expect("[");
    town_word(s,field); town_text(s,field,"(");
    for (int i=0;i<(access==WS_EDGE?2:1);++i) {
        if (i) { expect(","); town_text(s,field,","); }
        Word sub=get();
        if (equal(sub.s,"target")) s->partner=1;
        if (access==WS_PRIVATE && !equal(sub.s,"self")) problem(sub,"private field requires self");
        if (!equal(sub.s,"self") && !equal(sub.s,"target")) town_literal(sub,s->rows-1);
        town_word(s,town_view(s,sub));
    }
    expect("]"); town_text(s,field,")");
    ++s->touches;
}
static int town_operator(const char *x) {
    static const char *const ops[]={"+","-","*","/","%","==","!=","<",">","<=",">=",
                                    "&&","||","&","|","^","<<",">>",NULL};
    for (int i=0;ops[i];++i) if (equal(x,ops[i])) return 1;
    return 0;
}
// Preserve precedence and short-circuiting for the type checker. The grammar
// only admits scalar expressions, so proposals cannot perform arbitrary I/O.
static void town_expr(WorldSyntax *s,int features,int depth) {
    if (depth>GB_DEPTH) problem(*at,"intent expression nesting limit");
    do {
        int unary=0;
        while (on("!") || on("-") || on("~")) {
            if (++unary>GB_DEPTH) problem(*at,"too many unary operators");
            town_word(s,get());
        }
        Word w=get();
        if (equal(w.s,"(")) {
            town_word(s,w); town_expr(s,features,depth+1);
            town_word(s,*at); expect(")");
        } else if (equal(w.s,"true") || equal(w.s,"false") || isdigit((unsigned char)*w.s)) {
            town_word(s,w);
        } else if (town_binding(w)) {
            if (equal(w.s,"target")) s->partner=1;
            if (features==2 && !equal(w.s,"self")) problem(w,"initial values may use only self");
            if (features && equal(w.s,"phase")) problem(w,"phase is local to an intent");
            town_word(s,town_view(s,w));
        } else if (!features && s->model && equal(w.s,s->belief.s)) {
            if (s->seeking) problem(w,"a projected step cannot use a belief");
            town_text(s,w,"gb_forecast ( gb_tx , target , gb_mind , gb_x )");
        } else {
            if (features==2) problem(w,"initial values cannot read other fields");
            town_text(s,w,features ? "turn_prior ( gb_tx ," : "turn_read ( gb_tx ,");
            town_cell(s,w,features,0); town_text(s,w,")");
        }
        if (!town_operator(at->s)) return;
        town_word(s,get());
    } while (1);
}
static void town_model(WorldSyntax *s) {
    if (!s->model) return;
    at=s->model+1;
    Word w=identifier(); s->belief=w;
    if (town_binding(w)) problem(w,"reserved intent binding");
    for (int i=0;i<s->nf;++i) if (equal(w.s,s->fields[i].name.s)) problem(w,"belief shadows a field");
    expect("for"); Word y=identifier(); s->signal=town_field(s,y);
    if (s->fields[s->signal].access!=WS_SIGNAL) problem(y,"a belief must predict a signal");
    expect("keep"); s->keep=town_literal(*at,4096);
    if (!s->keep) problem(*at,"empty evidence window");
    ++at; expect("{");
    town_text(s,w,"fn gb_forecast ( gb_tx : Turn , target : u32 , gb_mind : Belief , gb_x : [ u32 ] ) -> u32 { if gb_tx . work [ 0u ] . hint != 3u { return gb_tx . work [ 0u ] . hint ; } let self = gb_tx . actor ; let tick = gb_tx . tick ;");
    s->touches=0;
    do {
        if (s->features==32) problem(*at,"at most 32 observations");
        town_text(s,*at,"gb_x ["); town_u(s,*at,s->features++); town_text(s,*at,"] =");
        town_expr(s,1,0); town_text(s,w,";");
    } while (eat(","));
    expect("}");
    town_text(s,w,"let gb_hint = belief_predict ( gb_mind , gb_x ) ; gb_tx . work [ 0u ] . hint = gb_hint ; return gb_hint ; }");
    s->features_read=s->touches;
}

#include "barrier.h"
#include "seek.h"
#include "intent.h"

// Extract whole declarations without changing the order or location of
// ordinary definitions. Forward references are resolved by register_decls.
static Word *town_declaration(Word *start, Word *end) {
    size_t n=(size_t)(end-start);
    Word *p=take((n+1)*sizeof(Word));
    memcpy(p,start,n*sizeof(Word));
    p[n]=end[-1]; p[n].s="";
    return p;
}
static int town_collect(WorldSyntax *s) {
    for (int m=0;m<nmodule;++m) {
        Module *mod=&modules[m];
        Word *p=mod->data,*dst=p;
        while (*p->s) {
            Word *start=p;
            while (*p->s && !equal(p->s,"{")) ++p;
            if (!*p->s) {
                memmove(dst,start,(size_t)(p-start)*sizeof(Word)); dst+=p-start; break;
            }
            int level=1; ++p;
            while (level) { level+=equal(p->s,"{")-equal(p->s,"}"); ++p; }
            if (equal(start->s,"world")) {
                if (s->schema) problem(*start,"multiple world declarations");
                s->schema=town_declaration(start,p);
            } else if (equal(start->s,"intent")) {
                if (s->ni==GB_DECLS) problem(*start,"too many intents");
                s->intents[s->ni++]=town_declaration(start,p);
            } else if (equal(start->s,"belief")) {
                if (s->model) problem(*start,"multiple belief declarations");
                s->model=town_declaration(start,p);
            } else {
                if (dst!=start) memmove(dst,start,(size_t)(p-start)*sizeof(Word));
                dst+=p-start;
            }
        }
        *dst=*p; mod->count=(int)(dst-mod->data)+1;
    }
    if (!s->schema && (s->ni || s->model))
        problem(s->model ? *s->model : *s->intents[0],"intent and belief declarations require a world");
    return s->schema!=NULL;
}
