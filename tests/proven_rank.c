#include "proven_rank.h"
#include <stdio.h>
#include <string.h>

typedef uint32_t U;
static U cases;

static void check(const U *input, U n, uint64_t width) {
    size_t bytes = (size_t)n * sizeof(U);
    U *keys = n ? malloc(bytes) : NULL, *ids = n ? malloc(bytes) : NULL;
    unsigned char *seen = n ? malloc(n) : NULL;
    if (n && (!keys || !ids || !seen)) exit(2);
    for (U rev = 0; rev < 2; ++rev) {
        U calls[5] = {0}, next = 0;
        RC_PROVEN_RANK_WITH((calls[0]++,keys), (calls[1]++,ids), (calls[2]++,n),
                            (calls[3]++,width), (calls[4]++,rev), i, key,
            U left = next++, right = i;
            if (left != right) exit(3);
            key = input[i];
        );
        for (U j = 0; j < 5; ++j) if (calls[j] != 1) exit(4);
        if (next != n || (n && memcmp(keys, input, bytes))) exit(5);
        if (n) memset(seen, 0, n);
        for (U j = 0; j < n; ++j) {
            U at = ids[j], prev = j ? ids[j-1] : at;
            if (at >= n || seen[at] || input[prev] > input[at] ||
                (j && input[prev] == input[at] && (rev ? prev <= at : prev >= at))) {
                fprintf(stderr,"incorrect permutation: n=%u reverse=%u at=%u\n",n,rev,j);
                exit(6);
            }
            seen[at] = 1;
        }
        ++cases;
    }
    free(seen); free(ids); free(keys);
}

static U step(U *p) {
    *p ^= *p << 13; *p ^= *p >> 17; *p ^= *p << 5;
    return *p;
}

static void affine(U n, U seed, U a, U b, U shift) {
    U *keys = n ? malloc(n*sizeof *keys) : NULL;
    U *ids = n ? malloc(n*sizeof *ids) : NULL;
    U *want = n ? malloc(n*sizeof *want) : NULL;
    if (n && (!keys || !ids || !want)) exit(2);
    for (U rev=0; rev<2; ++rev) {
        U state=seed, x=seed;
        RC_PROVEN_AFFINE(keys,ids,n,UINT64_C(1)<<(32-shift),rev,i,state,a,b,shift);
        for (U i=0; i<n; ++i) {
            x = x*a + b;
            if (keys[i] != x>>shift) exit(9);
        }
        rc_order(keys,n,want,rev,RC_ORDER_AUTO);
        if (state != x || (n && memcmp(ids,want,n*sizeof *ids))) exit(10);
        ++cases;
    }
    free(keys); free(ids); free(want);
}

int main(void) {
    U *a = malloc(70001 * sizeof(U)), seed = 23;
    if (!a) return 2;
    U lengths[] = {0, 1, 2, 31, 32, 33, 255, 256, 257, 615, 16387, 65535, 65536, 70001};
    uint64_t widths[] = {0, 1, 2, 5, 128, 256, 257, 4053, 65536, 65537, UINT64_C(1)<<32};
    for (size_t l = 0; l < sizeof lengths/sizeof *lengths; ++l) {
        U n = lengths[l];
        for (size_t w = 0; w < sizeof widths/sizeof *widths; ++w) {
            uint64_t width = widths[w];
            for (U j = 0; j < n; ++j) a[j] = width ? (U)(step(&seed)%width) : step(&seed);
            if (n && width) a[n-1] = (U)(width-1);
            check(a,n,width);
        }
        for (U j=0; j<n; ++j) a[j] = j/7;
        check(a,n,n/7+1);
        for (U j=0; j<n; ++j) a[j] = (n-j)/7;
        check(a,n,n/7+1);
        for (U j=0; j<n; ++j) a[j] = j<32 ? 5 : step(&seed)%127;
        check(a,n,127);
        for (U j=0; j<n; ++j) a[j] = (j/8*5)%7;
        check(a,n,7);
        for (U j=0; j<n; ++j) a[j] = j%19 ? 0 : step(&seed)%13;
        check(a,n,13);
        for (U j=0; j<n; ++j) a[j] = 0;
        check(a,n,4096);
    }
    U ids[300], next = 0;
    RC_PROVEN_RANK(a, ids, 300, 32, 0, i, ((i + next++) & 31));
    if (next != 300) return 7;
    for (U i = 0; i < 300; ++i) if (a[i] != (i * 2 % 32)) return 8;
    U shifts[] = {0, 1, 15, 16, 20, 25, 30, 31};
    for (size_t j=0; j<sizeof lengths/sizeof *lengths; ++j) {
        U n=lengths[j];
        affine(n, 0, 0, UINT32_MAX, 20);
        affine(n, UINT32_MAX, 1, 0, 31);
        affine(n, 1, UINT32_MAX, UINT32_MAX, 16);
        for (size_t k=0; k<sizeof shifts/sizeof *shifts; ++k) {
            U x=step(&seed), a0=step(&seed), b=step(&seed);
            affine(n, x, a0, b, shifts[k]);
        }
    }
    free(a);
    printf("proven rank: %u permutations and producer evaluation passed\n",cases);
    return 0;
}
