// Research probe only. Compare a fully materialized stable ordering with
// an algebraic reduction. The latter does not materialize sorted records.
#define _POSIX_C_SOURCE 200809L
#include "../runtime/order.h"
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>

typedef struct { uint32_t mul, add; } Step;
typedef struct { uint32_t key; Step op; } Record;
typedef struct { uint32_t n, domain, seed, initial, reverse, variant; } Input;

// Apply a first, b second, in arithmetic modulo 2^32.
static Step then(Step a, Step b) {
    return (Step){a.mul * b.mul, a.add * b.mul + b.add};
}

static Record next(const Input *in, uint32_t i, uint32_t *state) {
    if (!in->variant) {
        *state = *state * 1664525u + 1013904223u;
        uint32_t k = *state >> 20;
        return (Record){k, {31, k ^ i}};
    }
    // Transfer case: different distribution, per-record multiplier (including
    // zero), different payload and a nonzero initial accumulator.
    uint32_t x = *state;
    x ^= x << 13; x ^= x >> 17; x ^= x << 5;
    *state = x;
    return (Record){x % in->domain, {(x >> 10) & 63u, x + i}};
}

static uint32_t materialize(Input in) {
    uint32_t *keys = malloc(sizeof *keys * in.n), *ids = malloc(sizeof *ids * in.n);
    Step *ops = in.variant ? malloc(sizeof *ops * in.n) : NULL;
    if (in.n && (!keys || !ids || (in.variant && !ops))) exit(1);
    uint32_t state = in.seed, result = in.initial;
    for (uint32_t i = 0; i < in.n; ++i) {
        Record r = next(&in, i, &state);
        keys[i] = r.key;
        if (ops) ops[i] = r.op;
    }
    rc_order(keys, in.n, ids, in.reverse, RC_ORDER_AUTO);
    for (uint32_t i = 0; i < in.n; ++i) {
        uint32_t j = ids[i];
        Step t = ops ? ops[j] : (Step){31, keys[j] ^ j};
        result = result * t.mul + t.add;
    }
    free(keys); free(ids); free(ops);
    return result;
}

static uint32_t compose(Input in) {
    Step *buckets = malloc(sizeof *buckets * in.domain);
    if (!buckets) exit(1);
    for (uint32_t k = 0; k < in.domain; ++k) buckets[k] = (Step){1, 0};
    uint32_t state = in.seed, result = in.initial;
    for (uint32_t i = 0; i < in.n; ++i) {
        Record r = next(&in, i, &state);
        Step *b = &buckets[r.key];
        *b = in.reverse ? then(r.op, *b) : then(*b, r.op);
    }
    for (uint32_t k = 0; k < in.domain; ++k)
        result = result * buckets[k].mul + buckets[k].add;
    free(buckets);
    return result;
}

static double us(void) {
    struct timespec t;
    if (clock_gettime(CLOCK_MONOTONIC, &t)) exit(1);
    return t.tv_sec * 1e6 + t.tv_nsec / 1e3;
}

static void run(Input in) {
    uint32_t answers[4];
    double times[4];
    for (int i = 0; i < 4; ++i) {
        double start = us();
        answers[i] = (i == 0 || i == 3) ? materialize(in) : compose(in);
        times[i] = us() - start;
        if (answers[i] != answers[0]) {
            fprintf(stderr, "mismatch at seed %" PRIu32 "\n", in.seed);
            exit(1);
        }
    }
    printf("%u,%u,%u,%u,%u,%08x,%.3f,%.3f\n", in.variant, in.n, in.domain,
           in.reverse, in.seed, answers[0], (times[0]+times[3])/2, (times[1]+times[2])/2);
}

int main(void) {
    puts("variant,n,domain,reverse,seed,answer,order_us,compose_us");
    for (uint32_t rev = 0; rev <= 1; ++rev) {
        for (uint32_t i = 0; i < 24; ++i) {
            run((Input){100000,4096,2774813107u + i*7919,0,rev,0});
            run((Input){37513,997,931u + i*17431,711,rev,1});
            // Negative control: hundreds of keys for every live record.
            run((Input){512,131071,621u + i*673,37,rev,1});
        }
    }
}
