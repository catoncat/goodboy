// The two functions are linked from independently compiled translation units.
#define _POSIX_C_SOURCE 200809L
#include "goodboy.h"

void mm_base(F *, const F *, const F *, U, U, U);
typedef void (*Product)(F *, const F *, const F *, U, U, U);
typedef struct { U rows, inner, cols; } Shape;
static U state = 0x241ffe03;
static U draw(void) {
    state ^= state << 13; state ^= state >> 17; state ^= state << 5;
    return state;
}
static double nanos(void) {
    struct timespec t;
    if (clock_gettime(CLOCK_MONOTONIC, &t)) abort();
    return t.tv_sec * 1e9 + t.tv_nsec;
}
static U roll(U *seed) {
    *seed = *seed * 1664525u + 1013904223u;
    return (*seed >> 8) % 1000;
}
static U request(Shape shape, Product fn, U seed, F *left, F *right, F *out) {
    U m = shape.rows, k = shape.inner, n = shape.cols;
    for (U i = 0; i < m*k; ++i) left[i] = roll(&seed);
    for (U i = 0; i < k*n; ++i) right[i] = roll(&seed);
    fn(out, left, right, m, k, n);
    U result = 0;
    for (U i = 0; i < m*n; ++i) result = result * 31u + (U)(Z)out[i];
    return result;
}
enum { QUANTIZED, ORDINARY, LAST, INTERIOR, GENERATED };
static void measure(Shape s, U kind) {
    U m = s.rows, k = s.inner, n = s.cols;
    F *a = malloc(m*k*sizeof *a), *b = malloc(k*n*sizeof *b);
    F *out = malloc(m*n*sizeof *out), *ref = malloc(m*n*sizeof *ref);
    if (!a || !b || !out || !ref) abort();
    const char *labels[] = {"dyadic", "ordinary", "last", "interior", "generate-fold"};
    F divisor = kind == ORDINARY ? 7193.0 : 8192.0;
    for (U i = 0; i < m*k; ++i) a[i] = ((int)(draw() % 65536)-32768) / divisor;
    for (U i = 0; i < k*n; ++i) b[i] = ((int)(draw() % 65536)-32768) / divisor;
    if (kind == LAST) b[k*n-1] = 0.1;
    if (kind == INTERIOR) b[k*n*7/8] = 0.1;
    U reps = 1 + 3800000 / (m*k*n);
    Product fn[] = {mm_base, rc_mm};
    mm_base(ref, a, b, m, k, n);
    rc_mm(out, a, b, m, k, n);
    if (memcmp(out, ref, m*n*sizeof *ref)) abort();
    U first = draw() & 1;
    for (U round = 0; round < 12; ++round) {
        U seed = draw(), hashes[2] = {0};
        double elapsed[2];
        for (U j = 0; j < 2; ++j) {
            U which = (round ^ j ^ first) & 1;
            F *dest = which ? out : ref;
            Product product = fn[which];
            double start = nanos();
            if (kind == GENERATED) {
                for (U r = 0; r < reps; ++r)
                    hashes[which] += request(s, product, seed+r, a, b, dest);
            } else {
                for (U r = 0; r < reps; ++r) product(dest, a, b, m, k, n);
            }
            elapsed[which] = (nanos() - start) / reps;
        }
        if (hashes[0] != hashes[1] || memcmp(out, ref, m*n*sizeof *ref)) abort();
        printf("%s,%ux%ux%u,%u,%.2f,%.2f\n", labels[kind],m,k,n,round,elapsed[0],elapsed[1]);
    }
    free(a); free(b); free(out); free(ref);
}
int main(void) {
    // Shapes frozen after the initial register search, including remainders
    // that never occurred there. Each pair uses identical inputs.
    const Shape samples[] = {
        {17, 18, 19}, {37, 35, 42}, {41, 58, 51}, {72, 72, 72},
        {79, 93, 107}, {115, 99, 80}, {112, 47, 153}, {131, 147, 127},
        {154, 113, 73}, {152, 152, 152}, {168, 157, 196}, {120, 120, 120}
    };
    puts("family,shape,round,baseline_ns,candidate_ns");
    for (U k = QUANTIZED; k <= GENERATED; ++k)
        for (U i = 0; i < sizeof samples / sizeof *samples; ++i)
            measure(samples[i], k);
    return 0;
}
