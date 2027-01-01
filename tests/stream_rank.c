#include "stream_rank.h"
#include <inttypes.h>
#include <stdio.h>
#include <string.h>

typedef uint32_t U;
static U cases, active;

static void check(const U *input, U n, uint64_t width, int expected) {
    U *keys = n ? malloc((size_t)n * sizeof *keys) : NULL;
    U *ids = n ? malloc((size_t)n * sizeof *ids) : NULL;
    uint8_t *seen = n ? malloc(n) : NULL;
    if (n && (!keys || !ids || !seen)) exit(2);
    for (U rev = 0; rev < 2; ++rev) {
        RcRank r = rc_rank_begin(keys, n, width);
        for (U i = 0; i < n; ++i) rc_rank_put(&r, input[i]);
        int actual = rc_rank_finish(&r, ids, rev);
        if ((expected >= 0 && actual != expected) || r.bins ||
            (n && memcmp(keys, input, (size_t)n * sizeof *keys))) {
            fprintf(stderr, "case %u n=%u width=%" PRIu64 " rev=%u path=%d, want=%d\n",
                    cases, n, width, rev, actual, expected);
            exit(1);
        }
        if (n) memset(seen, 0, n);
        for (U i = 0; i < n; ++i) {
            U t = ids[i], p = i ? ids[i - 1] : t;
            if (t >= n || seen[t] || input[p] > input[t] ||
                (i && input[p] == input[t] && (rev ? p <= t : p >= t))) {
                fprintf(stderr, "case %u n=%u rev=%u incorrect permutation at %u\n",
                        cases,n,rev,i);
                exit(1);
            }
            seen[t] = 1;
        }
        ++cases;
        active += (U)actual;
    }
    free(keys); free(ids); free(seen);
}

static U sample(void) {
    static U x = 0x74371u;
    x ^= x << 13; x ^= x >> 17; x ^= x << 5;
    return x;
}

int main(void) {
    check(NULL, 0, 0, 0);
    U input[1024];
    for (U i = 0; i < 1024; ++i) input[i] = i % 17;
    const U lengths[] = {1, 31, 32, 33, 255, 256, 257, 1024};
    for (size_t j = 0; j < sizeof lengths / sizeof *lengths; ++j)
        check(input, lengths[j], 17, lengths[j] >= 256);
    check(input, 1024, 0, 0);
    check(input, 1024, 1, 0);
    check(input, 1024, 16, 0);
    check(input, 1024, 1024, 1);
    check(input, 1024, 1025, 0);
    check(input, 1024, (UINT64_C(1) << 32) + 17, 0);
    const U bad[] = {0, 1, 30, 31, 32, 33, 512, 1023};
    for (size_t j = 0; j < sizeof bad / sizeof *bad; ++j) {
        U i = bad[j], original = input[i];
        input[i] = 17;
        check(input, 1024, 17, 0);
        input[i] = UINT32_MAX;
        check(input, 1024, 17, 0);
        input[i] = original;
    }
    for (U limit = 32; limit <= 1024; limit *= 32) {
        for (U i = 0; i < limit; ++i) input[i] = i/4;
        check(input, 1024, 256, 0);
        for (U i = 0; i < limit; ++i) input[i] = 255-i/4;
        check(input, 1024, 256, 0);
        for (U i = 0; i < limit; ++i) input[i] = 77;
        check(input, 1024, 256, 0);
    }
    U *wide = malloc(65537 * sizeof *wide);
    if (!wide) return 2;
    for (U i = 0; i < 65537; ++i) wide[i] = sample() & 65535;
    check(wide, 65537, 65536, 1);
    check(wide, 65537, 65537, 0);
    free(wide);

    for (U i = 0; i < 128; ++i) {
        U n = 1 + sample()%1024, span = 2 + sample()%320;
        for (U j = 0; j < n; ++j) input[j] = sample()%span;
        check(input, n, span, -1);
        input[sample()%n] = UINT32_MAX;
        check(input, n, span, 0);
    }
    printf("stream rank: %u cases passed (%u fused, %u fallback)\n",
           cases, active, cases-active);
}
