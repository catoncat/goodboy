/* cc -std=c11 -O2 -Wall -Wextra -Werror tools/mag42/check.c -o /tmp/gb-cycle */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

static int inject_failure;
static void *checked_malloc(size_t size) {
    return inject_failure ? NULL : malloc(size);
}
#define malloc checked_malloc
#include "cycle.h"
#undef malloc

typedef struct { uint32_t key, tie; } Row;
static int compare(const void *a, const void *b) {
    const Row *x = a, *y = b;
    if (x->key != y->key) return x->key < y->key ? -1 : 1;
    return (x->tie > y->tie) - (x->tie < y->tie);
}

static unsigned accepted, rejected;
static void check(uint32_t n, uint32_t x, uint32_t a, uint32_t b, uint32_t shift,
                  int expected) {
    size_t count = (size_t)n + 1;
    uint32_t *keys = malloc(count * sizeof *keys), *ids = malloc(count * sizeof *ids);
    Row *rows = malloc(count * sizeof *rows);
    if (!keys || !ids || !rows) abort();
    for (unsigned rev = 0; rev <= 1; ++rev) {
        uint32_t end = 42, y = x;
        for (size_t i = 0; i < count; ++i) keys[i] = ids[i] = 42;
        int ok = gb_cycle_rank(keys, ids, n, rev, x, a, b, shift, &end);
        if (ok != expected || keys[n] != 42 || ids[n] != 42) goto bad;
        if (!ok) {
            if (end != 42) goto bad;
            for (uint32_t i = 0; i < n; ++i)
                if (keys[i] != 42 || ids[i] != 42) goto bad;
            ++rejected;
            continue;
        }
        for (uint32_t i = 0; i < n; ++i) {
            y = y * a + b;
            rows[i] = (Row){ y >> shift, rev ? ~i : i };
            if (keys[i] != rows[i].key) goto bad;
        }
        if (end != y) goto bad;
        qsort(rows, n, sizeof *rows, compare);
        for (uint32_t i = 0; i < n; ++i)
            if (ids[i] != (rev ? ~rows[i].tie : rows[i].tie)) goto bad;
        ++accepted;
        continue;
bad:
        fprintf(stderr, "mismatch n=%u x=%u a=%u b=%u shift=%u rev=%u expected=%d\n",
                n, x, a, b, shift, rev, expected);
        exit(1);
    }
    free(rows);
    free(ids);
    free(keys);
}

int main(void) {
    const uint32_t b = UINT32_C(3) << 28;
    check(0, 1, 1, b, 28, 0);
    check(15, 1, 1, b, 28, 0);
    check(16, 1, 2, b, 28, 0);
    check(16, 1, 1, 0, 28, 0);
    check(16, 1, 1, b, 0, 0);
    check(16, 1, 1, b, 32, 0);
    check(16, 1, 1, b + 1, 28, 0);
    check(131072, 1, 1, 1u << 15, 15, 0);
    inject_failure = 1;
    check(16, 1, 1, b, 28, 0);
    inject_failure = 0;
    check(65536, UINT32_MAX, 1, 0xffff0000u, 16, 1);
    check(131073, 0x12345678u, 1, 0xfff10000u, 1, 1);
    check(65537, 0x76543210u, 1, 1u << 31, 31, 1);
    uint32_t seed = 0x4d615831u;
    for (unsigned shift = 1; shift <= 31; ++shift)
        for (unsigned bits = 1; bits <= 9 && bits + shift <= 32; ++bits) {
            seed = seed * 1664525u + 1013904223u;
            uint32_t period = 1u << bits, step = (seed | 1u) << (32 - bits);
            check(period - 1, seed, 1, step, shift, 0);
            check(period, seed, 1, step, shift, 1);
            check(4 * period - 1, ~seed, 1, step, shift, 1);
            check(7 * period + 1, seed, 1, step, shift, 1);
        }
    printf("PASS cycle rank: %u accepted, %u fallback including allocation failure\n",
           accepted, rejected);
    puts("Checked generated keys, stable ids in both directions, final state and untouched fallback outputs.");
    return 0;
}
