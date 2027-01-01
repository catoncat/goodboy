// Build with stdlib/mm.c and -ffp-contract=off. The reference commits each
// product to double before adding, including in the deliberately hard dots.
#include "goodboy.h"

static U state = 0x84ce1127, cases;
static U draw(void) {
    state ^= state << 13; state ^= state >> 17; state ^= state << 5;
    return state;
}

static F sample(U family) {
    int raw = (int)(draw() & 0xffff) - 32768;
    if (family == 1) return raw / 797.0;
    if (family == 2) return ldexp(raw / 32768.0, (int)(draw() % 1001) - 495);
    if (family == 3) return draw() % 4 ? 0.0 : raw / 4096.0;
    return raw / 4096.0;
}

static void compare(U rows, U inner, U cols, const F *a, const F *b) {
    size_t size = (size_t)rows * cols;
    F *out = malloc((size + 1) * sizeof *out);
    if (!out) abort();
    memset(out, 0xff, size * sizeof *out);
    out[size] = 11.0;
    rc_mm(out, a, b, rows, inner, cols);
    if (out[size] != 11.0) abort();
    for (U i = 0; i < rows; ++i) for (U j = 0; j < cols; ++j) {
        F expected = 0;
        for (U k = 0; k < inner; ++k) {
            volatile F product = a[i * inner + k] * b[k * cols + j];
            expected += product;
        }
        F got = out[i * cols + j];
        if (memcmp(&expected, &got, sizeof got) && !(isnan(got) && isnan(expected))) {
            fprintf(stderr, "matrix case %u (%ux%ux%u) [%u,%u]: %a vs %a\n",
                    cases, rows, inner, cols, i, j, got, expected);
            exit(1);
        }
    }
    ++cases;
    free(out);
}

static void random_case(U m, U k, U n, U family) {
    F *a = malloc((m*k+1)*sizeof *a), *b = malloc((k*n+1)*sizeof *b);
    if (!a || !b) abort();
    for (U i = 0; i < m*k; ++i) a[i] = sample(family);
    for (U i = 0; i < k*n; ++i) b[i] = sample(family);
    compare(m, k, n, a, b);
    if (m == n && m == k) compare(m, k, n, a, a);
    free(a); free(b);
}

// A single ineligible coefficient hidden away from the probes must force
// the unfused path. Transpose the dot to exercise each operand separately.
static void rounding_cases(void) {
    enum { N = 41, K = 9 };
    static const F dots[][6] = {
        {-1, 0x1p-30 - 0x1p-24, 1 + 0x1p-24, 1, 1, 1 - 0x1p-30},
        {-0x1p511, 0x1p512, 0, 0x1p511, 0x1p512, 0},
        {0x1p-537, 0x1p-538, 0, 0x1p-537, 0x1p-537, 0},
        {-0.0, -0.0, 0.0, 0.0, -0.0, -0.0},
        {NAN, INFINITY, -INFINITY, 1, 2, 3},
        {0x1p-510, 0x1.ffffff8p511, 0x1p-510, 0x1p-510, 0x1.ffffff8p511, 0x1p-510},
    };
    for (U t = 0; t < sizeof dots / sizeof *dots; ++t)
        for (U swap = 0; swap < 2; ++swap) for (U shift = 0; shift < 4; ++shift) {
            F a[N*K] = {0}, b[K*N] = {0};
            for (U i = 0; i < 3; ++i) {
                a[16*K + i + shift] = dots[t][swap*3 + i];
                b[(i + shift)*N + 17] = dots[t][(1-swap)*3 + i];
            }
            compare(N, K, N, a, b);
        }
}

int main(void) {
    rounding_cases();
    for (U i = 0; i < 80; ++i) {
        U m = draw() % 80, k = draw() % 72, n = draw() % 75;
        random_case(m, k, n, i % 4);
    }
    for (U m = 32; m < 40; ++m) for (U n = 32; n < 40; ++n)
        for (U k = 3; k <= 6; ++k) random_case(m, k, n, 0);
    static const U edges[] = {0, 1, 7, 8, 31, 32, 33, 63, 65, 120};
    for (U i = 0; i < sizeof edges / sizeof *edges; ++i)
        for (U kind = 0; kind < 4; ++kind)
            random_case(edges[i], edges[i], edges[i], kind);
    printf("matrix %u cases passed\n", cases);
    return 0;
}
