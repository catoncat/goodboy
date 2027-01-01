// Pair the policies on identical inputs, excluding input generation and validation.
// stdout is CSV so a failed hypothesis can be revisited without rerunning it.
#define _POSIX_C_SOURCE 200809L
#include "../runtime/order.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

static double micros(void) {
    struct timespec t;
    if (clock_gettime(CLOCK_MONOTONIC, &t)) exit(1);
    return 1e6 * t.tv_sec + t.tv_nsec / 1e3;
}

static void probe(uint32_t n, uint32_t span, unsigned grouped) {
    uint32_t *keys = malloc(4 * (size_t)n), *out = malloc(4 * (size_t)n);
    uint32_t *ref = malloc(4 * (size_t)n);
    if (!keys || !out || !ref) exit(1);
    // Same span and population, with the same multiset for both layouts.
    for (unsigned rep = 0; rep <= 9; rep++) {
        for (uint32_t i = 0; i < n; ++i)
            keys[i] = (uint64_t)i * (span - 1) / (n - 1);
        if (!grouped) {
            uint32_t x = 924631u + rep;
            for (uint32_t i = n - 1; i; --i) {
                x ^= x << 13; x ^= x >> 17; x ^= x << 5;
                uint32_t j = x % (i + 1);
                uint32_t tmp = keys[j]; keys[j] = keys[i]; keys[i] = tmp;
            }
        }
        rc_order(keys, n, ref, 0, RC_ORDER_RADIX);
        double us[4] = {0};
        const unsigned seq[] = {0, 1, 2, 3, 3, 2, 1, 0};
        unsigned batch = 1 + 20000 / n;
        for (unsigned k = 0; k < 8; ++k) {
            unsigned p = (seq[k] + rep) % 4;
            double start = micros();
            for (unsigned j = 0; j < batch; ++j) rc_order(keys, n, out, 0, p);
            us[p] += (micros() - start) / (2 * batch);
            if (memcmp(out, ref, 4 * (size_t)n)) {
                fputs("policy disagreement\n", stderr);
                exit(1);
            }
        }
        if (rep) printf("%u,%u,%s,%u,%.4f,%.4f,%.4f,%.4f\n", n, span,
                        grouped ? "sorted" : "shuffled", rep, us[0], us[1], us[2], us[3]);
    }
    free(keys); free(ref); free(out);
}

// A single row compares every implementation on the same keys, rotating the
// first algorithm and then reversing order. A pass in each tie direction is
// mandatory. generation, validation and output are outside timed regions.
static uint32_t draw(uint32_t *x) {
    *x ^= *x << 13;
    *x ^= *x >> 17;
    *x ^= *x << 5;
    return *x;
}

static void check_order(const uint32_t *keys, uint32_t n, const uint32_t *ids,
                        unsigned reverse, unsigned char *seen) {
    memset(seen, 0, n);
    for (uint32_t i = 0; i < n; ++i) {
        uint32_t id = ids[i], before = i ? ids[i - 1] : id;
        if (id >= n || seen[id] || keys[before] > keys[id] ||
            (i && keys[before] == keys[id] && (reverse ? id > before : id < before))) {
            fprintf(stderr, "invalid ordering at %u of %u\n", i, n);
            exit(1);
        }
        seen[id] = 1;
    }
}

static int learn(void) {
    uint32_t n, span, levels, layout, seed, reps;
    puts("n,span,levels,layout,seed,rep,width,monotone,auto,legacy,radix,count,insert,wide,runs");
    while (scanf("%u%u%u%u%u%u", &n, &span, &levels, &layout, &seed, &reps) == 6) {
        if (n < 2 || levels < 2 || !span || levels > n || !reps || layout > 5) return 2;
        uint32_t *a = malloc(sizeof *a * n), *out = malloc(sizeof *out * n);
        unsigned char *seen = malloc(n);
        if (!a || !out || !seen) return 1;
        uint32_t x = seed;
        for (uint32_t i = 0; i < n; ++i) {
            uint32_t rank = (uint64_t)i * levels / n;
            uint32_t key = (uint64_t)rank * (span - 1) / (levels - 1);
            if (layout == 5) key = (x = x * 1664525u + 1013904223u) >> 20;
            a[layout == 2 ? n - 1 - i : i] = key;
        }
        if (layout == 0 || layout == 3) {
            uint32_t count = layout == 0 ? n - 1 : n / 64 + 1;
            for (uint32_t i = n - 1; count; --count, --i) {
                uint32_t j = draw(&x) % (i + 1), k = layout == 0 ? i : draw(&x) % n;
                uint32_t tmp = a[j]; a[j] = a[k]; a[k] = tmp;
            }
        }
        if (layout == 4) { // Unseen layout: reverse the order of two sorted runs.
            uint32_t cut = n / 2;
            memcpy(out, a + cut, (n - cut) * sizeof *a);
            memcpy(out + n - cut, a, cut * sizeof *a);
            memcpy(a, out, n * sizeof *a);
        }
        uint32_t lo = a[0], hi = a[0], up = 1, down = 1;
        for (uint32_t i = 1; i < n; ++i) {
            if (a[i] < lo) lo = a[i];
            if (a[i] > hi) hi = a[i];
            up &= a[i] >= a[i - 1]; down &= a[i] <= a[i - 1];
        }
        const uint32_t choices[] = {RC_ORDER_AUTO, RC_ORDER_LEGACY, RC_ORDER_RADIX, RC_ORDER_COUNT,
                                    RC_ORDER_INSERT, RC_ORDER_WIDE, RC_ORDER_RUNS};
        enum { count = sizeof choices / sizeof *choices };
        unsigned batch = 1 + 2048 / n;
        for (uint32_t r = 0; r <= reps; ++r) {
            double us[count] = {0};
            for (unsigned k = 0; k < 2 * count; ++k) {
                unsigned rev = k >= count, slot = rev ? 2 * count - 1 - k : k;
                unsigned p = (slot + r + seed) % count;
                double start = micros();
                for (unsigned b = 0; b < batch; ++b) rc_order(a, n, out, rev, choices[p]);
                us[p] += (micros() - start) / (2 * batch);
                check_order(a, n, out, rev, seen);
            }
            if (r) {
                printf("%u,%u,%u,%u,%u,%u,%u,%u", n, span, levels, layout, seed, r, hi - lo + 1, up || down);
                for (unsigned p = 0; p < count; ++p) printf(",%.6f", us[p]);
                putchar('\n');
            }
        }
        free(a); free(out); free(seen);
    }
    return ferror(stdin);
}

int main(int argc, char **argv) {
    if (argc == 2 && !strcmp(argv[1], "--learn")) return learn();
    if (argc != 1) return 2;
    puts("n,span,layout,rep,auto_us,radix_us,count_us,range_us");
    const uint32_t sizes[] = {1024, 8192, 37513, 100000};
    const uint32_t spans[] = {256, 4096, 13007, 16384, 65536, 262144};
    for (size_t i = 0; i < sizeof sizes / sizeof *sizes; ++i)
        for (size_t j = 0; j < sizeof spans / sizeof *spans; ++j)
            if (spans[j] <= 8 * sizes[i])
                for (unsigned k = 0; k < 2; ++k) probe(sizes[i], spans[j], k);
}
