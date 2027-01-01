#ifndef GOODBOY_OBJECTS_H
#define GOODBOY_OBJECTS_H

/* LRU map for dense integer keys in [0, keys). A nonzero TTL measures
   elapsed ticks since the last write, independent of reads. */
typedef struct LruSlot LruSlot;
typedef struct {
    LruSlot *slots;
    U root, capacity, size, ttl;
} Lru;

Lru lru_new(U capacity, U keys, U ttl);
bool lru_get(Lru *cache, U key, U tick, U *out);
void lru_put(Lru *cache, U key, U value, U tick);

/* Move a live key to the newest position and return its stored value.
   If absent or expired, store value at tick and return on_miss. */
U lru_read_or_fill(Lru *cache, U key, U value, U tick, U on_miss);

#endif
