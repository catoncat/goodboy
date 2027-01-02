#ifndef GPC_CHECK_H
#define GPC_CHECK_H

/* Include after contract.h and the checked frontend's Decl and gen. */
enum { gpc_limit = sizeof(((GbGuess *)0)->node) / sizeof(GbNode) };

static int gp_validate(const GbGuess *g, int arity) {
    if (!g || arity < 1 || arity > 4 || g->n < 1 || g->n > gpc_limit) return 0;
    for (int i = 0; i < g->n; ++i) {
        const GbNode *p = &g->node[i];
        if (p->op == GP_LIT) continue;
        if (p->op == GP_ARG) {
            if (p->imm >= (uint32_t)arity) return 0;
            continue;
        }
        if (p->op < GP_ADD || p->op > GP_IF ||
            p->a < 0 || p->a >= i || p->b < 0 || p->b >= i) return 0;
        if (p->op == GP_IF && (p->c < 0 || p->c >= i)) return 0;
        if (p->op == GP_DIV || p->op == GP_MOD) {
            if (g->node[p->b].op != GP_LIT || !g->node[p->b].imm) return 0;
        }
        if (p->op == GP_SHL || p->op == GP_SHR) {
            if (g->node[p->b].op != GP_LIT || g->node[p->b].imm >= 32) return 0;
        }
    }
    return 1;
}

/* Validate once before scoring, evaluating rows or emitting. All nodes are
   pure and total, so evaluating both inputs of a select is safe. */
static uint32_t gp_eval(const GbGuess *g, const uint32_t x[4]) {
    uint32_t v[gpc_limit];
    for (int i = 0; i < g->n; ++i) {
        const GbNode *p = &g->node[i];
        if (p->op == GP_LIT) { v[i] = p->imm; continue; }
        if (p->op == GP_ARG) { v[i] = x[p->imm]; continue; }
        uint32_t a = v[p->a], b = v[p->b];
        switch (p->op) {
        case GP_ADD: v[i] = a + b; break;
        case GP_SUB: v[i] = a - b; break;
        case GP_MUL: v[i] = a * b; break;
        case GP_AND: v[i] = a & b; break;
        case GP_OR:  v[i] = a | b; break;
        case GP_XOR: v[i] = a ^ b; break;
        case GP_SHL: v[i] = a << b; break;
        case GP_SHR: v[i] = a >> b; break;
        case GP_MOD: v[i] = a % b; break;
        case GP_DIV: v[i] = a / b; break;
        case GP_EQ:  v[i] = a == b; break;
        case GP_LT:  v[i] = a < b; break;
        case GP_IF:  v[i] = a ? b : v[p->c]; break;
        default: return 0;
        }
    }
    return v[g->n - 1];
}

/* A reverse walk counts shared nodes once and excludes unreachable nodes. */
static int gpc_mark(const GbGuess *g, unsigned char live[gpc_limit]) {
    int count = 0;
    live[g->n - 1] = 1;
    for (int i = g->n - 1; i >= 0; --i) {
        if (!live[i]) continue;
        ++count;
        const GbNode *p = &g->node[i];
        if (p->op == GP_LIT || p->op == GP_ARG) continue;
        live[p->a] = 1;
        live[p->b] = 1;
        if (p->op == GP_IF) live[p->c] = 1;
    }
    return count;
}

static int gp_cost(const GbGuess *g) {
    unsigned char live[gpc_limit] = {0};
    return gpc_mark(g, live);
}

static void gp_emit(const GbGuess *g, Decl *d) {
    static const char *const gpc_symbol[] = {
        [GP_ADD] = "+", [GP_SUB] = "-", [GP_MUL] = "*", [GP_AND] = "&",
        [GP_OR] = "|", [GP_XOR] = "^", [GP_SHL] = "<<", [GP_SHR] = ">>",
        [GP_MOD] = "%", [GP_DIV] = "/", [GP_EQ] = "==", [GP_LT] = "<"
    };
    unsigned char live[gpc_limit] = {0};
    gpc_mark(g, live);
    for (int i = 0; i < g->n; ++i) {
        if (!live[i]) continue;
        const GbNode *p = &g->node[i];
        if (p->op == GP_LIT)
            gen("U gpc_%d=%luu;\n", i, (unsigned long)p->imm);
        else if (p->op == GP_ARG)
            gen("U gpc_%d=v%d;\n", i, d->fields[p->imm].id);
        else if (p->op == GP_IF)
            gen("U gpc_%d=gpc_%d ? gpc_%d : gpc_%d;\n", i, p->a, p->b, p->c);
        else if (p->a == p->b && (p->op == GP_EQ || p->op == GP_LT))
            gen("(void)gpc_%d;\nU gpc_%d=%du;\n", p->a, i, p->op == GP_EQ);
        else
            gen("U gpc_%d=gpc_%d %s gpc_%d;\n", i, p->a, gpc_symbol[p->op], p->b);
    }
    gen("return gpc_%d;\n", g->n - 1);
}
#endif
