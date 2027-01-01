#ifndef GOODBOY_OBSERVER_FIT_H
#define GOODBOY_OBSERVER_FIT_H

#include <stdint.h>
#include <limits.h>
#include <string.h>

typedef struct { int64_t n, d; } OQ;
__extension__ typedef __int128 of_int;
__extension__ typedef unsigned __int128 of_uint;
typedef struct { of_int n, d; } of_fraction;

// Homogeneous coordinates (1,y,z,x). Both polynomials use the same order.
static const unsigned char of_l[10] = {0,0,0,0,1,1,1,2,2,3};
static const unsigned char of_r[10] = {0,1,2,3,1,2,3,2,3,3};

static of_uint of_abs(of_int n) {
    return n < 0 ? 0 - (of_uint)n : (of_uint)n;
}
static of_uint of_gcd(of_uint a, of_uint b) {
    if (b == 1) return 1;
    while (b) {
        of_uint r = a % b;
        a = b;
        b = r;
    }
    return a;
}

// Keep signs separate so even the most negative signed value is safe.
static int of_finish(of_uint a, of_uint b, int negative, OQ *out) {
    if (!b) return 0;
    of_uint g = of_gcd(a, b);
    a /= g;
    b /= g;
    if (a > (of_uint)INT64_MAX + negative || b > INT64_MAX) return 0;
    out->d = (int64_t)b;
    out->n = a > INT64_MAX ? INT64_MIN : negative ? -(int64_t)a : (int64_t)a;
    return 1;
}

// Slow path for unrelated large denominators. Cancel factors before each
// operation, without forcing unused variables onto a common denominator.
static int of_mul(of_fraction a, of_fraction b, of_fraction *out) {
    of_int g = (of_int)of_gcd(of_abs(a.n), (of_uint)b.d);
    of_int h = (of_int)of_gcd(of_abs(b.n), (of_uint)a.d);
    return !__builtin_mul_overflow(a.n / g, b.n / h, &out->n)
        && !__builtin_mul_overflow(a.d / h, b.d / g, &out->d);
}

static int of_add(of_fraction a, of_fraction b, of_fraction *out) {
    of_int g = (of_int)of_gcd((of_uint)a.d, (of_uint)b.d);
    of_int u, v, n;
    if (__builtin_mul_overflow(a.n, b.d / g, &u) ||
        __builtin_mul_overflow(b.n, a.d / g, &v) ||
        __builtin_add_overflow(u, v, &n)) return 0;
    of_int h = (of_int)of_gcd(of_abs(n), (of_uint)g);
    out->n = n / h;
    return !__builtin_mul_overflow(a.d / g, b.d / h, &out->d);
}

static int of_slow(const int64_t c[20], const OQ v[4], OQ *out) {
    of_fraction sum[2] = {{0,1},{0,1}};
    for (int j = 0; j < 10; ++j) {
        if (!c[j] && !c[10+j]) continue;
        OQ a = v[of_l[j]], b = v[of_r[j]];
        of_fraction p;
        if (!of_mul((of_fraction){a.n,a.d}, (of_fraction){b.n,b.d}, &p)) return 0;
        for (int k = 0; k < 2; ++k) {
            int64_t w = c[10*k+j];
            if (!w) continue;
            of_fraction term;
            if (!of_mul(p, (of_fraction){w,1}, &term) ||
                !of_add(sum[k], term, &sum[k])) return 0;
        }
    }
    if (!sum[1].n) return 0;
    of_uint a = of_abs(sum[0].n), b = of_abs(sum[1].n);
    of_uint g = of_gcd(a, b), h = of_gcd((of_uint)sum[0].d, (of_uint)sum[1].d);
    if (__builtin_mul_overflow(a / g, (of_uint)sum[1].d / h, &a) ||
        __builtin_mul_overflow(b / g, (of_uint)sum[0].d / h, &b)) return 0;
    return of_finish(a, b, (sum[0].n < 0) != (sum[1].n < 0), out);
}

static int observer_eval(const int64_t c[20], OQ y, OQ z, OQ x, OQ *value) {
    *value = (OQ){0,1};
    if (y.d <= 0 || z.d <= 0 || x.d <= 0) return 0;
    const OQ v[4] = {{1,1},y,z,x};
    of_int scale = 1, h[4], sum[2] = {0,0};
    for (int i = 1; i <= 3; ++i) {
        if (v[i].d == 1) continue;
        of_int g = (of_int)of_gcd((of_uint)scale, (of_uint)v[i].d);
        if (__builtin_mul_overflow(scale / g, v[i].d, &scale)) return of_slow(c,v,value);
    }
    h[0] = scale;
    for (int i = 1; i <= 3; ++i)
        if (__builtin_mul_overflow(scale / v[i].d, v[i].n, &h[i])) return of_slow(c,v,value);
    for (int j = 0; j < 10; ++j) {
        if (!c[j] && !c[10+j]) continue;
        of_int term;
        if (__builtin_mul_overflow(h[of_l[j]], h[of_r[j]], &term)) return of_slow(c,v,value);
        for (int k = 0; k < 2; ++k) {
            int64_t w = c[10*k+j];
            of_int p;
            if (w && (__builtin_mul_overflow(term, w, &p) ||
                      __builtin_add_overflow(sum[k], p, &sum[k]))) return of_slow(c,v,value);
        }
    }
    return of_finish(of_abs(sum[0]), of_abs(sum[1]), (sum[0] < 0) != (sum[1] < 0), value);
}

// The field only proposes candidates. Use the Mersenne prime 2^61-1 so
// products reduce with one fold. Every accepted coefficient vector must
// pass ordinary checked rational evaluation on every original record.
typedef uint64_t of_word;
#define OF_PRIME UINT64_C(2305843009213693951)
static of_word of_mod(int64_t v) {
    int64_t r = v % (int64_t)OF_PRIME;
    return (of_word)(r < 0 ? r + (int64_t)OF_PRIME : r);
}
static of_word of_sub(of_word a, of_word b) {
    return a >= b ? a - b : a + OF_PRIME - b;
}
static of_word of_product(of_word a, of_word b) {
    of_uint v = (of_uint)a * b;
    of_word w = ((of_word)v & OF_PRIME) + (of_word)(v >> 61);
    return w < OF_PRIME ? w : w - OF_PRIME;
}
static of_word of_inverse(of_word a) {
    // The caller always selects a nonzero pivot.
    if (a == 1 || a == OF_PRIME - 1) return a;
    of_word x = OF_PRIME, y = a;
    int64_t s = 0, t = 1;
    while (y) {
        of_word q = x / y, r = x - q*y;
        int64_t u = s - (int64_t)q*t;
        x = y; y = r; s = t; t = u;
    }
    return of_mod(s);
}

static void of_row(const OQ data[4], of_word row[20]) {
    of_word v[4] = {1,1,1,1};
    for (int i = 0; i < 3; ++i) {
        of_word n = of_mod(data[i].n), d = of_mod(data[i].d);
        for (int j = 0; j < 4; ++j) v[j] = of_product(v[j], j == i+1 ? n : d);
    }
    of_word a = of_mod(data[3].d), b = of_sub(0, of_mod(data[3].n));
    for (int j = 0; j < 10; ++j) {
        of_word term = of_product(v[of_l[j]], v[of_r[j]]);
        row[j] = of_product(term, a);
        row[j+10] = of_product(term, b);
    }
}

// Incremental row reduction. All subsequent searches operate only on
// this at-most-20-dimensional nullspace, independent of the sample count.
static int of_kernel(int count, OQ rows[][4], of_word basis[][20]) {
    of_word pivots[20][20] = {{0}};
    int rank = 0;
    for (int i = 0; i < count; ++i) {
        of_word row[20];
        of_row(rows[i], row);
        for (int j = 0; j < 20; ++j) {
            of_word w = row[j];
            if (!w) continue;
            if (!pivots[j][j]) {
                w = of_inverse(w);
                for (int t = j; t < 20; ++t) pivots[j][t] = of_product(row[t], w);
                if (++rank == 20) return 0;
                break;
            }
            for (int t = j+1; t < 20; ++t)
                row[t] = of_sub(row[t], of_product(w,pivots[j][t]));
        }
    }
    int n = 0;
    for (int j = 0; j < 20; ++j) {
        if (pivots[j][j]) continue;
        of_word *b = basis[n++];
        memset(b, 0, sizeof(of_word)*20);
        b[j] = 1;
        for (int t = j-1; t >= 0; --t) {
            if (!pivots[t][t]) continue;
            for (int k = t+1; k <= j; ++k)
                b[t] = of_sub(b[t], of_product(pivots[t][k],b[k]));
        }
    }
    return n;
}

// Reconstruct ratios up to sqrt(p/2), then clear their common denominator.
// The pivot of each basis vector is 1, so the lift is primitive.
static int of_ratio(of_word residue, int64_t *n, int64_t *d) {
    const of_word limit = (UINT64_C(1) << 30) - 1;
    of_word x = OF_PRIME, y = residue;
    int64_t s = 0, t = 1;
    while (y > limit) {
        of_word q = x / y, r = x - q*y;
        int64_t u = s - (int64_t)q*t;
        x = y; y = r; s = t; t = u;
    }
    if (!t || of_abs(t) > limit) return 0;
    *n = t < 0 ? -(int64_t)y : (int64_t)y;
    *d = t < 0 ? -t : t;
    return 1;
}

typedef struct {
    int count, best;
    OQ (*rows)[4];
    int64_t *out;
} of_search;

static void of_consider(of_search *s, const of_word v[20]) {
    int sign = 0;
    for (int i = 10; i < 20 && !sign; ++i) sign = v[i] != 0;
    if (!sign) return;
    int64_t n[20], d[20], scale = 1, candidate[20];
    for (int i = 0; i < 20; ++i) {
        if (!of_ratio(v[i], &n[i], &d[i])) return;
        if (d[i] == 1) continue;
        int64_t g = (int64_t)of_gcd((of_uint)scale, (of_uint)d[i]);
        if (__builtin_mul_overflow(scale / g, d[i], &scale)) return;
    }
    int score = 0;
    sign = 0;
    for (int i = 10; i < 20 && !sign; ++i)
        if (n[i]) sign = n[i] < 0 ? -1 : 1;
    for (int i = 0; i < 20; ++i) {
        if (__builtin_mul_overflow(n[i] * sign, scale / d[i], &candidate[i])) return;
        if (candidate[i]) {
            unsigned degree = i%10 == 0 ? 0 : i%10 < 4 ? 1 : 2;
            int bits = 64 - __builtin_clzll((uint64_t)of_abs(candidate[i]));
            score += 36 + (int)degree * (i < 10 ? 5 : 9) + 4 * bits;
            if (score >= s->best) return;
        }
    }
    for (int i = 0; i < s->count; ++i) {
        OQ *row = s->rows[i], actual;
        if (!observer_eval(candidate, row[0], row[1], row[2], &actual) ||
            row[3].n != actual.n || row[3].d != actual.d) return;
    }
    s->best = score;
    memcpy(s->out, candidate, sizeof candidate);
}

// Pivot out expensive features first. Every row left in the reduced
// basis is a relation with minimal support for that choice of pivots.
static void of_reorder(of_search *s, int n, of_word src[][20], const int order[20]) {
    of_word b[20][20];
    memcpy(b, src, (size_t)n*sizeof *b);
    int rank = 0;
    for (int p = 19; p >= 0 && rank < n; --p) {
        int j = order[p], k = rank;
        while (k < n && !b[k][j]) ++k;
        if (k == n) continue;
        of_word inv = of_inverse(b[k][j]);
        for (int i = 0; i < 20; ++i) {
            of_word w = of_product(b[k][i], inv);
            b[k][i] = b[rank][i];
            b[rank][i] = w;
        }
        for (int i = 0; i < n; ++i) {
            if (i == rank || !b[i][j]) continue;
            of_word w = b[i][j];
            for (int t = 0; t < 20; ++t)
                b[i][t] = of_sub(b[i][t], of_product(w,b[rank][t]));
        }
        ++rank;
    }
    for (int i = 0; i < n; ++i) of_consider(s,b[i]);
}

static int observer_fit(int count, OQ rows[][4], int64_t out[20]) {
    memset(out, 0, 20*sizeof *out);
    if (count < 2 || count > 200) return 0;
    int constant = 1;
    for (int i = 0; i < count; ++i) {
        for (int j = 0; j < 4; ++j) if (rows[i][j].d <= 0) return 0;
        if (rows[i][3].n != rows[0][3].n || rows[i][3].d != rows[0][3].d) constant = 0;
    }
    if (constant) {
        out[0] = rows[0][3].n;
        out[10] = rows[0][3].d;
        return 1;
    }
    of_word basis[20][20];
    int n = of_kernel(count, rows, basis);
    if (!n) return 0;
    of_search s = {count, INT_MAX, rows, out};
    // Natural order exposes affine and polynomial fits with denominator 1.
    for (int i = 0; i < n; ++i) of_consider(&s,basis[i]);
    if (n == 1) return s.best < INT_MAX;
    const int affine[20] = {0,1,2,3,10,11,12,13,4,5,6,7,8,9,14,15,16,17,18,19};
    of_reorder(&s,n,basis,affine);
    // Try simple projections before mixing correlated coordinates.
    for (int mask = 1; mask < 7; ++mask) {
        int order[20], pos = 0;
        for (int other = 0; other < 2; ++other) {
            for (int i = 0; i < 20; ++i) {
                int t = affine[i] % 10;
                int vars = ((1 << of_l[t]) | (1 << of_r[t])) >> 1;
                if (!!(vars & ~mask) == other) order[pos++] = affine[i];
            }
        }
        of_reorder(&s,n,basis,order);
    }
    // Different pivot choices can reveal a much shorter exact law.
    uint32_t seed = 0x6147d1u;
    for (int i = 0; i < 12; ++i) {
        int order[20];
        for (int j = 0; j < 20; ++j) {
            seed = seed * 1664525u + 1013904223u;
            int t = (int)(seed % (unsigned)(j+1));
            order[j] = j;
            int a = order[t]; order[t] = j; order[j] = a;
        }
        of_reorder(&s,n,basis,order);
    }
    // Each individual relation may have a denominator zero somewhere.
    // Adding relations can remove those poles while preserving all rows.
    if (s.best == INT_MAX) {
        of_word sum[20] = {0};
        for (int i = 0; i < n; ++i) {
            for (int j = 0; j < 20; ++j)
                sum[j] = of_sub(sum[j], basis[i][j]);
            of_consider(&s,sum);
            for (int k = 0; k < i; ++k) {
                of_word pair[20];
                for (int j = 0; j < 20; ++j) pair[j] = of_sub(basis[i][j],basis[k][j]);
                of_consider(&s,pair);
            }
        }
    }
    return s.best < INT_MAX;
}

#undef OF_PRIME
#endif
