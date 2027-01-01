#include "goodboy.h"
#include "stencil.h"

// Independent reference: visit all directions, even if several wrap onto
// the same cell. Always copy the result, including on the last round.
static void reference(B *grid, B *next, U w, U h, U rounds, U birth, U survive) {
    while (rounds--) {
        for (U y = 0; y < h; ++y) {
            for (U x = 0; x < w; ++x) {
                U neighbors = 0;
                for (U dy = 0; dy < 3; ++dy) {
                    for (U dx = 0; dx < 3; ++dx) {
                        if (dx == 1 && dy == 1) continue;
                        U row = (y + h + dy - 1) % h;
                        U col = (x + w + dx - 1) % w;
                        neighbors += grid[row * w + col];
                    }
                }
                U mask = grid[y * w + x] ? survive : birth;
                next[y * w + x] = (mask >> neighbors) & 1u;
            }
        }
        memcpy(grid, next, (size_t)w * h);
    }
}

static U state = 0xc1a5b317u;
static U sample(void) {
    state ^= state << 13;
    state ^= state >> 17;
    state ^= state << 5;
    return state;
}

static U cases;
static void check(U w, U h, U rounds, U birth, U survive) {
    size_t n = (size_t)w * h;
    B *storage = malloc(n + 32), *want = malloc(n + 1), *next = malloc(n + 1);
    if (!storage || !want || !next) fail("stencil test allocation failed");
    // Alternate between aligned addresses and offsets, including SIMD widths.
    size_t offset = 1 + cases % 16;
    B *got = storage + offset;
    memset(storage, 0xa5, n + 32);
    for (size_t i = 0; i < n; ++i) got[i] = want[i] = sample() & 1;
    reference(want, next, w, h, rounds, birth, survive);
    rc_moore(got, w, h, rounds, birth, survive);
    for (size_t i = 0; i < n + 32; ++i) {
        B expected = i >= offset && i < offset + n ? want[i - offset] : 0xa5;
        if (storage[i] != expected) {
            fprintf(stderr, "case %u %ux%u rounds=%u birth=%x survive=%x "
                    "byte=%zu offset=%zu got=%u expected=%u\n",
                    cases, w, h, rounds, birth, survive, i, offset, storage[i], expected);
            exit(1);
        }
    }
    ++cases;
    rc_reset();
    free(storage);
    free(want);
    free(next);
}

int main(void) {
    const U widths[] = {0, 1, 2, 3, 15, 16, 17, 31, 32, 33, 48, 64};
    const U heights[] = {0, 1, 2, 3, 7, 16};
    const U rules[][2] = {{8, 12}, {0, 0}, {511, 511}, {1, 256}, {256, 1}};
    for (size_t x = 0; x < sizeof widths / sizeof *widths; ++x)
        for (size_t y = 0; y < sizeof heights / sizeof *heights; ++y)
            for (U r = 0; r < 5; ++r)
                for (size_t k = 0; k < sizeof rules / sizeof *rules; ++k)
                    check(widths[x], heights[y], r, rules[k][0], rules[k][1]);
    for (U i = 0; i < 384; ++i) {
        U w = 1 + sample() % 65;
        U h = 1 + sample() % 23;
        U r = sample() % 10;
        U birth = sample() & 511;
        U survive = sample() & 511;
        check(w, h, r, birth, survive);
    }
    printf("stencil: %u cases passed\n", cases);
    return 0;
}
