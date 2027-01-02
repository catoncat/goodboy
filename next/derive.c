/* A different search space from the partition solver. Synthesize a
 * reusable feature, not the labels of a particular optimal partition.
 * A counterexample forbids every feature constant on its witness rows. */
#include "relation.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

enum { MAX_TERMS = 14000, SLOTS = 32768, MAX_CONFLICTS = 192,
       MAX_ATTEMPTS = 160000, MAX_COST = 7, LITERAL = 12 };
typedef struct {
    int op, a, b;
    int64_t value[MAX_ROWS];
} Term;
typedef struct {
    Model *m;
    int target, count, conflicts, checked, skipped, attempts;
    int budget, feedback, proposals, imported;
    int bucket[SLOTS];
    Conflict why[MAX_CONFLICTS];
    Term terms[MAX_TERMS];
} Lab;

static void display(const Lab *lab, int i, int vary) {
    const Term *e = lab->terms + i;
    if (e->op == VAR) printf("@%d",e->a);
    else if (e->op == NUMBER) {
        if (e->a == vary) fputs("k",stdout);
        else printf("%d",e->a);
    } else {
        putchar('(');
        display(lab,e->a,vary);
        if (e->op == EQ) fputs(" == ",stdout);
        else printf(" %c ",e->op);
        display(lab,e->b,vary);
        putchar(')');
    }
}

static int parameter(const Lab *lab, int i) {
    const Term *e = lab->terms+i;
    if (e->op == NUMBER) return e->a >= 2 ? e->a : -1;
    if (e->op == VAR) return -1;
    int k = parameter(lab,e->b);
    return k >= 2 ? k : parameter(lab,e->a);
}

static int calculate(const Lab *lab, int op, int a, int b, int64_t value[]) {
    int n = lab->m->p.rows;
    for (int r = 0; r < n; ++r) {
        int64_t x = lab->terms[a].value[r], y = lab->terms[b].value[r];
        switch (op) {
        case '+': if (__builtin_add_overflow(x,y,value+r)) return 0; break;
        case '-': if (__builtin_sub_overflow(x,y,value+r)) return 0; break;
        case '*': if (__builtin_mul_overflow(x,y,value+r)) return 0; break;
        case '%': case '/':
            if (!y || (x == INT64_MIN && y == -1)) return 0;
            value[r] = op == '/' ? x / y : x % y;
            break;
        case '<': value[r] = x < y; break;
        case EQ: value[r] = x == y; break;
        default: abort();
        }
    }
    return 1;
}

static int candidate(Lab *lab, Term *t) {
    int n = lab->m->p.rows;
    unsigned h = 19;
    for (int i = 0; i < n; ++i) {
        uint64_t v = (uint64_t)t->value[i];
        h = h*65599u + (unsigned)(v ^ (v>>32));
    }
    h %= SLOTS;
    while (lab->bucket[h]) {
        const Term *prev = lab->terms+lab->bucket[h]-1;
        if (!memcmp(prev->value,t->value,(size_t)n*sizeof(int64_t))) return 0;
        h = (h+1) % SLOTS;
    }
    lab->terms[lab->count++] = *t;
    lab->bucket[h] = lab->count;
    for (int j = lab->conflicts-1; lab->feedback && j >= 0; --j) {
        const Conflict *w = lab->why+j;
        int k = 1;
        while (k < w->n && t->value[w->rows[k]] == t->value[w->rows[0]]) ++k;
        if (k == w->n) { ++lab->skipped; return 0; }
    }
    Partition p;
    partition(t->value,n,&p);
    if (p.count > lab->target) return 0;
    ++lab->checked;
    Conflict w;
    if (verify(lab->m,&p,lab->feedback ? &w : NULL)) return 1;
    if (!lab->feedback) return 0;
    if (lab->conflicts < MAX_CONFLICTS) lab->why[lab->conflicts++] = w;
    return 0;
}

/* Try learned experiments before generating expressions. They must earn
 * their place on the new domain and consume the same proposal budget.
 * Retain only their contradictions, never their input-output table. */
static int warm_start(Lab *lab) {
    Program *p = &lab->m->p;
    Eval e = {0};
    for (int i = p->first_idea; i < p->nguess; ++i) {
        Guess *g = &p->guesses[i];
        for (int k = g->param.lo; k <= g->param.hi; ++k) {
            if (lab->proposals >= lab->budget) return 0;
            ++lab->proposals;
            int64_t values[MAX_ROWS];
            for (int r = 0; r < p->rows; ++r) {
                unpack(p,r,0,&e);
                reset_eval(&e);
                e.vars[MAX_AXES] = k;
                values[r] = evaluate(p,&e,g->expr);
                if (e.fault) break;
            }
            if (e.fault) continue;
            Partition trial;
            partition(values,p->rows,&trial);
            if (trial.count > lab->target) continue;
            Conflict w;
            ++lab->checked;
            if (verify(lab->m,&trial,lab->feedback ? &w : NULL)) {
                lab->imported = i+1;
                return 1;
            }
            if (lab->feedback && lab->conflicts < MAX_CONFLICTS)
                lab->why[lab->conflicts++] = w;
        }
    }
    return 0;
}

static int search(Lab *lab) {
    static const int ops[] = {'/', '%', EQ, '<', '+', '-', '*'};
    const Program *p = &lab->m->p;
    Eval e = {0};
    int begin[MAX_COST+3] = {0};
    for (int i = -LITERAL-1; i < p->early; ++i) {
        if (lab->count+lab->proposals >= lab->budget) return 0;
        Term t = {.op=i<0?NUMBER:VAR, .a=i<0?i+LITERAL+1:i};
        for (int r = 0; r < p->rows; ++r) {
            unpack(p,r,0,&e);
            t.value[r] = i < 0 ? t.a : e.vars[i];
        }
        if (candidate(lab,&t)) return 1;
    }
    begin[2] = begin[3] = lab->count;
    for (int cost = 3; cost <= MAX_COST; cost += 2) {
        for (int left = 1; left < cost; left += 2) {
            int right = cost - left - 1;
            for (int a = begin[left]; a < begin[left+1]; ++a)
                for (int b = begin[right]; b < begin[right+1]; ++b)
                    for (size_t k = 0; k < sizeof ops / sizeof *ops; ++k) {
                        int op = ops[k];
                        if (lab->terms[a].op == NUMBER && lab->terms[b].op == NUMBER) continue;
                        if ((op == EQ || op == '+' || op == '*') && a > b) continue;
                        if (lab->count+lab->proposals >= lab->budget || lab->attempts >= MAX_ATTEMPTS) return 0;
                        ++lab->attempts;
                        Term t = {.op=op,.a=a,.b=b};
                        if (calculate(lab,op,a,b,t.value) && candidate(lab,&t)) return 1;
                    }
        }
        begin[cost+1] = begin[cost+2] = lab->count;
    }
    return 0;
}

int derive(Model *m, const Partition *plan, int show, int terms, int feedback) {
    Lab *lab = calloc(1,sizeof(*lab));
    if (!lab) { fputs("no memory for expression search\n",stderr); return 4; }
    lab->m = m;
    lab->target = plan->count;
    lab->budget = terms;
    lab->feedback = feedback;
    int success = warm_start(lab) || search(lab);
    if (show) fprintf(stderr,"derive: %d proposals, %d imported, %d witnesses, %d screened, %d full checks\n",
                      lab->count+lab->proposals,lab->proposals,lab->conflicts,lab->skipped,lab->checked);
    if (lab->imported) {
        const Guess *g = &m->p.guesses[lab->imported-1];
        if (show) fprintf(stderr,"derive: reused %s\n",g->name);
        /* Save the exact input declaration. It remains a proposal, not a
         * claim of correctness in any other domain. */
        fputs(g->source,stdout);
        putchar('\n');
    } else if (success) {
        int i = lab->count-1, k = parameter(lab,i);
        if (show && k >= 2) fprintf(stderr,"derive: witness parameter %d\n",k);
        char name[NAME_SIZE] = "learned";
        for (int suffix = 2;; ++suffix) {
            int used = 0;
            for (int j = 0; j < m->p.nguess; ++j)
                if (!strcmp(name,m->p.guesses[j].name)) used = 1;
            if (!used) break;
            snprintf(name,sizeof name,"learned%d",suffix);
        }
        printf("guess %s",name);
        if (k >= 2) printf("(k in 2..%d)",LITERAL);
        fputs(" = ",stdout);
        display(lab,i,k);
        putchar('\n');
    } else fputs("no expression within the synthesis budget\n",stderr);
    free(lab);
    return success ? (fflush(stdout) || ferror(stdout) ? 2 : 0) : 4;
}
