#include "relation.h"
#include "refine.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static void tuple(const Program *p, int row, int col, int from, int to) {
    Eval e = {0};
    unpack(p,row,col,&e);
    fputc('(',stderr);
    for (int i = from; i < to; ++i) {
        if (i > from) fputs(", ",stderr);
        fprintf(stderr,"%s=%" PRId64,p->axis[i].name,e.vars[i]);
    }
    fputc(')',stderr);
}

static void check_fault(const Program *p, const Eval *e, int row, int col) {
    if (!e->fault) return;
    fprintf(stderr,"arithmetic fault at line %d for ",e->fault);
    tuple(p,row,col,0,p->early+p->late);
    fputc('\n',stderr);
    exit(2);
}

static uint64_t full(const Program *p) {
    return UINT64_MAX >> (64 - p->answers);
}

/* Only the source semantics determine this matrix. An impossible context
 * contributes no constraint to any class, hence the universal set. */
static void compile_relation(Model *m) {
    const Program *p = &m->p;
    Eval e = {0};
    int z = p->early+p->late;
    for (int r = 0; r < p->rows; ++r) for (int c = 0; c < p->cols; ++c) {
        unpack(p,r,c,&e);
        reset_eval(&e);
        int active = legal(p,&e);
        check_fault(p,&e,r,c);
        uint64_t mask = 0;
        if (!active) mask = full(p);
        else {
            ++m->legal_pairs;
            for (int a = 0; a < p->answers; ++a) {
                e.vars[z] = p->axis[z].lo + a;
                reset_eval(&e);
                int ok = accepts(p,&e);
                check_fault(p,&e,r,c);
                if (ok) mask |= UINT64_C(1) << a;
            }
            if (!mask) {
                fputs("no acceptable answer for ",stderr);
                tuple(p,r,c,0,z);
                fputc('\n',stderr);
                exit(3);
            }
        }
        m->allowed[r*p->cols+c] = mask;
    }
    if (!m->legal_pairs) { fputs("no legal input\n",stderr); exit(2); }
}

void partition(const int64_t *values, int rows, Partition *plan) {
    *plan = (Partition){0};
    for (int i = 0; i < rows; ++i) {
        int j = 0;
        while (j < i && values[j] != values[i]) ++j;
        plan->group[i] = j < i ? plan->group[j] : plan->count++;
    }
}

/* Shrink an inconsistent class by deletion. No pairwise assumption. */
static void shrink(const Model *m, Conflict *w) {
    for (int i = w->n-1; i >= 0; --i) {
        uint64_t common = full(&m->p);
        for (int j = 0; j < w->n; ++j)
            if (j != i) common &= m->allowed[w->rows[j]*m->p.cols+w->col];
        if (!common) {
            --w->n;
            memmove(w->rows+i,w->rows+i+1,(size_t)(w->n-i)*sizeof(int));
        }
    }
}

int verify(Model *m, const Partition *plan, Conflict *why) {
    const Program *p = &m->p;
    if (plan->count < 1 || plan->count > p->rows) return 0;
    int seen[MAX_ROWS] = {0};
    for (int r = 0; r < p->rows; ++r) {
        int g = plan->group[r];
        if (g < 0 || g >= plan->count) return 0;
        seen[g] = 1;
    }
    for (int g = 0; g < plan->count; ++g) if (!seen[g]) return 0;
    for (int c = 0; c < p->cols; ++c) {
        uint64_t common[MAX_ROWS];
        for (int g = 0; g < plan->count; ++g) common[g] = full(p);
        for (int r = 0; r < p->rows; ++r) {
            int g = plan->group[r];
            common[g] &= m->allowed[r*p->cols+c];
            if (!common[g]) {
                if (why) {
                    *why = (Conflict){.col=c};
                    for (int i = 0; i <= r; ++i)
                        if (plan->group[i] == g) why->rows[why->n++] = i;
                    shrink(m,why);
                }
                return 0;
            }
        }
        for (int g = 0; g < plan->count; ++g) {
            int a = 0;
            while (!(common[g] & (UINT64_C(1)<<a))) ++a;
            m->decisions[g*p->cols+c] = (unsigned char)a;
        }
    }
    return 1;
}

void explain_conflict(const Model *m, const Conflict *why) {
    const Program *p = &m->p;
    fprintf(stderr,"conflict %d histories at ",why->n);
    tuple(p,0,why->col,p->early,p->early+p->late);
    fputc('\n',stderr);
    for (int i = 0; i < why->n; ++i) {
        int r = why->rows[i];
        fputs("  ",stderr);
        tuple(p,r,0,0,p->early);
        fputs(" allows {",stderr);
        uint64_t mask = m->allowed[r*p->cols+why->col];
        for (int a = 0, sep = 0; a < p->answers; ++a) {
            if ((mask >> a) & 1) {
                fprintf(stderr,"%s%d",sep ? "," : "",p->axis[p->early+p->late].lo+a);
                sep = 1;
            }
        }
        fputs("}\n",stderr);
    }
}

/* Re-evaluate each emitted answer against the source, with no dependence
 * on masks or on how the groups were obtained. */
static int replay(const Model *m, const Partition *plan) {
    const Program *p = &m->p;
    Eval e = {0};
    int z = p->early+p->late;
    for (int r = 0; r < p->rows; ++r) for (int c = 0; c < p->cols; ++c) {
        unpack(p,r,c,&e);
        reset_eval(&e);
        if (!legal(p,&e)) { if (e.fault) return 0; continue; }
        int a = m->decisions[plan->group[r]*p->cols+c];
        e.vars[z] = p->axis[z].lo+a;
        if (a >= p->answers || !accepts(p,&e) || e.fault) return 0;
    }
    return 1;
}

static Partition first_fit(const Model *m) {
    const Program *p = &m->p;
    static uint64_t common[MAX_CELLS];
    Partition plan = {0};
    for (int r = 0; r < p->rows; ++r) {
        int g = 0;
        for (; g < plan.count; ++g) {
            int c = 0;
            ++plan.work;
            for (; c < p->cols; ++c)
                if (!(common[g*p->cols+c] & m->allowed[r*p->cols+c])) break;
            if (c == p->cols) break;
        }
        int fresh = g == plan.count;
        if (fresh) ++plan.count;
        plan.group[r] = g;
        for (int c = 0; c < p->cols; ++c)
            common[g*p->cols+c] = m->allowed[r*p->cols+c] &
                (fresh ? full(p) : common[g*p->cols+c]);
    }
    plan.proven = plan.count == 1;
    return plan;
}

static Partition try_guess(Model *m, const Guess *g, int show) {
    const Program *p = &m->p;
    Partition best = {0};
    Eval e = {0};
    int best_param = 0;
    for (int k = g->param.lo; k <= g->param.hi; ++k) {
        int64_t value[MAX_ROWS];
        e.vars[MAX_AXES] = k;
        int r = 0;
        for (; r < p->rows; ++r) {
            unpack(p,r,0,&e);
            reset_eval(&e);
            value[r] = evaluate(p,&e,g->expr);
            if (e.fault) break;
        }
        ++best.work;
        if (show) {
            fprintf(stderr,"guess %s",g->name);
            if (*g->param.name) fprintf(stderr,"(%d)",k);
            fputs(": ",stderr);
        }
        if (e.fault) {
            if (show) {
                fprintf(stderr,"arithmetic fault at line %d for ",e.fault);
                tuple(p,r,0,0,p->early); fputc('\n',stderr);
            }
            continue;
        }
        Partition trial;
        partition(value,p->rows,&trial);
        Conflict why;
        if (!verify(m,&trial,show ? &why : NULL)) {
            if (show) explain_conflict(m,&why);
            continue;
        }
        if (show) fprintf(stderr,"valid with %d symbols\n",trial.count);
        if (!best.count || trial.count < best.count) {
            trial.work = best.work;
            best = trial;
            best_param = k;
        }
    }
    if (show && best.count && *g->param.name)
        fprintf(stderr,"best %s(%d) uses %d symbols\n",g->name,best_param,best.count);
    return best;
}

static unsigned long number(const char *s, unsigned long limit) {
    if (*s < '0' || *s > '9') goto bad;
    char *end;
    unsigned long x = strtoul(s,&end,10);
    if (!*end && x <= limit) return x;
bad:
    fprintf(stderr,"expected a decimal value up to %lu\n",limit);
    exit(2);
}

// The method sees the semantics, with no names, guess annotations or scores.
// Decimal signed words cover all bit sets, including the 64th answer.
static int observe(const Model *m) {
    const Program *p=&m->p;
    printf("%d\n%d\n%d\n",p->rows,p->cols,p->answers);
    for (int i=0;i<p->rows*p->cols;++i)
        printf("%" PRId64 "\n",(int64_t)m->allowed[i]);
    return fflush(stdout) || ferror(stdout) ? 2 : 0;
}

// A proposal is data. Check the exact shape, normalize arbitrary label
// names, then reconstruct every decision and replay the original predicates.
static int read_labels(Model *m, const char *path, Partition *plan) {
    FILE *in=fopen(path,"rb");
    if (!in) { perror(path); return 2; }
    int64_t labels[MAX_ROWS];
    int rows=m->p.rows;
    for (int r=0;r<rows;++r) {
        int c=fgetc(in), count=0, v=0;
        while (c>='0' && c<='9') {
            if (++count>3) goto malformed;
            v=v*10+(c-'0'); c=fgetc(in);
        }
        if (!count || v>=rows || c!='\n') goto malformed;
        labels[r]=v;
    }
    if (fgetc(in)!=EOF || ferror(in)) goto malformed;
    fclose(in);
    partition(labels,rows,plan);
    Conflict why;
    if (verify(m,plan,&why)) return 0;
    explain_conflict(m,&why);
    return 3;
malformed:
    fclose(in);
    fprintf(stderr,"expected %d labels in 0..%d, one per line\n",rows,rows-1);
    return 2;
}

int main(int argc, char **argv) {
    static Model m;
    Program *p = &m.p;
    const char *using = NULL, *path = NULL, *ideas = NULL, *labels = NULL;
    uint64_t budget = 50000;
    int terms = 14000, feedback = 1;
    int show = 0, method = 0, side = 0, limit = MAX_ROWS, methods = 0, sides = 0;
    // Parse the entire request before a user-supplied method can run.
    int prepare=argc>1 && !strcmp(argv[1],"prepare");
    if (prepare) { --argc; ++argv; }
    if (argc < 3) goto usage;
    if (!strcmp(argv[1],"observe")) {
        if (argc!=3 || argv[2][0]=='-') goto usage;
        read_program(p,argv[2],NULL);
        compile_relation(&m);
        return observe(&m);
    }
    for (int i = 2; i < argc; ++i) {
        const char *a = argv[i];
        methods += !strcmp(a,"--refine") || !strcmp(a,"--identity") || !strcmp(a,"--greedy") || !strncmp(a,"--using=",8);
        sides += !strcmp(a,"--sender") || !strcmp(a,"--receiver");
        if (!strcmp(a,"--explain")) show = 1;
        else if (!strncmp(a,"--ideas=",8) && !ideas) ideas = a+8;
        else if (!strcmp(a,"--no-feedback") && !strcmp(argv[1],"derive")) feedback = 0;
        else if (!strncmp(a,"--terms=",8) && !strcmp(argv[1],"derive"))
            terms = (int)number(a+8,14000);
        else if (!strncmp(a,"--labels=",9) && a[9] && strcmp(argv[1],"derive")) {
            labels=a+9; ++methods; method=5;
        }
        else if (!strcmp(a,"--refine")) method = 4;
        else if (!strcmp(a,"--identity")) method = 1;
        else if (!strcmp(a,"--greedy")) method = 2;
        else if (!strncmp(a,"--using=",8)) { using = a+8; method = 3; }
        else if (!strncmp(a,"--budget=",9)) budget = number(a+9,1000000);
        else if (!strncmp(a,"--limit=",8)) limit = (int)number(a+8,MAX_ROWS);
        else if (!strcmp(a,"--sender")) side = 1;
        else if (!strcmp(a,"--receiver")) side = 2;
        else if (a[0] == '-' || path) goto usage;
        else path = a;
    }
    if (!path || (side && strcmp(argv[1],"emit")) || methods > 1 || sides > 1) goto usage;
    if (strcmp(argv[1],"check") && strcmp(argv[1],"emit") && strcmp(argv[1],"derive"))
        goto usage;
    read_program(p,path,ideas);
    if (method == 4 && !p->ntries) {
        fputs("--refine needs a try declaration in --ideas=FILE\n",stderr);
        return 2;
    }
    if (p->ntries && !strcmp(argv[1],"derive")) {
        fputs("derive accepts only expression guesses as ideas\n",stderr);
        return 2;
    }
    compile_relation(&m);
    if (prepare) return observe(&m);
    Partition plan = {0}, proposal = {0};
    int matched = 0;
    const char *winner = NULL;
    if (show) {
        fprintf(stderr,"domain %d early x %d late, %d legal pairs\n",p->rows,p->cols,m.legal_pairs);
        Partition blank = {.count=1};
        Conflict why;
        if (verify(&m,&blank,&why)) fputs("forget everything: valid\n",stderr);
        else { fputs("forget everything: ",stderr); explain_conflict(&m,&why); }
    }
    for (int i = 0; i < p->nguess; ++i) {
        if (!strcmp(argv[1],"derive") && !using) continue;
        const Guess *g = p->guesses+i;
        int selected = using && !strcmp(g->name,using);
        if (!show && method && !selected) continue;
        Partition trial = try_guess(&m,g,show || selected);
        if (selected) { plan = trial; matched = 1; }
        if (trial.count && (!proposal.count || trial.count < proposal.count)) {
            proposal = trial;
            winner = g->name;
        }
    }
    Partition split = {0};
    if (p->ntries && (!method || method == 4)) {
        int success = refine(&m,&split,show);
        if (!success && method == 4) {
            fputs("no complete refinement within the search limits\n",stderr);
            return 4;
        }
        if (success && (!proposal.count || split.count < proposal.count)) {
            proposal = split;
            winner = "refinement";
        }
    }
    if (labels) {
        int status=read_labels(&m,labels,&plan);
        if (status) return status;
    } else if (method == 4) plan = split;
    else if (method == 3) {
        if (!matched) { fprintf(stderr,"unknown guess '%s'\n",using); return 2; }
        if (!plan.count) { fputs("guess refuted\n",stderr); return 3; }
    } else if (method == 1) {
        plan.count = p->rows;
        for (int i = 0; i < p->rows; ++i) plan.group[i] = i;
    } else if (method == 2) plan = first_fit(&m);
    else if (synthesize(p->rows,p->cols,m.allowed,budget,&plan)) {
        fputs("search failed\n",stderr); return 4;
    }
    if (!method && proposal.count && proposal.count < plan.count) {
        if (plan.proven) { fputs("inconsistent lower bound\n",stderr); return 5; }
        if (show) fprintf(stderr,"using %s instead of %d symbols\n",winner,plan.count);
        proposal.work = plan.work;
        plan = proposal;
    }
    if (!verify(&m,&plan,NULL) || !replay(&m,&plan)) {
        fputs("internal error: a candidate failed independent replay\n",stderr);
        return 5;
    }
    if (plan.count == 1) plan.proven = 1;
    if (show) {
        fprintf(stderr,"verified %d input pairs; symbols %d; minimal %s; trials %" PRIu64 "\n",
                m.legal_pairs,plan.count,plan.proven ? "yes" : "unknown",plan.work);
        fputs("codes",stderr);
        for (int r = 0; r < p->rows; ++r) fprintf(stderr," %d",plan.group[r]);
        fputc('\n',stderr);
    }
    if (plan.count > limit) {
        if (plan.proven) { fprintf(stderr,"need at least %d symbols\n",plan.count); return 3; }
        fputs("no plan within limit found; minimum unknown\n",stderr); return 4;
    }
    if (!strcmp(argv[1],"emit")) generate(&m,&plan,side);
    if (!strcmp(argv[1],"derive")) return derive(&m,&plan,show,terms,feedback);
    return fflush(stdout) || ferror(stdout) ? 2 : 0;
usage:
    fputs("usage: goodboy check|emit|derive [--explain] [--limit=N] [--budget=N] "
          "[--ideas=FILE] [--using=NAME|--identity|--greedy|--refine|--labels=FILE] [--sender|--receiver] [--terms=N|--no-feedback] FILE.boy\n",stderr);
    return 2;
}
