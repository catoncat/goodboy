// Benchmark-only dispatcher. Compile together with runtime/order.c.
#define _POSIX_C_SOURCE 200809L
#include "../runtime/order.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

static uint32_t draw(uint32_t *x) {
    *x ^= *x << 13; *x ^= *x >> 17; *x ^= *x << 5;
    return *x;
}

static void swap(uint32_t *a, uint32_t *b) {
    uint32_t t = *a; *a = *b; *b = t;
}

static void shuffle(uint32_t *a, uint32_t n, uint32_t *seed) {
    for (uint32_t i = n; i > 1; --i)
        swap(&a[i - 1], &a[draw(seed) % i]);
}

static void generate(uint32_t *a, uint32_t n, uint32_t span, uint32_t levels,
                     unsigned kind, unsigned block, uint32_t seed) {
    for (uint32_t i = 0; i < n; ++i) {
        uint32_t ix = i;
        if (kind == 4) { // Interleave several distant but sequential streams.
            uint32_t lane = i % block, extra = n % block;
            ix = lane * (n / block) + (lane < extra ? lane : extra) + i / block;
        }
        if (kind == 5) ix = i % 2 ? n - 1 - i / 2 : i / 2;
        uint32_t rank = (uint64_t)ix * levels / n;
        a[i] = (uint64_t)rank * (span - 1) / (levels - 1);
    }
    if (kind == 0 || kind == 6) shuffle(a, n, &seed);
    if (kind == 1) {
        for (uint32_t i = n - 1, left = n / 64 + 1; left; --i, --left) {
            uint32_t j = draw(&seed) % (i + 1), k = draw(&seed) % n;
            swap(&a[j], &a[k]);
        }
    }
    if (kind == 3) {
        for (uint32_t i = n / block; i > 1; --i) {
            uint32_t j = draw(&seed) % i;
            for (unsigned k = 0; k < block; ++k)
                swap(&a[(i - 1) * block + k], &a[j * block + k]);
        }
    }
    if (kind == 2 || kind == 6) {
        for (uint32_t i = 0; i < n; i += block) {
            uint32_t len = n - i < block ? n - i : block;
            if (kind == 2) shuffle(a + i, len, &seed);
            else { // Short sorted runs, but far apart in the counting table.
                for (uint32_t k = i + 1; k < i + len; ++k)
                    for (uint32_t j = k; j > i && a[j] < a[j - 1]; --j)
                        swap(&a[j], &a[j - 1]);
            }
        }
    }
}

// Four windows of 64 keys. A histogram page holds 1024 uint32_t counters.
// The page feature measures working-set size even when jumps alternate.
static unsigned sample(const uint32_t *a, uint32_t n, unsigned kind) {
    unsigned value = 0;
    for (unsigned w = 0; w < 4; ++w) {
        const uint32_t *p = a + (uint64_t)(n - 64) * (2*w + 1) / 8;
        if (kind == 2) {
            uint64_t bits[4] = {0};
            for (unsigned i = 0; i < 64; ++i) {
                unsigned page = (p[i] >> 10) & 255;
                bits[page >> 6] |= (uint64_t)1 << (page & 63);
            }
            for (unsigned j = 0; j < 4; ++j)
                for (uint64_t x = bits[j]; x; x &= x - 1) ++value;
        } else {
            for (unsigned i = 1; i < 64; ++i) {
                uint32_t x = p[i - 1], y = p[i];
                value += kind == 0 ? x > y : (x > y ? x - y : y - x) >= 1024;
            }
        }
    }
    return value;
}

#define C RC_ORDER_COUNT
#define W RC_ORDER_WIDE
#define D sample(a,n,0)
#define J sample(a,n,1)
#define P sample(a,n,2)
#ifndef DOWN
#define METHODS 3
#define DOWN C
#define JUMP C
#define PAGES C
#define PAIR C
#define FULL C
#define DROP C
#else
#define METHODS 9
#endif

static double micros(void) {
    struct timespec t;
    if (clock_gettime(CLOCK_MONOTONIC, &t)) exit(1);
    return 1e6 * t.tv_sec + t.tv_nsec / 1e3;
}

int main(void) {
    uint32_t n, width, levels, kind, block, seed, repeats;
    fputs("n,width,levels,kind,block,seed,rep,D,J,P,auto,count,wide", stdout);
    puts(METHODS == 3 ? "" : ",down,jump,pages,pair,full,drop");
    while (scanf("%u%u%u%u%u%u%u", &n, &width, &levels, &kind, &block, &seed, &repeats) == 7) {
        if (n < 64 || n > 1000000 || levels < 2 || levels > n || !block || block > n ||
            width > 262144 || width > 8*n || width < 2 || kind > 6 || !repeats) return 1;
        uint32_t *a = malloc(4*n), *ids = malloc(4*n);
        uint32_t *ref[2] = {malloc(4*n), malloc(4*n)};
        if (!a || !ids || !ref[0] || !ref[1]) return 1;
        generate(a,n,width,levels,kind,block,seed);
        for (unsigned t = 0; t < 2; ++t) rc_order(a,n,ref[t],t,RC_ORDER_RADIX);
        enum { methods = METHODS };
        for (unsigned rep = 0; rep <= repeats; ++rep) {
            double us[methods] = {0};
            for (unsigned step = 0; step < methods*2; ++step) {
                unsigned rev = step >= methods;
                unsigned method = ((rev ? 2*methods-1-step : step) + seed + rep) % methods;
                double t = micros();
                unsigned policy;
                switch (method) {
                    case 0: policy = RC_ORDER_AUTO; break;
                    case 1: policy = C; break;
                    case 2: policy = W; break;
                    case 3: policy = DOWN; break;
                    case 4: policy = JUMP; break;
                    case 5: policy = PAGES; break;
                    case 6: policy = PAIR; break;
                    case 7: policy = FULL; break;
                    default: policy = DROP;
                }
                rc_order(a,n,ids,rev,policy);
                us[method] += (micros() - t) / 2;
                if (memcmp(ids, ref[rev], 4*n)) return 2;
            }
            if (rep) {
                printf("%u,%u,%u,%u,%u,%u,%u,%u,%u,%u",n,width,levels,kind,block,seed,rep,D,J,P);
                for (unsigned i = 0; i < methods; ++i) printf(",%.3f",us[i]);
                putchar('\n');
            }
        }
        free(a); free(ids); free(ref[0]); free(ref[1]);
    }
    return 0;
}
