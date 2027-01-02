#include "synth.h"
#include <stdlib.h>
#include <string.h>

enum { MAX_ROWS = 128 };

typedef struct { uint64_t lo, hi; } Set;

static Set bit(int i)
{
    uint64_t b = UINT64_C(1) << (i & 63);
    return i < 64 ? (Set){b, 0} : (Set){0, b};
}

static Set both(Set a, Set b) { return (Set){a.lo & b.lo, a.hi & b.hi}; }
static Set join(Set a, Set b) { return (Set){a.lo | b.lo, a.hi | b.hi}; }
static Set minus(Set a, Set b) { return (Set){a.lo & ~b.lo, a.hi & ~b.hi}; }
static int any(Set a) { return (a.lo | a.hi) != 0; }
static int has(Set a, int i) { return any(both(a, bit(i))); }

static int bits(uint64_t x)
{
    x -= (x >> 1) & UINT64_C(0x5555555555555555);
    x = (x & UINT64_C(0x3333333333333333)) + ((x >> 2) & UINT64_C(0x3333333333333333));
    x = (x + (x >> 4)) & UINT64_C(0x0f0f0f0f0f0f0f0f);
    return (int)((x * UINT64_C(0x0101010101010101)) >> 56);
}

static int size(Set a) { return bits(a.lo) + bits(a.hi); }

static int first(Set a)
{
    uint64_t x = a.lo ? a.lo : a.hi;
    return (a.lo ? 0 : 64) + bits((x & (0 - x)) - 1);
}

typedef struct {
    const uint64_t *mask;
    Set blocked;
} Group;

typedef struct {
    int n, m, lower, locked;
    uint64_t limit;
    uint64_t *a;
    Set (*support)[64];
    int width[MAX_ROWS], sat[MAX_ROWS];
    Partition *out;
    int root[MAX_ROWS], label[MAX_ROWS], clique[MAX_ROWS];
    Set edge[MAX_ROWS];
    Group group[MAX_ROWS];
    uint64_t trail[];
} Search;

static const uint64_t *row(const Search *s, int r)
{
    return s->a + r * s->m;
}

/* If one row implies another, the latter can follow its code forever.
   Equal rows point to the smaller index. All other links are strict. */
static Set reduce(Search *s)
{
    Set live = {0, 0};
    for (int i = 0; i < s->n; ++i) {
        s->root[i] = i;
        live = join(live, bit(i));
        for (int j = 0; j < i; ++j) {
            int ij = 1, ji = 1;
            for (int c = 0; c < s->m; ++c) {
                uint64_t a = row(s, i)[c], b = row(s, j)[c];
                if (!(a & b)) {
                    s->edge[i] = join(s->edge[i], bit(j));
                    s->edge[j] = join(s->edge[j], bit(i));
                    ij = ji = 0;
                    break;
                }
                ij &= !(a & ~b);
                ji &= !(b & ~a);
            }
            if (ji) s->root[i] = j;
            else if (ij) s->root[j] = i;
        }
    }
    for (int i = 0; i < s->n; ++i) {
        int r = i;
        while (s->root[r] != r) r = s->root[r];
        if (r != i && s->out->work < s->limit) {
            ++s->out->work;
            live = minus(live, bit(i));
            s->root[i] = r;
        } else s->root[i] = i;
    }
    return live;
}

static void save(Search *s, Set rest, int k)
{
    if (k + size(rest) >= s->out->count) return;
    for (int i = 0; i < s->n; ++i)
        if (has(rest, i)) s->label[i] = k++;
    s->out->count = k;
    for (int i = 0; i < s->n; ++i) s->out->group[i] = s->label[s->root[i]];
}

/* A clique needs distinct codes. Use it also to break color symmetry. */
static int densest(const Search *s, Set t)
{
    int best = -1, r = 0;
    for (Set u = t; any(u); ) {
        int i = first(u);
        u = minus(u, bit(i));
        int d = size(both(t, s->edge[i]));
        if (d > best) { best = d; r = i; }
    }
    return r;
}

static void seed(Search *s, Set live)
{
    int path[MAX_ROWS];
    for (Set t = live; any(t); ) {
        int r = s->locked ? first(t) : densest(s, t);
        t = minus(t, bit(r));
        int k = 0;
        Set pool = live;
        for (;;) {
            path[k++] = r;
            pool = both(pool, s->edge[r]);
            if (k + size(pool) <= s->locked || !any(pool)) break;
            r = densest(s, pool);
        }
        if (k > s->locked) {
            s->locked = k;
            memcpy(s->clique, path, (size_t)k * sizeof(int));
        }
    }
}

/* Distinct components of pair compatibility cannot share a group.
   Within each component count the clique members, and require at least
   two groups if some column has no witness for the whole component. */
static int component_bound(const Search *s, Set live)
{
    Set locked = {0, 0};
    for (int i = 0; i < s->locked; ++i) locked = join(locked, bit(s->clique[i]));
    int total = 0;
    while (any(live)) {
        Set component = bit(first(live));
        live = minus(live, component);
        for (Set todo = component; any(todo); ) {
            int r = first(todo);
            Set further = minus(live, s->edge[r]);
            live = minus(live, further);
            todo = join(minus(todo, bit(r)), further);
            component = join(component, further);
        }
        int need = size(both(component, locked));
        if (need < 2) {
            need = 1;
            for (int c = 0; c < s->m; ++c) {
                uint64_t x = UINT64_MAX;
                for (Set t = component; x && any(t); ) {
                    int i = first(t);
                    t = minus(t, bit(i));
                    x &= row(s, i)[c];
                }
                if (!x) { need = 2; break; }
            }
        }
        total += need;
    }
    return total;
}

static void adjust(Search *s, Set changed, int delta)
{
    while (any(changed)) {
        int i = first(changed);
        changed = minus(changed, bit(i));
        s->sat[i] += delta;
    }
}

static int choose(const Search *s, Set rest, int k)
{
    if (k < s->locked) return s->clique[k];
    int best = -1, r = 0;
    for (Set t = rest; any(t); ) {
        int i = first(t);
        t = minus(t, bit(i));
        int score = s->sat[i] * MAX_ROWS + size(both(rest, s->edge[i]));
        if (score > best || (score == best && s->width[i] < s->width[r])) { best = score; r = i; }
    }
    return r;
}

/* For each surviving action, index all rows that accept it. This lets a
   single intersection update propagate a whole set of exclusions. */
static void index_actions(Search *s, Set live)
{
    for (Set t = live; any(t); ) {
        int i = first(t);
        t = minus(t, bit(i));
        for (int c = 0; c < s->m; ++c) {
            uint64_t x = row(s, i)[c];
            s->width[i] += bits(x);
            while (x) {
                int b = bits((x & (0 - x)) - 1);
                s->support[c][b] = join(s->support[c][b], bit(i));
                x &= x - 1;
            }
        }
    }
}

static Set accepting(const Set *support, uint64_t x)
{
    Set hit = {0, 0};
    while (x) {
        int b = bits((x & (0 - x)) - 1);
        hit = join(hit, support[b]);
        x &= x - 1;
    }
    return hit;
}

/* Return false only when a branch was left unexplored for lack of work.
   The first descent doubles as a constructive greedy heuristic. */
static int visit(Search *s, Set rest, int k, int depth)
{
    save(s, rest, k);
    if (!any(rest) || k >= s->out->count || s->out->count == s->lower) return 1;
    int r = choose(s, rest, k);
    /* Rows excluded from all existing groups require fresh codes. */
    if (s->sat[r] == k && k >= s->locked) {
        int room = s->out->count - 1 - k;
        if (!room) return 1;
        Set forced = both(rest, s->edge[r]);
        for (int g = 0; g < k && any(forced); ++g)
            forced = both(forced, s->group[g].blocked);
        while (any(forced)) {
            if (!--room) return 1;
            if (size(forced) <= room) break;
            forced = both(forced, s->edge[densest(s, forced)]);
        }
    }
    Set next = minus(rest, bit(r));
    /* Prefer the existing code that rules out the fewest additional
       neighbors. Count pair exclusions only, without trial placements. */
    Set available = {0, 0};
    for (int i = 0; i < k; ++i)
        if (!has(s->group[i].blocked, r)) available = join(available, bit(i));
    for (;;) {
        int g = k, best = MAX_ROWS + 1;
        for (Set t = available; any(t); ) {
            int j = first(t);
            t = minus(t, bit(j));
            int cost = size(minus(both(next, s->edge[r]), s->group[j].blocked));
            if (cost < best) { best = cost; g = j; }
        }
        if (g < k) available = minus(available, bit(g));
        int nk = k + (g == k);
        if (nk >= s->out->count || s->out->count == s->lower) break;
        Group old = s->group[g];
        if (s->out->work == s->limit) return 0;
        ++s->out->work;
        const uint64_t *a = row(s, r);
        Group add = {a, s->edge[r]};
        int unchanged = 0;
        if (g < k) {
            uint64_t *buf = s->trail + depth * s->m;
            add.blocked = join(old.blocked, add.blocked);
            unchanged = 1;
            for (int c = 0; c < s->m; ++c) {
                uint64_t x = buf[c] = a[c] & old.mask[c];
                if (x == old.mask[c]) continue;
                unchanged = 0;
                /* Otherwise either the new row alone explains the ban,
                   or it takes several members together to explain it. */
                if (x != a[c]) {
                    Set candidates = minus(next, add.blocked);
                    if (any(candidates))
                        add.blocked = join(add.blocked,
                            minus(candidates, accepting(s->support[c], x)));
                }
            }
            add.mask = buf;
        }
        Set changed = both(next, minus(add.blocked, old.blocked));
        adjust(s, changed, 1);
        s->group[g] = add;
        s->label[r] = g;
        int done = visit(s, next, nk, depth + 1);
        s->group[g] = old;
        adjust(s, changed, -1);
        if (!done) return 0;
        /* A row accepting every remaining action can always move here. */
        if (unchanged || g == k) break;
    }
    return 1;
}

int synthesize(int rows, int cols, const uint64_t *allow, uint64_t budget, Partition *out)
{
    if (rows < 1 || rows > MAX_ROWS || cols < 1 || cols > 4096 ||
        rows * cols > 65536 || !allow || !out) return -1;
    for (int i = 0; i < rows * cols; ++i) if (!allow[i]) return -1;
    Search *s = calloc(1, sizeof(*s) + 2 * (size_t)rows * cols * sizeof(*allow));
    if (!s) return -2;
    *out = (Partition){.count = rows};
    for (int i = 0; i < rows; ++i) out->group[i] = i;
    s->out = out;
    s->limit = budget;
    s->a = s->trail + rows * cols;
    s->n = rows;
    /* A column with a universal witness imposes no constraint. */
    int keep[4096];
    for (int c = 0; c < cols; ++c) {
        uint64_t x = UINT64_MAX;
        for (int i = 0; i < rows && x; ++i) x &= allow[i * cols + c];
        if (!x) keep[s->m++] = c;
    }
    for (int i = 0; i < rows; ++i)
        for (int c = 0; c < s->m; ++c)
            s->a[i * s->m + c] = allow[i * cols + keep[c]];
    Set live = reduce(s);
    seed(s, live);
    s->lower = component_bound(s, live);
    save(s, live, 0);
    if (out->count == s->lower) out->proven = 1;
    else if (out->work < budget) {
        s->support = calloc((size_t)(s->m ? s->m : 1), sizeof(*s->support));
        if (!s->support) { free(s); return -2; }
        index_actions(s, live);
        out->proven = visit(s, live, 0, 0);
        free(s->support);
    }
    free(s);
    return 0;
}
