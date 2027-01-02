#ifndef GB_EDIT_TREE_H
#define GB_EDIT_TREE_H

#include "goodboy.h"

// Row i stores item i followed by the summary of the unique node whose
// right child starts at i. Growing the tree never moves a split to a new row.
// Leaves are cheap to reconstruct, so they share two scratch summaries.
typedef struct {
    size_t stride, capacity;
    U n, *rows;
    const U *root;
    void (*empty)(U *);
    void (*leaf)(U *, U);
    void (*merge)(U *, const U *, const U *);
    U scratch[];
} GbEditTree;

static inline void gb_edit_free(void *ptr) {
    free(((GbEditTree *)ptr)->rows);
}

static inline GbEditTree *gb_edit_new(U words, void (*empty)(U *), void (*leaf)(U *, U),
                                      void (*merge)(U *, const U *, const U *)) {
    if (!words || words > 128) fail("invalid edit summary size");
    GbEditTree *t = alloc(sizeof *t + 2 * words * sizeof(U));
    *t = (GbEditTree){.stride = words + 1, .empty = empty, .leaf = leaf, .merge = merge};
    empty(t->scratch);
    t->root = t->scratch;
    rc_on_release(gb_edit_free, t);
    return t;
}

// Visit only the changed path and its siblings. A partial right edge skips
// absent children. If the left child is a leaf, so is the right child, and
// the two scratch slots remain distinct until their parent has been merged.
static inline const U *gb_edit_part(GbEditTree *t, size_t lo, size_t span, U pos, U *tmp) {
    while (lo + span / 2 >= t->n) span /= 2;
    if (span == 1) {
        t->leaf(tmp, t->rows[lo * t->stride]);
        return tmp;
    }
    size_t mid = lo + span / 2;
    U *dst = t->rows + mid * t->stride + 1;
    if (lo <= pos && pos < lo + span) {
        const U *l = gb_edit_part(t, lo, span / 2, pos, t->scratch);
        const U *r = gb_edit_part(t, mid, span / 2, pos, t->scratch + t->stride - 1);
        t->merge(dst, l, r);
    }
    return dst;
}

static inline void gb_edit_update(GbEditTree *t, U pos) {
    size_t span = 1;
    while (span < t->n) span *= 2;
    t->root = gb_edit_part(t, 0, span, pos, t->scratch);
}

static inline void gb_edit_append(GbEditTree *t, U x) {
    if (t->n == UINT32_MAX) fail("history limit");
    if (t->n == t->capacity) {
        size_t cap = t->capacity ? 2 * t->capacity : 1;
        if (cap > SIZE_MAX / sizeof(U) / t->stride) fail("history size overflow");
        U *rows = realloc(t->rows, cap * t->stride * sizeof(U));
        if (!rows) fail("history allocation failed");
        t->rows = rows;
        t->capacity = cap;
    }
    t->rows[t->n * t->stride] = x;
    ++t->n;
    gb_edit_update(t, t->n - 1);
}

static inline void gb_edit_replace(GbEditTree *t, U pos, U x) {
    if (pos >= t->n) fail("index out of bounds");
    t->rows[pos * t->stride] = x;
    gb_edit_update(t, pos);
}

static inline void gb_edit_undo(GbEditTree *t) {
    if (!t->n) return;
    if (--t->n) gb_edit_update(t, t->n - 1);
    else {
        t->empty(t->scratch);
        t->root = t->scratch;
    }
}

static inline const U *gb_edit_root(GbEditTree *t) {
    return t->root;
}
#endif
