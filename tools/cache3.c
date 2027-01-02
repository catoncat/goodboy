#define _POSIX_C_SOURCE 200809L
#include "goodboy.h"

U cache3_fused(Lru *, U, U, U, U);
U lru_read_or_fill(Lru *, U, U, U, U);
U cache3_zero(Lru *, U, U, U, U);
U cache3_recent(Lru *, U, U, U, U);
U cache3_tail(Lru *, U, U, U, U);
typedef struct { const char *name; U cap, keys, steps, ttl, dist; } Pattern;
typedef U (*Operation)(Lru *, U, U, U, U);
static double stamp(void) {
    struct timespec t;
    if (clock_gettime(CLOCK_MONOTONIC, &t)) abort();
    return t.tv_sec * 1e9 + t.tv_nsec;
}
static inline U original(Lru *cache, U key, U value, U tick, U fallback) {
    U out;
    if (lru_get(cache, key, tick, &out)) return out;
    lru_put(cache, key, value, tick);
    return fallback;
}
static inline U run(Pattern p, U seed, Operation op) {
    Lru cache = lru_new(p.cap, p.keys, p.ttl);
    U h = 0;
    for (U t = 0; t < p.steps; ++t) {
        seed = seed * 1664525u + 1013904223u;
        U k = (seed >> 8) % p.keys;
        if (p.dist == 1 && (seed & 255) < 230) k %= 16;
        if (p.dist == 2) k = t % p.keys;
        if (p.dist == 3) k = 1;
        if (p.dist == 4) k = ((t / 6) * 37) % p.keys;
        h = h * 31u + op(&cache, k, seed, t, 1);
    }
    rc_reset();
    return h;
}
static U choose(U impl, Pattern p, U seed) {
    switch (impl) {
        case 0: return run(p, seed, original);
#ifdef CACHE3_SECOND
        case 1: return run(p, seed, cache3_recent);
        case 2: return run(p, seed, cache3_tail);
#else
        case 1: return run(p, seed, cache3_fused);
        case 2: return run(p, seed, lru_read_or_fill);
#endif
        default: return run(p, seed, cache3_zero);
    }
}
int main(void) {
    const Pattern train[] = {
        {"uniform", 768, 1536, 100000, 0, 0},
        {"tiny", 37, 74, 100000, 0, 0},
        {"many", 15000, 30000, 100000, 0, 0},
        {"miss", 200, 4800, 100000, 0, 0},
        {"hit", 4000, 3072, 100000, 0, 0},
        {"ttl", 768, 1536, 100000, 768, 0},
        {"hot", 1200, 2400, 100000, 0, 1},
        {"cold", 1024, 2048, 800, 0, 0},
        {"cycle", 1024, 1500, 100000, 0, 2},
        {"repeat", 1024, 2048, 100000, 0, 3},
        {"runs", 1024, 2048, 100000, 0, 4}
    };
#ifdef CACHE3_SECOND
    puts("pattern,round,old_ns,recent_ns,tail_ns,zero_ns");
#else
    puts("pattern,round,old_ns,fused_ns,select_ns,zero_ns");
#endif
    for (U i = 0; i < sizeof train/sizeof *train; ++i) {
        Pattern p = train[i];
        U reps = 100000/p.steps;
        for (U r = 0; r < 12; ++r) {
            U seed=0xc038df1u ^ (i*17u+r), checks[4] = {0};
            double ns[4];
            for (U j = 0; j < 4; ++j) {
                U which = (r + j * ((r&4) ? 3 : 1)) & 3;
                double start = stamp();
                for (U k = 0; k < reps; ++k) checks[which] += choose(which,p,seed + k);
                ns[which] = (stamp()-start)/reps;
            }
            for (U j=1;j<4;++j) if (checks[j]!=checks[0]) abort();
            printf("%s,%u,%.0f,%.0f,%.0f,%.0f\n",p.name,r,ns[0],ns[1],ns[2],ns[3]);
        }
    }
}
