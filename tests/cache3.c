// Independent LRU oracle. A tiny array is kept in order from oldest to newest.
#include "goodboy.h"

typedef struct { U key, value, written; } Entry;
static U rng = 0x970ed117;
static U draw(void) {
    rng ^= rng << 13; rng ^= rng >> 17; rng ^= rng << 5;
    return rng;
}

static void check(U cap, U keys, U ttl, U stream) {
    Lru cache = lru_new(cap, keys, ttl);
    Entry entries[132];
    U size = 0, tick = UINT32_MAX - 23;
    for (U step = 0; step < 2000; ++step) {
        tick += draw() % 4;
        U key = draw() % keys;
        if (stream == 1) key = (step / 17) % keys;
        if (stream == 2 && step % 8) key = 0;
        if (stream == 3) key = (step * 5u) % keys;
        U command = draw() & 7, input = step % 13 ? draw() : 0, fallback = draw();
        U pos = 0;
        while (pos < size && entries[pos].key != key) ++pos;
        Entry old = {0,0,0};
        bool present = pos < size;
        if (present) {
            old = entries[pos];
            --size;
            memmove(entries+pos, entries+pos+1, (size-pos)*sizeof *entries);
        }
        bool hit = present && (!ttl || tick - old.written < ttl);
        if (command == 0) {
            U got = 0;
            bool ok = lru_get(&cache, key, tick, &got);
            if (ok != hit || (hit && got != old.value)) abort();
        } else if (command == 1) {
            lru_put(&cache, key, input, tick);
        } else {
            U got = lru_read_or_fill(&cache, key, input, tick, fallback);
            if (got != (hit ? old.value : fallback)) abort();
        }
        if (command != 0 || hit) {
            if (size == cap) {
                --size;
                memmove(entries, entries+1, size*sizeof *entries);
            }
            entries[size++] = (hit && command != 1) ? old : (Entry){key, input, tick};
        }
        if (size != cache.size) abort();
    }
    rc_reset();
}
int main(int argc, char **argv) {
    (void)argv;
    if (argc > 1) {
        Lru cache = lru_new(3, 4, 2);
        lru_read_or_fill(&cache, 4, 10, 1, 77);
        return 1;
    }
    static const U capacities[] = {1, 2, 3, 8, 17, 31, 64, 119};
    static const U lifetimes[] = {0, 1, 5, 13, 127, UINT32_MAX};
    U count = 0;
    for (U i = 0; i < sizeof capacities/sizeof *capacities; ++i)
        for (U t = 0; t < sizeof lifetimes/sizeof *lifetimes; ++t)
            for (U j = 0; j < 4; ++j) {
                U cap = capacities[i];
                check(cap, cap*2+3, lifetimes[t], j);
                check(cap, cap/2+1, lifetimes[t], j);
                count += 2;
            }
    printf("%u traces checked, %u operations\n", count, count*2000);
    return 0;
}
