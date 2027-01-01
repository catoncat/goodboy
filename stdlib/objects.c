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
    // A later fill can unlink any absent key by touching only slot zero.
    slot->older = slot->newer = 0;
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
    LruSlot *slots = cache->slots;
    U root = cache->root;
    if (slot->newer == root) {
        // Already newest. An expired value is still replaced below.
    } else if (cache->size == cache->capacity && cache->capacity > 1) {
        // Read the eviction candidate in parallel with the requested key.
        // The old tail survives either move. With one slot this is false.
        U tail = slots[root].older;
        U head = slots[root].newer;
        U next_first = slots[head].newer;
        U pickup = !present | (key + 1 == head);
        U left = slot->older;
        U right = slot->newer;
        // Detach a present key. Both links are zero on a miss.
        slots[left].newer = right;
        slots[right].older = left;
        // On a miss, retire the oldest key and promote its successor.
        // On a hit, redirect both writes to scratch slot zero.
        slots[head & -(U)!present].older = slots[head & -(U)!present].newer = 0;
        slots[root].newer = pickup ? next_first : head;
        slots[next_first & -(U)!present].older = root;
        slots[0].older = slots[0].newer = 0;
        slot->older = tail;
        slot->newer = root;
        slots[tail].newer = key + 1;
        slots[root].older = key + 1;
    } else {
        if (present) lru_remove(cache, slot);
        else if (cache->size == cache->capacity) lru_remove(cache, slots + slots[root].newer);
        lru_append(cache, key + 1);
    }
    slot->value = hit ? prior : value;
    slot->written = hit ? slot->written : tick;
    return hit ? prior : on_miss;
}
