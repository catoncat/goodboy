// Included after the LRU implementation by the local experiment.
U cache3_fused(Lru *cache, U key, U value, U tick, U on_miss) {
    LruSlot *slot = lru_slot(cache, key);
    if (slot->newer) {
        lru_remove(cache, slot);
        if (!cache->ttl || tick - slot->written < cache->ttl) {
            lru_append(cache, key + 1);
            return slot->value;
        }
    } else if (cache->size == cache->capacity) {
        lru_remove(cache, &cache->slots[cache->slots[cache->root].newer]);
    }
    slot->value = value;
    slot->written = tick;
    lru_append(cache, key + 1);
    return on_miss;
}

U lru_read_or_fill(Lru *cache, U key, U value, U tick, U on_miss) {
    LruSlot *slot = lru_slot(cache, key);
    U present = slot->newer != 0;
    U hit = present & ((!cache->ttl) | (tick - slot->written < cache->ttl));
    U prior = slot->value;
    if (cache->size == cache->capacity || present) {
        U victim = present ? key + 1 : cache->slots[cache->root].newer;
        lru_remove(cache, &cache->slots[victim]);
    }
    slot->value = hit ? prior : value;
    slot->written = hit ? slot->written : tick;
    lru_append(cache, key + 1);
    return hit ? prior : on_miss;
}

U cache3_zero(Lru *cache, U key, U value, U tick, U on_miss) {
    LruSlot *slot = lru_slot(cache, key);
    U present = slot->newer != 0;
    U hit = present & ((!cache->ttl) | (tick - slot->written < cache->ttl));
    U prior = slot->value;
    U victim = cache->size == cache->capacity ? cache->slots[cache->root].newer : 0;
    victim = present ? key + 1 : victim;
    LruSlot *s = &cache->slots[victim];
    cache->slots[s->older].newer = s->newer;
    cache->slots[s->newer].older = s->older;
    s->newer = 0;
    cache->size -= victim != 0;
    slot->value = hit ? prior : value;
    slot->written = hit ? slot->written : tick;
    lru_append(cache, key + 1);
    return hit ? prior : on_miss;
}

U cache3_recent(Lru *cache, U key, U value, U tick, U on_miss) {
    LruSlot *slot = lru_slot(cache, key);
    U present = slot->newer != 0;
    U hit = present & ((!cache->ttl) | (tick - slot->written < cache->ttl));
    U prior = slot->value;
    if (slot->newer != cache->root) {
        U victim = cache->size == cache->capacity ? cache->slots[cache->root].newer : 0;
        victim = present ? key + 1 : victim;
        cache->size += !victim;
        lru_remove(cache, &cache->slots[victim]);
        lru_append(cache, key + 1);
    }
    slot->value = hit ? prior : value;
    slot->written = hit ? slot->written : tick;
    return hit ? prior : on_miss;
}

U cache3_tail(Lru *cache, U key, U value, U tick, U on_miss) {
    LruSlot *slot = lru_slot(cache, key);
    LruSlot *slots = cache->slots, *root = &slots[cache->root];
    U present = slot->newer != 0;
    U hit = present & ((!cache->ttl) | (tick - slot->written < cache->ttl));
    U prior = slot->value;
    if (slot->newer != cache->root) {
        U victim = cache->size == cache->capacity ? root->newer : 0;
        victim = present ? key + 1 : victim;
        LruSlot *v = &slots[victim];
        U tail = v->newer == cache->root ? v->older : root->older;
        slots[v->older].newer = v->newer;
        slots[v->newer].older = v->older;
        v->newer = 0;
        cache->size += !victim;
        slot->older = tail;
        slot->newer = cache->root;
        slots[tail].newer = key + 1;
        root->older = key + 1;
    }
    slot->value = hit ? prior : value;
    slot->written = hit ? slot->written : tick;
    return hit ? prior : on_miss;
}
