#include "language.h"

#include <ctype.h>
#include <errno.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

typedef struct {
    Program *p;
    const char *file, *at;
    int line, token, depth, names, scope;
    char word[NAME_SIZE], namestr[MAX_NAMES][NAME_SIZE];
    int binding[MAX_NAMES];
    int64_t number;
} Parser;

static _Noreturn void error(Parser *s, const char *format, ...) {
    fprintf(stderr, "%s:%d: ", s->file, s->line);
    va_list args;
    va_start(args, format);
    vfprintf(stderr, format, args);
    va_end(args);
    fputc('\n', stderr);
    exit(2);
}

static void advance(Parser *s) {
    const char *b = s->at;
    while (*b && isspace((unsigned char)*b)) ++b;
    if (!*b || *b == '#') { s->token = 0; s->at = b; return; }
    if (isalpha((unsigned char)*b) || *b == '_') {
        const char *end = b + 1;
        while (isalnum((unsigned char)*end) || *end == '_') ++end;
        if (end - b >= NAME_SIZE) error(s, "identifier too long");
        memcpy(s->word, b, end - b);
        s->word[end - b] = 0;
        s->token = ID; s->at = end; return;
    }
    if (isdigit((unsigned char)*b)) {
        char *end;
        errno = 0;
        s->number = strtoll(b, &end, 10);
        if (errno == ERANGE) error(s, "integer out of range");
        s->token = NUMBER; s->at = end; return;
    }
    static const struct { const char *text; int code; } pairs[] = {
        {"..",RANGE},{"&&",AND},{"||",OR},{"==",EQ},{"!=",NE},{"<=",LE},{">=",GE}
    };
    for (size_t i = 0; i < sizeof pairs / sizeof *pairs; ++i) {
        if (strncmp(b, pairs[i].text, 2) == 0) {
            s->token = pairs[i].code; s->at = b + 2; return;
        }
    }
    s->token = (unsigned char)*b; s->at = b + 1;
}

static int take(Parser *s, int token) {
    if (s->token != token) return 0;
    advance(s);
    return 1;
}

static int keyword(Parser *s, const char *name) {
    return s->token == ID && !strcmp(s->word, name) && take(s, ID);
}

static void name(Parser *s, char dest[NAME_SIZE]) {
    if (s->token != ID) error(s, "expected a name");
    const char *reserved[] = {"early","late","answer","in","given","accept","guess","let"};
    for (size_t i = 0; i < sizeof reserved / sizeof *reserved; ++i)
        if (!strcmp(s->word, reserved[i])) error(s, "reserved name '%s'", s->word);
    if (s->scope && (!strcmp(s->word,"can") || !strcmp(s->word,"all") ||
        !strcmp(s->word,"clash") || !strcmp(s->word,"refine") || !strcmp(s->word,"try")))
        error(s, "reserved name '%s'", s->word);
    for (int i = s->scope; i < s->names; ++i)
        if (!strcmp(s->word, s->namestr[i])) error(s, "duplicate name '%s'", s->word);
    strcpy(dest, s->word);
    advance(s);
}

static void bind(Parser *s, const char *key, int expr) {
    if (s->names == MAX_NAMES) error(s, "too many names");
    strcpy(s->namestr[s->names], key);
    s->binding[s->names++] = expr;
}

static int node(Parser *s, int op, int a, int b, int deps, int64_t value) {
    if (s->p->nodes == MAX_NODES) error(s, "expression limit reached");
    int i = s->p->nodes++;
    s->p->tree[i] = (Expr){op,a,b,deps,s->line,value};
    return i;
}

static int reference(Parser *s) {
    if (s->token != ID) error(s, "expected a name");
    for (int i = s->names - 1; i >= 0; --i)
        if (!strcmp(s->word, s->namestr[i])) {
            advance(s);
            return s->binding[i];
        }
    error(s, "undefined name '%s'", s->word);
}

/* Local binders may shadow task names, but never another active binder. */
static int binder(Parser *s, int clash_only) {
    int slot = s->names - s->scope;
    if (slot == MAX_BINDERS) error(s, "too many binders");
    char key[NAME_SIZE];
    name(s, key);
    if (!keyword(s, "in")) error(s, "expected 'in'");
    int domain = keyword(s, "clash") ? CLASH :
                 !clash_only && keyword(s, "answer") ? CHOICE : 0;
    if (!domain) error(s, clash_only ? "expected 'clash'" : "expected 'clash' or 'answer'");
    bind(s, key, node(s, VAR, 0, 0, domain, MAX_AXES + slot));
    return domain;
}

static int prec(int op) {
    switch (op) {
    case OR: return 1;
    case AND: return 2;
    case EQ: case NE: return 3;
    case '<': case '>': case LE: case GE: return 4;
    case '+': case '-': return 5;
    case '*': case '/': case '%': return 6;
    default: return 0;
    }
}

static int expression(Parser *s, int min) {
    if (++s->depth > 128) error(s, "expression nesting limit reached");
    int t = s->token, left = -1;
    if (s->scope && keyword(s, "can")) {
        if (!take(s, '(')) error(s, "expected '('");
        int col = reference(s);
        if (!take(s, ',')) error(s, "expected ','");
        int answer = reference(s);
        if (!take(s, ')')) error(s, "expected ')'");
        if (s->p->tree[col].deps != CLASH || s->p->tree[answer].deps != CHOICE)
            error(s, "can expects a clash binder and an answer binder");
        left = node(s, CAN, col, answer, CLASH | CHOICE, 0);
    } else if (s->scope && keyword(s, "all")) {
        if (!take(s, '(')) error(s, "expected '('");
        int saved = s->names;
        binder(s, 1);
        if (!take(s, ',')) error(s, "expected ','");
        int body = expression(s, 1);
        if (!take(s, ')')) error(s, "expected ')'");
        s->names = saved;
        left = node(s, ALL, body, 0, s->p->tree[body].deps | CLASH,
                    MAX_AXES + saved - s->scope);
    } else if (t == ID) {
        left = reference(s);
    } else if (take(s, '@')) {
        if (s->token != NUMBER || s->number >= s->p->early)
            error(s, "expected a zero-based early input index");
        left = s->binding[s->number];
        advance(s);
    } else if (t == NUMBER) {
        left = node(s, NUMBER, 0, 0, 0, s->number);
        advance(s);
    } else if (take(s, '(')) {
        left = expression(s, 1);
        if (!take(s, ')')) error(s, "expected ')'");
    } else if (take(s, '-') || take(s, '!')) {
        int x = expression(s, 7);
        left = node(s, t == '-' ? NEG : '!', x, 0, s->p->tree[x].deps, 0);
    } else error(s, "expected expression");
    while (prec(s->token) >= min) {
        t = s->token;
        advance(s);
        int right = expression(s, prec(t) + 1);
        left = node(s, t, left, right,
                    s->p->tree[left].deps | s->p->tree[right].deps, 0);
    }
    --s->depth;
    return left;
}

static int bound(Parser *s) {
    if (s->token != NUMBER || s->number > 1000000)
        error(s, "expected a bound in 0..1000000");
    int n = (int)s->number;
    advance(s);
    return n;
}

static int range(Parser *s, Axis *a) {
    name(s, a->name);
    if (!keyword(s, "in")) error(s, "expected 'in'");
    a->lo = bound(s);
    if (!take(s, RANGE)) error(s, "expected '..'");
    a->hi = bound(s);
    if (a->hi < a->lo) error(s, "empty range");
    return a->hi - a->lo + 1;
}

static int refinement_id(const Program *p, const char *key) {
    for (int i = 0; i < p->nrefines; ++i)
        if (!strcmp(key, p->refinements[i].name)) return i;
    return -1;
}

static void refinement(Parser *s) {
    Program *p = s->p;
    if (p->nrefines == MAX_REFINES) error(s, "too many refinements");
    Refinement *r = &p->refinements[p->nrefines];
    s->scope = s->names;
    name(s, r->name);
    if (refinement_id(p, r->name) >= 0) error(s, "duplicate refinement '%s'", r->name);
    ++p->nrefines;
    if (take(s, '(') && !take(s, ')')) {
        do {
            int domain = binder(s, 0);
            r->domain[r->nparams++] = domain;
        } while (take(s, ','));
        if (!take(s, ')')) error(s, "expected ')'");
    }
    if (!take(s, '=')) error(s, "expected '='");
    r->expr = expression(s, 1);
    if (p->tree[r->expr].deps & (AFTER | RESULT))
        error(s, "a refinement cannot use the late inputs or answer");
    s->names = s->scope;
    s->scope = 0;
}

static void trial(Parser *s) {
    Program *p = s->p;
    if (p->ntries == MAX_TRIES) error(s, "too many tries");
    Trial *t = &p->tries[p->ntries++];
    do {
        if (s->token != ID) error(s, "expected a refinement name");
        int id = refinement_id(p, s->word);
        if (id < 0) error(s, "unknown refinement '%s'", s->word);
        for (int i = 0; i < t->count; ++i)
            if (t->rule[i] == id) error(s, "duplicate refinement in try");
        t->rule[t->count++] = id;
        advance(s);
    } while (take(s, ','));
}

static void declaration(Parser *s, int proposals_only) {
    Program *p = s->p;
    if (proposals_only) {
        if (keyword(s, "refine")) { refinement(s); return; }
        if (keyword(s, "try")) { trial(s); return; }
        if (s->token != ID || strcmp(s->word,"guess"))
            error(s, "an idea file may contain only guess, refine or try");
    }
    int kind = keyword(s, "early") ? BEFORE : keyword(s, "late") ? AFTER :
               keyword(s, "answer") ? RESULT : 0;
    if (kind) {
        if (p->answers || (kind == BEFORE && p->late) || (kind != BEFORE && !p->early))
            error(s, "expected early inputs, optional late inputs, then one answer");
        int i = p->early + p->late;
        if (i >= MAX_AXES) error(s, "too many inputs");
        int size = range(s, p->axis + i);
        if (kind == BEFORE) {
            if (size > MAX_ROWS / p->rows) error(s, "more than 128 early tuples");
            ++p->early; p->rows *= size;
        } else if (kind == AFTER) {
            if (size > MAX_COLS / p->cols || size > MAX_CELLS / (p->rows * p->cols))
                error(s, "too many late tuples or input pairs");
            ++p->late; p->cols *= size;
        } else {
            if (size > 64) error(s, "more than 64 answers");
            p->answers = size;
        }
        bind(s, p->axis[i].name, node(s, VAR, 0, 0, kind, i));
        return;
    }
    if (!p->answers) error(s, "declare inputs and one answer before the rules");
    if (keyword(s, "let")) {
        char key[NAME_SIZE];
        name(s, key);
        if (!take(s, '=')) error(s, "expected '='");
        int value = expression(s, 1);
        bind(s, key, value);
    } else if (keyword(s, "guess")) {
        if (p->nguess == MAX_GUESSES) error(s, "too many guesses");
        Guess *g = p->guesses + p->nguess;
        /* Guess names are in their own namespace. A parameter shadows
         * a problem name, so a portable proposal has lexical scope. */
        int saved = s->names;
        s->names = 0;
        name(s, g->name);
        for (int i = 0; i < p->nguess; ++i)
            if (!strcmp(g->name, p->guesses[i].name)) error(s, "duplicate guess '%s'", g->name);
        ++p->nguess;
        s->names = saved;
        if (take(s, '(')) {
            s->names = 0;
            int width = range(s, &g->param);
            s->names = saved;
            if (width > 128) error(s, "at most 128 parameter settings");
            if (!take(s, ')')) error(s, "expected ')'");
            bind(s, g->param.name, node(s, VAR, 0, 0, PARAM, MAX_AXES));
        }
        if (!take(s, '=')) error(s, "expected '='");
        g->expr = expression(s, 1);
        if (p->tree[g->expr].deps & (AFTER | RESULT))
            error(s, "a guess can use only early information");
        s->names = saved;
    } else {
        int assumption = keyword(s, "given");
        if (!assumption && !keyword(s, "accept"))
            error(s, "expected let, given, accept or guess");
        int x = expression(s, 1);
        if (assumption && (p->tree[x].deps & RESULT)) error(s, "given depends on the answer");
        if (p->ngiven + p->naccept == MAX_RULES) error(s, "too many rules");
        if (assumption) p->given[p->ngiven++] = x;
        else p->accept[p->naccept++] = x;
    }
}

static void read_source(Parser *parser, const char *path, int proposals_only) {
    FILE *f = fopen(path, "rb");
    if (!f) { perror(path); exit(2); }
    Parser s = *parser;
    s.file = path;
    s.line = 0;
    char line[4096];
    for (;;) {
        int c, n = 0;
        ++s.line;
        while ((c = fgetc(f)) != EOF && c != '\n') {
            if (!c) error(&s, "NUL byte in source");
            if (n == (int)sizeof line - 1) error(&s, "line exceeds 4095 bytes");
            line[n++] = (char)c;
        }
        if (ferror(f)) { perror(path); exit(2); }
        line[n] = 0;
        s.at = line;
        advance(&s);
        if (s.token) {
            int before = s.p->nguess;
            declaration(&s, proposals_only);
            if (before != s.p->nguess) strcpy(s.p->guesses[before].source,line);
        }
        if (s.token) error(&s, "unexpected trailing input");
        if (c == EOF) break;
    }
    fclose(f);
    s.at = NULL;
    *parser = s;
}

void read_program(Program *p, const char *path, const char *ideas) {
    Parser s = {.p=p};
    p->rows = p->cols = 1;
    read_source(&s,path,0);
    if (!p->naccept) error(&s, "expected at least one accept rule");
    p->first_idea = p->nguess;
    if (ideas) read_source(&s,ideas,1);
}

void unpack(const Program *p, int row, int col, Eval *e) {
    for (int i = p->early + p->late - 1; i >= 0; --i) {
        int *key = i < p->early ? &row : &col;
        const Axis *a = p->axis + i;
        int size = a->hi - a->lo + 1;
        e->vars[i] = a->lo + *key % size;
        *key /= size;
    }
}

void reset_eval(Eval *e) { ++e->epoch; e->fault = 0; }

int64_t evaluate(const Program *p, Eval *e, int node_id) {
    if (e->fault) return 0;
    if (e->allowed && --e->remaining < 0) { e->fault = -1; return 0; }
    if (e->stamp[node_id] == e->epoch) return e->cache[node_id];
    Expr n = p->tree[node_id];
    if (n.op == NUMBER) return n.value;
    if (n.op == VAR) return e->vars[n.value];
    if (n.op == ALL) {
        for (int i = 0; i < e->nclash; ++i) {
            e->vars[n.value] = e->clash[i];
            ++e->epoch; /* Invalidate cached expressions for the previous binding. */
            if (!evaluate(p,e,n.left)) return 0;
        }
        return 1;
    }
    int64_t a = evaluate(p,e,n.left), b = 0, v = 0;
    if (n.op != NEG && n.op != '!' && !(n.op == OR && a) && !(n.op == AND && !a))
        b = evaluate(p,e,n.right);
    if (e->fault) return 0;
    int bad = 0;
    switch (n.op) {
    case CAN: v = (e->allowed[a] >> (b - p->axis[p->early+p->late].lo)) & 1; break;
    case NEG: bad = __builtin_sub_overflow((int64_t)0,a,&v); break;
    case '!': v = !a; break;
    case AND: v = a && b; break;
    case OR: v = a || b; break;
    case NE: v = a != b; break;
    case EQ: v = a == b; break;
    case LE: v = a <= b; break;
    case GE: v = a >= b; break;
    case '<': v = a < b; break;
    case '>': v = a > b; break;
    case '+': bad = __builtin_add_overflow(a,b,&v); break;
    case '-': bad = __builtin_sub_overflow(a,b,&v); break;
    case '*': bad = __builtin_mul_overflow(a,b,&v); break;
    case '/': case '%':
        if (!b || (a == INT64_MIN && b == -1)) bad = 1;
        else v = n.op == '/' ? a / b : a % b;
        break;
    default: abort();
    }
    if (bad) e->fault = n.line;
    e->stamp[node_id] = e->epoch;
    return e->cache[node_id] = v;
}

static int conjunction(const Program *p, Eval *e, const int *rules, int count) {
    for (int i = 0; i < count; ++i)
        if (!evaluate(p, e, rules[i])) return 0;
    return 1;
}

int legal(const Program *p, Eval *e) { return conjunction(p,e,p->given,p->ngiven); }
int accepts(const Program *p, Eval *e) { return conjunction(p,e,p->accept,p->naccept); }
