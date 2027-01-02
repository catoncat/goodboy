#include "synth.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>

static uint32_t state = 10267;
static unsigned rng(void)
{
    state ^= state << 13;
    state ^= state >> 17;
    state ^= state << 5;
    return state;
}

/* Independent oracle: try every subset containing the first uncovered row. */
static int brute(int n, int m, const uint64_t *a)
{
    int dp[1 << 10] = {0}, valid[1 << 10] = {0};
    assert(n <= 10);
    for (int set = 1; set < (1 << n); ++set) {
        valid[set] = 1;
        for (int c = 0; c < m; ++c) {
            uint64_t x = UINT64_MAX;
            for (int r = 0; r < n; ++r)
                if (set & (1 << r)) x &= a[r*m + c];
            if (!x) valid[set] = 0;
        }
        dp[set] = n;
        for (int sub = set; sub; sub = (sub - 1) & set)
            if ((sub & (set & -set)) && valid[sub] && dp[set ^ sub] + 1 < dp[set])
                dp[set] = dp[set ^ sub] + 1;
    }
    return dp[(1 << n) - 1];
}

static Partition run(int n, int m, const uint64_t *a, uint64_t budget)
{
    Partition p, q;
    assert(!synthesize(n, m, a, budget, &p));
    assert(!synthesize(n, m, a, budget, &q));
    assert(p.count == q.count && p.proven == q.proven && p.work == q.work);
    assert(!memcmp(p.group, q.group, sizeof(p.group)));
    assert(p.work <= budget && p.count >= 1 && p.count <= n);
    assert(p.proven == 0 || p.proven == 1);
    for (int r = 0; r < n; ++r) assert(p.group[r] >= 0 && p.group[r] < p.count);
    for (int g = 0; g < p.count; ++g)
        for (int c = 0; c < m; ++c) {
            int used = 0;
            uint64_t x = UINT64_MAX;
            for (int r = 0; r < n; ++r)
                if (p.group[r] == g) { used = 1; x &= a[r*m + c]; }
            assert(used && x);
        }
    return p;
}

/* All pairs intersect. Among nine actions, no pair of actions covers
   every row, whereas bits 0, 3 and 4 do. */
static void regression(void)
{
    const uint64_t a[] = {
        410,481,310,285,434,285,234,79,333,242,295,181,121,488,286,93,370,
        425,310,372,331,283,397,412,151,465,103,179,61,227,110,355,107,
        211,124,434,334,302,31,188,391,472,107,341,419,171,412,179,488,406
    };
    for (int i = 0; i < 50; ++i) {
        assert(a[i] & 25);
        for (int j = 0; j < i; ++j) assert(a[i] & a[j]);
    }
    for (int i = 0; i < 9; ++i)
        for (int j = i; j < 9; ++j) {
            int r = 0;
            while (r < 50 && (a[r] & ((1u << i) | (1u << j)))) ++r;
            assert(r < 50);
        }
    Partition p = run(50, 1, a, 1000000);
    printf("Five-of-nine regression: groups %d, proven %d, work %llu\n",
           p.count, p.proven, (unsigned long long)p.work);
    assert(p.proven && p.count == 3 && p.work < 1000);
    for (uint64_t b = 0; b <= p.work; ++b) {
        Partition q = run(50, 1, a, b);
        assert(q.count >= 3 && (!q.proven || q.count == 3));
    }
}

static void limits(void)
{
    static uint64_t a[65536];
    Partition p;
    assert(synthesize(129,1,a,10,&p) < 0);
    assert(synthesize(1,4097,a,10,&p) < 0);
    assert(synthesize(128,513,a,10,&p) < 0);
    assert(synthesize(1,0,a,10,&p) < 0);
    for (int i = 0; i < 65536; ++i) a[i] = UINT64_MAX;
    p = run(128,512,a,0);
    assert(p.count == 128 && !p.proven);
    p = run(128,512,a,127);
    assert(p.count == 1 && p.proven && p.work == 127);
    for (int i = 0; i < 128; ++i)
        a[i*512+511] = UINT64_C(1) << ((i%16)*4);
    p = run(128,512,a,112);
    assert(p.count == 16 && p.proven && p.work == 112);
    /* All rows distinct, with one incompatible pair per distinct code. */
    for (int i = 0; i < 128; ++i) {
        a[i*512] = UINT64_C(1) << (i%64);
        a[i*512+1] = UINT64_C(1) << (i/64);
    }
    p = run(128,512,a,0);
    assert(p.count == 128 && p.proven);
    /* A complete bipartite conflict graph with incomparable rows. */
    for (int i = 0; i < 128; ++i) {
        a[i*2] = i%2 ? 1 : 2;
        a[i*2+1] = ~(UINT64_C(1) << (i/2));
    }
    /* Each side excludes all 64 actions together, so needs two codes. */
    p = run(128,2,a,512);
    assert(p.count == 4 && p.proven);
    for (int i = 0; i < 16; ++i)
        for (int c = 0; c < 4096; ++c)
            a[i*4096+c] = (UINT64_C(1) << (i%4)) |
                          (UINT64_C(1) << (4+i));
    p = run(16,4096,a,UINT64_MAX);
    assert(p.count == 4 && p.proven);
}

int main(void)
{
    regression();
    limits();
    const uint64_t tri[] = {3,6,5};
    Partition p = run(3, 1, tri, 100);
    assert(p.count == 2 && p.proven);
    assert(synthesize(0,1,tri,10,&p) < 0);
    assert(synthesize(1,1,(uint64_t[]){0},10,&p) < 0);
    assert(synthesize(1,1,NULL,10,&p) < 0);
    assert(synthesize(1,1,tri,10,NULL) < 0);
    for (int i = 0; i < 10000; ++i) {
        uint64_t a[100];
        int n = 1 + rng()%10, m = 1 + rng()%6, b = 1 + rng()%7;
        for (int j = 0; j < n*m; ++j)
            a[j] = (uint64_t)(1 + rng()%((1u << b) - 1)) << (i%2 ? 64-b : 0);
        if (i%4 == 0) {
            /* Pairwise intersecting masks can still forbid larger groups. */
            for (int j = 0; j < n*m; ++j) a[j] = 31u ^ (1u << (rng()%5));
        } else if (i%4 == 1) {
            /* Include sparse graph coloring instances with isolated rows. */
            m = n;
            for (int r = 0; r < n; ++r)
                for (int c = 0; c < m; ++c)
                    a[r*m+c] = r == c ? 1 : (r > c && rng()%3 == 0 ? 2 : 3);
        }
        int opt = brute(n, m, a);
        p = run(n,m,a,1000000);
        assert(p.proven && p.count == opt);
        p = run(n,m,a,i%27);
        assert(p.count >= opt && (!p.proven || p.count == opt));
    }
    puts("PASS: triangle, invalid arguments and 10000 exact random comparisons");
    return 0;
}
