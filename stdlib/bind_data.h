#ifndef GOODBOY_BIND_DATA_H
#define GOODBOY_BIND_DATA_H

// These handles own runtime storage and can be shared by value. An untouched
// array element is a null handle and must be diagnosed before dereferencing.
typedef RcCounter *GbShortCounts;
typedef RcQueue *GbWindowQueue;
typedef Lru *GbLru;

GbShortCounts gb_short_counts(U reserve);
void gb_count_add(GbShortCounts table, GbStr key);
GbArray gb_count_lexical(GbShortCounts table);
GbWindowQueue gb_window_queue(U window, U reserve);
GbLru gb_lru(U capacity, U keys, U ttl);

static inline U gb_count_size(GbShortCounts t) {
    if (!t) fail("uninitialized ShortCounts");
    return t->len;
}
static inline U gb_count_at(GbShortCounts t, U index) {
    rc_index(index, gb_count_size(t));
    return t->entries[index].count;
}
static inline U gb_count_hash(GbShortCounts t, U index) {
    rc_index(index, gb_count_size(t));
    return t->entries[index].hash;
}
static inline GbStr gb_count_key(GbShortCounts t, U index) {
    rc_index(index, gb_count_size(t));
    const char *s = t->entries[index].key;
    return (GbStr){s, strlen(s)};
}

static inline GbWindowQueue gb_checked_queue(GbWindowQueue q) {
    if (!q) fail("uninitialized WindowQueue");
    return q;
}
static inline void gb_queue_push(GbWindowQueue q, U priority, U value) {
    rc_push(gb_checked_queue(q), priority, value);
}
static inline U gb_queue_take(GbWindowQueue q) { return rc_take(gb_checked_queue(q)); }
static inline U gb_queue_priority(GbWindowQueue q) { return gb_checked_queue(q)->now; }
static inline U gb_queue_size(GbWindowQueue q) { return gb_checked_queue(q)->len; }

static inline U gb_lru_fill(GbLru cache, U key, U value, U tick, U on_miss) {
    if (!cache) fail("uninitialized LruCache");
    return lru_read_or_fill(cache, key, value, tick, on_miss);
}
static inline void gb_lru_put(GbLru cache, U key, U value, U tick) {
    if (!cache) fail("uninitialized LruCache");
    lru_put(cache, key, value, tick);
}
static inline U gb_lru_get(GbLru cache, U key, U tick, U fallback) {
    if (!cache) fail("uninitialized LruCache");
    U value;
    return lru_get(cache, key, tick, &value) ? value : fallback;
}

// Up to seven nonzero bytes in append order. The high byte holds the
// number of used bits, so even zero-initialized arrays have valid keys.
typedef uint64_t GbShortKey;
static inline GbShortKey gb_short_key(void) { return 0; }
static inline GbShortKey gb_key_append(GbShortKey key, U ch) {
    U shift = (U)(key >> 56);
    if (shift >= 56) fail("counter key too long");
    if (!ch || ch > 255) fail("invalid short key byte");
    return (key | ((uint64_t)ch << shift)) + (8ull << 56);
}
static inline void gb_count_insert(GbShortCounts t, GbShortKey key) {
    if (!t) fail("uninitialized ShortCounts");
    U used = (U)(key >> 56);
    Z bits = key & 0x00ffffffffffffffULL;
    U hash = 2166136261u;
    for (U i = 0; i < 56; i += 8) {
        U step = (hash ^ (B)(bits >> i)) * 16777619u;
        if (i < used) hash = step;
    }
#if defined(__BYTE_ORDER__) && __BYTE_ORDER__ == __ORDER_BIG_ENDIAN__
    bits = __builtin_bswap64(bits);
#endif
    rc_count_packed(t, bits, hash);
}
#endif
