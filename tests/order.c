#include "../runtime/order.h"

#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>

typedef struct {
    uint32_t key, tie;
} Entry;

static int compare(const void *a, const void *b) {
    const Entry *x = a, *y = b;
    if (x->key != y->key) return x->key < y->key ? -1 : 1;
    return (x->tie > y->tie) - (x->tie < y->tie);
}

static unsigned cases;

static void check(const uint32_t *keys, uint32_t n) {
    Entry *reference = malloc(n * sizeof *reference);
    uint32_t *ids = malloc(n * sizeof *ids);
    if (n && (!reference || !ids)) exit(EXIT_FAILURE);
    for (uint32_t rev = 0; rev <= 1; ++rev) {
        for (uint32_t i = 0; i < n; ++i)
            reference[i] = (Entry){keys[i], rev ? ~i : i};
        if (n) qsort(reference, n, sizeof *reference, compare);
        for (uint32_t policy = RC_ORDER_AUTO; policy <= RC_ORDER_RUNS; ++policy) {
            for (uint32_t i = 0; i < n; ++i) ids[i] = UINT32_MAX;
            rc_order(keys, n, n ? ids : NULL, rev, policy);
            for (uint32_t i = 0; i < n; ++i) {
                uint32_t want = rev ? ~reference[i].tie : reference[i].tie;
                if (ids[i] != want || keys[want] != reference[i].key) {
                    fprintf(stderr, "case %u n=%" PRIu32 " reverse=%" PRIu32
                            " policy=%" PRIu32 " at %" PRIu32 ": got %" PRIu32
                            ", want %" PRIu32 "\n", cases, n, rev, policy, i, ids[i], want);
                    exit(EXIT_FAILURE);
                }
            }
            ++cases;
        }
    }
    free(reference);
    free(ids);
}

static uint32_t next(uint32_t *state) {
    *state ^= *state << 13;
    *state ^= *state >> 17;
    *state ^= *state << 5;
    return *state;
}

int main(void) {
    check(NULL, 0);
    check((uint32_t[]){UINT32_MAX}, 1);
    check((uint32_t[]){7, 7, 7, 7}, 4);
    check((uint32_t[]){UINT32_MAX, 0, 1, UINT32_MAX, 0, 1u << 31}, 6);
    /* Low and high alone do not reveal every byte that can vary. */
    check((uint32_t[]){0x10000, 0x30000, 0x20100, 0x20001, 0x20000}, 5);
    check((uint32_t[]){0x1010001, 0x1010000, 0x10001, 0x10000}, 4);

    check((uint32_t[]){0, 0, 1, 1, 1, UINT32_MAX}, 6);
    check((uint32_t[]){1, 2, 3, 4, 4, 3}, 6);
    uint32_t state = 17;
    const uint32_t lengths[] = {2, 3, 7, 31, 256, 257, 1023, 4097, 32769, 65537};
    const uint32_t spans[] = {2, 255, 256, 257, 1024, 65536, 65537, 262144, 262145};
    for (size_t i = 0; i < sizeof lengths / sizeof *lengths; ++i) {
        uint32_t n = lengths[i];
        uint32_t *keys = malloc(n * sizeof *keys);
        if (!keys) return EXIT_FAILURE;
        for (uint32_t k = 0; k < n; ++k) keys[k] = next(&state);
        check(keys, n);
        for (uint32_t k = 0; k < n; ++k) keys[k] = (n - k) / 3;
        check(keys, n);
        for (uint32_t k = 0; k < n; ++k) keys[k] = UINT32_MAX - (n - 1 - k) / 7;
        check(keys, n);
        for (size_t j = 0; j < sizeof spans / sizeof *spans; ++j) {
            uint32_t span = spans[j];
            for (uint32_t k = 0; k < n; ++k)
                keys[k] = UINT32_MAX - next(&state) % span;
            keys[0] = UINT32_MAX;
            keys[1] = UINT32_MAX - (span - 1);
            check(keys, n);
        }
        free(keys);
    }
    printf("order: %u cases passed\n", cases);
    return 0;
}
