#include "checked_runtime.h"
#include <assert.h>

// Count payload growth and cleanup while using the real region allocator.
static unsigned live, growths;
static size_t largest;
static void *resize_rows(void *p, size_t size) {
    if (!p) ++live;
    ++growths;
    if (size > largest) largest = size;
    return realloc(p, size);
}
static void free_rows(void *p) {
    if (p) { assert(live); --live; }
    free(p);
}
#define realloc resize_rows
#define free free_rows
#include "edit_tree.h"
#undef free
#undef realloc

// A segment transforms h to h*power + hash, modulo 2^32.
enum { BASE = 16777619, N = 2049 };
static U items[N], n, merges, leaves, empties, checks, max_merges, max_leaves;
static void empty(U *d) {
    ++empties;
    d[0] = 0; d[1] = 1;
}
static void leaf(U *d, U x) {
    ++leaves;
    d[0] = x; d[1] = BASE;
}
static void merge(U *d, const U *l, const U *r) {
    assert(d != l && d != r && l != r);
    ++merges;
    d[0] = l[0] * r[1] + r[0];
    d[1] = l[1] * r[1];
}
static void check(GbEditTree *t) {
    U hash = 0, power = 1, height = 0;
    for (U i = 0; i < n; ++i) {
        hash = hash * BASE + items[i];
        power *= BASE;
    }
    for (U k = 1; k < n; k *= 2) ++height;
    assert(merges <= height && leaves <= 3 && empties <= !n);
    if (merges > max_merges) max_merges = merges;
    if (leaves > max_leaves) max_leaves = leaves;
    merges = leaves = empties = 0;
    for (int i = 0; i < 4; ++i) {
        const U *r = gb_edit_root(t);
        assert(r[0] == hash && r[1] == power);
    }
    assert(!merges && !leaves && !empties);
    ++checks;
}
static void push(GbEditTree *t, U x) {
    items[n++] = x;
    gb_edit_append(t, x);
    check(t);
}
static void pop(GbEditTree *t) {
    if (n) --n;
    gb_edit_undo(t);
    check(t);
}
static void replace(GbEditTree *t, U pos, U x) {
    items[pos] = x;
    gb_edit_replace(t, pos, x);
    check(t);
}

int main(int argc, char **argv) {
    GbEditTree *t = gb_edit_new(2, empty, leaf, merge);
    if (argc > 1) {
        if (!strcmp(argv[1], "empty")) {
            gb_edit_replace(t, 0, 9);
            return 1;
        }
        gb_edit_append(t, 7);
        gb_edit_append(t, 8);
        gb_edit_undo(t);
        gb_edit_replace(t, !strcmp(argv[1], "end") ? 1 : UINT32_MAX, 9);
        return 1;
    }
    check(t);
    pop(t);
    for (U i = 0; i < N; ++i) {
        RcMark mark = rc_mark();
        push(t, UINT32_MAX - i * 2654435761u);
        rc_rewind(mark);
        assert(live == 1);
        replace(t, i / 2, i * 1777u);
        if (i < 65)
            for (U j = 0; j <= i; ++j) replace(t, j, j ^ (i * 31u));
    }
    unsigned allocations = growths;
    assert(allocations <= 13 && largest < 2 * N * 3 * sizeof(U));
    while (n) {
        replace(t, 0, n);
        replace(t, n - 1, UINT32_MAX);
        pop(t);
        push(t, n);
        pop(t);
    }
    assert(growths == allocations);
    pop(t);
    push(t, 42);
    RcMark mark = rc_mark();
    GbEditTree *inner = gb_edit_new(2, empty, leaf, merge);
    gb_edit_append(inner, 27);
    assert(gb_edit_root(inner)[0] == 27 && live == 2);
    rc_rewind(mark);
    assert(live == 1);
    leaves = empties = 0;
    check(t);
    rc_reset();
    assert(!live);
    printf("%u checks, max %u merges and %u leaves, %u growths, %zu peak payload bytes\n",
           checks, max_merges, max_leaves, allocations, largest);
}
