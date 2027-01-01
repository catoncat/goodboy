#ifndef GOODBOY_BIND_NUMBERS_H
#define GOODBOY_BIND_NUMBERS_H

// Left and right are row-major. The result always has independent storage.
GbArray gb_matmul(GbArray a, GbArray b, U rows, U inner, U cols);
// Mutate a toroidal grid using two masks indexed by live-neighbor count.
void gb_moore(GbArray grid, U width, U height, U rounds, U birth, U survive);

// Number of low zero bits in a u32. The all-zero word has 32.
static inline U gb_trailing_zeros(U x) {
    if (!x) return 32;
#if defined(__GNUC__) && !defined(__TINYC__)
    return (U)__builtin_ctz(x);
#else
    U n=0;
    while (!(x & 1u)) { x >>= 1; ++n; }
    return n;
#endif
}
#endif
