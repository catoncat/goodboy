#include "goodboy.h"

/* Indices 1..keys are entries. Zero means absent. The sentinel links
   oldest to newest, so removing the first or last needs no branches. */
struct LruSlot { U older, newer, value, written; };

Lru lru_new(U capacity, U keys, U ttl) {
    if (!capacity || keys == UINT32_MAX) fail("invalid cache size");
    U root = keys + 1;
    LruSlot *slots = alloc(((size_t)root + 1) * sizeof *slots);
    slots[root].older = slots[root].newer = root;
    return (Lru){slots, root, capacity, 0, ttl};
}

static LruSlot *lru_slot(Lru *cache, U key) {
    if (key >= cache->root - 1) fail("cache key out of bounds");
    return &cache->slots[key + 1];
}

static void lru_remove(Lru *cache, LruSlot *slot) {
    cache->slots[slot->older].newer = slot->newer;
    cache->slots[slot->newer].older = slot->older;
    slot->newer = 0;
    --cache->size;
}

static void lru_append(Lru *cache, U index) {
    LruSlot *slots = cache->slots, *root = &slots[cache->root];
    slots[index].older = root->older;
    slots[index].newer = cache->root;
    slots[root->older].newer = index;
    root->older = index;
    ++cache->size;
}

bool lru_get(Lru *cache, U key, U tick, U *out) {
    LruSlot *slot = lru_slot(cache, key);
    if (!slot->newer) return false;
    lru_remove(cache, slot);
    if (cache->ttl && tick - slot->written >= cache->ttl) return false;
    lru_append(cache, key + 1);
    *out = slot->value;
    return true;
}

void lru_put(Lru *cache, U key, U value, U tick) {
    LruSlot *slot = lru_slot(cache, key);
    if (slot->newer) lru_remove(cache, slot);
    else if (cache->size == cache->capacity)
        lru_remove(cache, &cache->slots[cache->slots[cache->root].newer]);
    slot->value = value;
    slot->written = tick;
    lru_append(cache, key + 1);
}

U lru_read_or_fill(Lru *cache, U key, U value, U tick, U on_miss) {
    LruSlot *slot = lru_slot(cache, key);
    U present = slot->newer != 0;
    U hit = present & ((!cache->ttl) | (tick - slot->written < cache->ttl));
    U prior = slot->value;
    if (slot->newer != cache->root) {
        U victim = cache->size == cache->capacity ? cache->slots[cache->root].newer : 0;
        victim = present ? key + 1 : victim;
        // The unused zero slot links to itself. Removing it touches no
        // entry and the extra increment offsets lru_remove's decrement.
        cache->size += !victim;
        lru_remove(cache, &cache->slots[victim]);
        lru_append(cache, key + 1);
    }
    slot->value = hit ? prior : value;
    slot->written = hit ? slot->written : tick;
    return hit ? prior : on_miss;
}
