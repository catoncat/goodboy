// White-box check of every link against a flat, oldest-first independent map.
// cc -std=c11 -O2 -Istdlib -Iruntime tests/lru42.c stdlib/core.c -o /tmp/lru42
#include "objects.c"

typedef struct { U key, value, written; } Row;
static U random_state = 0x3d1479bc;
static U rand_u32(void) {
    random_state ^= random_state << 13;
    random_state ^= random_state >> 17;
    random_state ^= random_state << 5;
    return random_state;
}
static unsigned long operations, traces;
static void must(bool ok, U line) {
    if (!ok) {
        fprintf(stderr, "LRU mismatch at test line %u after %lu operations in trace %lu\n",
                line, operations, traces);
        abort();
    }
}
#define CHECK(test) must((test), __LINE__)

static void verify(Lru *cache, const Row *rows, U size, B *seen) {
    U root = cache->root;
    LruSlot *slots = cache->slots;
    CHECK(cache->size == size);
    CHECK(!slots[0].older && !slots[0].newer);
    memset(seen, 0, root);
    U prev = root;
    for (U i = 0; i < size; ++i) {
        U at = rows[i].key + 1;
        CHECK(!seen[at] && slots[prev].newer == at && slots[at].older == prev);
        CHECK(slots[at].value == rows[i].value);
        CHECK(slots[at].written == rows[i].written);
        seen[at] = 1;
        prev = at;
    }
    CHECK(slots[prev].newer == root && slots[root].older == prev);
    for (U i = 1; i < root; ++i) if (!seen[i]) {
        CHECK(!slots[i].older && !slots[i].newer);
    }
}

static void trace(U cap, U keys, U ttl, U n, U pattern) {
    ++traces;
    Lru cache = lru_new(cap, keys, ttl);
    Row *rows = calloc(cap, sizeof *rows);
    B *seen = malloc(cache.root);
    CHECK(rows && seen);
    U size = 0, tick = UINT32_MAX - 13;
    verify(&cache, rows, size, seen);
    for (U i = 0; i < n; ++i) {
        U command = rand_u32() & 7;
        U key = rand_u32() % keys;
        if (pattern == 0) command = 4;
        if (pattern == 1 && size && i%4) key = rows[(i/4) % size].key;
        if (pattern == 2) key = (i/5) % keys;
        if (pattern == 3 && size) {
            if (i%4 == 0) key = rows[0].key;
            if (i%4 == 1) key = rows[size-1].key;
            if (i%4 == 2) key = rows[size/2].key;
        }
        if (pattern == 4) {
            // Alternate read/expiry, eviction via put, and fill of recently removed keys.
            key = (i / 3) % keys;
            command = i % 3;
        }
        tick += (i%29) ? rand_u32() % 5 : rand_u32();
        U value = i%17 ? rand_u32() : 0, fallback = i%7 ? rand_u32() : UINT32_MAX;
        U pos = 0;
        while (pos < size && rows[pos].key != key) ++pos;
        Row old = {0,0,0};
        bool found = pos < size;
        if (found) {
            old = rows[pos];
            --size;
            memmove(rows + pos, rows + pos + 1, (size - pos) * sizeof *rows);
        }
        bool hit = found && (ttl == 0 || tick - old.written < ttl);
        if (command == 0) {
            U actual = 0;
            CHECK(lru_get(&cache,key,tick,&actual) == hit);
            if (hit) CHECK(actual == old.value);
        } else if (command == 1) {
            lru_put(&cache,key,value,tick);
        } else {
            CHECK(lru_read_or_fill(&cache,key,value,tick,fallback) == (hit ? old.value : fallback));
        }
        if (command != 0 || hit) {
            if (size == cap) {
                --size;
                memmove(rows, rows + 1, size * sizeof *rows);
            }
            rows[size++] = hit && command != 1 ? old : (Row){key,value,tick};
        }
        ++operations;
        verify(&cache, rows, size, seen);
    }
    free(seen);
    free(rows);
    rc_reset();
}

int main(void) {
    static const U limits[] = {0,1,2,7,31,UINT32_MAX};
    for (U cap = 1; cap <= 10; ++cap)
        for (U n = 0; n < 4; ++n)
            for (U ttl = 0; ttl < sizeof limits/sizeof *limits; ++ttl)
                for (U p = 0; p < 6; ++p)
                    trace(cap, n ? cap+n-1 : cap/2+1, limits[ttl], 513, p);
    for (U i = 0; i < 75; ++i) {
        U cap = 13 + rand_u32()%170, keys = 1 + rand_u32()%(cap*3);
        trace(cap, keys, i%2 ? cap : 0, 1201, i%6);
    }
    trace(1000, 2000, 0, 9000, 0);
    trace(1000, 2000, 1000, 9000, 0);
    printf("%lu operations, %lu traces, all active and absent links matched\n",operations,traces);
    return 0;
}
