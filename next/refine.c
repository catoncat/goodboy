#include "refine.h"
#include <stdio.h>

/* Charge expression visits, including every iteration of nested all calls. */
enum { TRIAL_BUDGET = 2000000 };

typedef struct {
    const Model *m;
    Eval e;
    int rows[MAX_ROWS], nrows, side[MAX_ROWS], clash[MAX_COLS];
    uint64_t questions;
} Search;

/* Enumerate in declaration order, with the last parameter varying fastest. */
static int ask(Search *s, const Refinement *rule, int param) {
    const Program *p = &s->m->p;
    Eval *e = &s->e;
    if (param < rule->nparams) {
        int clash = rule->domain[param] == CLASH;
        int count = clash ? e->nclash : p->answers;
        for (int i = 0; i < count; ++i) {
            e->vars[MAX_AXES + param] = clash ? e->clash[i] : p->axis[p->early+p->late].lo + i;
            if (ask(s, rule, param + 1)) return 1;
            if (e->fault) return 0;
        }
        return 0;
    }
    ++s->questions;
    int split = 0;
    for (int i = 0; i < s->nrows; ++i) {
        int row = s->rows[i];
        unpack(p, row, 0, e);
        e->allowed = s->m->allowed + row * p->cols;
        reset_eval(e);
        s->side[i] = evaluate(p, e, rule->expr) != 0;
        if (e->fault) return 0;
        if (s->side[i] != s->side[0]) split = 1;
    }
    return split;
}

static int run(Search *s, const Trial *t, Partition *plan) {
    const Program *p = &s->m->p;
    s->e.clash = s->clash;
    s->e.remaining = TRIAL_BUDGET;
    /* Revisit the first half immediately. The second gets a fresh group ID. */
    for (int g = 0; g < plan->count;) {
        s->nrows = 0;
        for (int r = 0; r < p->rows; ++r)
            if (plan->group[r] == g) s->rows[s->nrows++] = r;
        s->e.nclash = 0;
        for (int c = 0; c < p->cols; ++c) {
            uint64_t common = UINT64_MAX;
            for (int i = 0; i < s->nrows && common; ++i)
                common &= s->m->allowed[s->rows[i] * p->cols + c];
            if (!common) s->clash[s->e.nclash++] = c;
        }
        if (!s->e.nclash) { ++g; continue; }
        int i = 0;
        for (; i < t->count; ++i) {
            if (ask(s, &p->refinements[t->rule[i]], 0)) break;
            if (s->e.fault) return 0;
        }
        if (i == t->count) return 0;
        for (int j = 1; j < s->nrows; ++j)
            if (s->side[j] != s->side[0]) plan->group[s->rows[j]] = plan->count;
        ++plan->count;
    }
    return 1;
}

static void describe(const Program *p, const Trial *t) {
    fputs("try ", stderr);
    for (int i = 0; i < t->count; ++i)
        fprintf(stderr, "%s%s", i ? ", " : "", p->refinements[t->rule[i]].name);
}

int refine(Model *m, Partition *best, int explain) {
    const Program *p = &m->p;
    const Trial *winner = NULL;
    uint64_t work = 0;
    for (int i = 0; i < p->ntries; ++i) {
        const Trial *t = &p->tries[i];
        Search s = {.m = m};
        Partition plan = {.count = 1};
        int valid = run(&s, t, &plan) && verify(m, &plan, NULL);
        work += s.questions;
        if (explain) {
            describe(p, t);
            if (valid) fprintf(stderr, ": valid with %d symbols\n", plan.count);
            else if (s.e.fault < 0) fputs(": work limit reached\n", stderr);
            else if (s.e.fault) fprintf(stderr, ": arithmetic fault at line %d\n", s.e.fault);
            else fputs(": no complete plan\n", stderr);
        }
        if (valid && (!winner || plan.count < best->count)) {
            plan.proven = plan.count == 1;
            *best = plan;
            winner = t;
        }
    }
    if (!winner) return 0;
    best->work = work;
    if (explain) {
        fputs("best ", stderr);
        describe(p, winner);
        fprintf(stderr, " uses %d symbols, codes", best->count);
        for (int r = 0; r < p->rows; ++r) fprintf(stderr, " %d", best->group[r]);
        fputc('\n', stderr);
    }
    return 1;
}
