#include "goodboy.h"

RcCounter rc_counter(U reserve) {
    U cap = reserve < 8 ? 8 : reserve;
    Z buckets = (Z)cap * 9 / 4;
    if (buckets > UINT32_MAX) fail("counter too large");
    size_t width = cap <= UINT16_MAX ? sizeof(uint16_t) : sizeof(U);
    RcCounter c = {alloc((size_t)cap * sizeof(RcFrequency)), cap, 0,
                   alloc((size_t)buckets * width), (U)buckets};
    return c;
}

/* A bucket holds a one-based index. Only the index array pays for the
 * low load factor. The entries are contiguous in first-seen order. */
static RcFrequency *counter_slot(RcCounter *c, U hash, Z bits) {
    U i = (U)(((Z)hash * c->buckets) >> 32);
    bool small = c->cap <= UINT16_MAX;
    for (;;) {
        U id = small ? ((uint16_t *)c->slots)[i] : ((U *)c->slots)[i];
        if (!id) {
            if (c->len == c->cap) return NULL;
            id = ++c->len;
            if (small) ((uint16_t *)c->slots)[i] = (uint16_t)id;
            else ((U *)c->slots)[i] = id;
            RcFrequency *e = &c->entries[id - 1];
            e->bits = bits;
            e->hash = hash;
            return e;
        }
        if (c->entries[id - 1].bits == bits) return &c->entries[id - 1];
        if (++i == c->buckets) i = 0;
    }
}

void rc_increment(RcCounter *c, const char *key) {
    /* Build a zero-padded key and its FNV-1a hash in the same pass.
     * Even a one-byte input string is safe to read here. */
    Z bits = 0;
    U hash = 2166136261u;
    for (size_t i = 0; key[i]; ++i) {
        if (i == sizeof bits - 1) fail("counter key too long");
        ((B *)&bits)[i] = (B)key[i];
        hash = (hash ^ (B)key[i]) * 16777619u;
    }
    rc_count_packed(c, bits, hash);
}

void rc_count_packed(RcCounter *c, Z bits, U hash) {
    RcFrequency *e = counter_slot(c, hash, bits);
    if (!e) {
        RcCounter grown = rc_counter(c->cap * 2);
        for (U i = 0; i < c->len; ++i) {
            RcFrequency old = c->entries[i];
            counter_slot(&grown, old.hash, old.bits)->count = old.count;
        }
        *c = grown;
        e = counter_slot(c, hash, bits);
    }
    if (e->count == UINT32_MAX) fail("counter overflow");
    ++e->count;
}

RcQueue rc_queue(U window, U reserve) {
    if (window == UINT32_MAX) fail("queue window too large");
    RcQueue q = {0};
    q.slots = window + 1;
    q.cap = reserve ? reserve : 8;
    q.heads = alloc((size_t)q.slots * sizeof(U));
    q.nodes = alloc((size_t)q.cap * sizeof(RcLink));
    return q;
}

void rc_push(RcQueue *q, U priority, U value) {
    if (priority < q->now || priority - q->now >= q->slots)
        fail("priority outside queue window");
    if (q->len == q->cap) {
        if (q->cap > UINT32_MAX / 2) fail("queue too large");
        q->cap *= 2;
        RcLink *nodes = alloc((size_t)q->cap * sizeof *nodes);
        memcpy(nodes, q->nodes, (size_t)q->len * sizeof *nodes);
        q->nodes = nodes;
    }
    /* Node numbers are one-based so the zeroed heads start empty. */
    U id = q->spare;
    if (id) q->spare = q->nodes[id - 1].next;
    else id = q->len + 1;
    U *head = &q->heads[priority % q->slots];
    q->nodes[id - 1] = (RcLink){value, *head};
    *head = id;
    ++q->len;
}

U rc_take(RcQueue *q) {
    if (!q->len) fail("empty priority queue");
    U slot = q->now % q->slots;
    while (!q->heads[slot]) {
        ++q->now;
        if (++slot == q->slots) slot = 0;
    }
    U id = q->heads[slot];
    RcLink *node = q->nodes + id - 1;
    q->heads[slot] = node->next;
    node->next = q->spare;
    q->spare = id;
    --q->len;
    return node->value;
}
