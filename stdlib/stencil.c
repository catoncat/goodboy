#include "goodboy.h"
#include "stencil.h"

#if defined(__aarch64__) && defined(__ARM_NEON) && !defined(__TINYC__)
#include <arm_neon.h>

/* Three adjacent vertical sums count the center once. Adding 8 * center
 * turns that sum directly into the index 9 * center + neighbors. */
static inline uint8x16_t columns(const B *a, const B *b, const B *c, U x) {
    return vaddq_u8(vaddq_u8(vld1q_u8(a + x), vld1q_u8(c + x)), vld1q_u8(b + x));
}

static void row16(const B *a, const B *b, const B *c, B *out, U w, uint8x16x2_t lut) {
    uint8x16_t prev = columns(a, b, c, w - 16);
    uint8x16_t cur = columns(a, b, c, 0);
    uint8x16_t first = cur;
    for (U x = 0; x < w; x += 16) {
        uint8x16_t next = x + 16 == w ? first : columns(a, b, c, x + 16);
        uint8x16_t sides = vaddq_u8(vextq_u8(prev, cur, 15), vextq_u8(cur, next, 1));
        uint8x16_t index = vaddq_u8(vaddq_u8(sides, cur), vshlq_n_u8(vld1q_u8(b + x), 3));
        vst1q_u8(out + x, vqtbl2q_u8(lut, index));
        prev = cur;
        cur = next;
    }
}
#endif

void rc_moore(B *cells, U width, U height, U rounds, U birth, U survive) {
    if (!width || !height || !rounds) return;
    if (height > SIZE_MAX / width) fail("grid size overflow");
    size_t n = (size_t)width * height;
    B used = 0;
    for (size_t i = 0; i < n; ++i) used |= cells[i];
    if (used > 1) fail("expected binary cells");
    B rule[32] = {0};
    for (U i = 0; i <= 8; ++i) {
        rule[i] = (birth >> i) & 1;
        rule[i + 9] = (survive >> i) & 1;
    }
    B *src = cells, *dst = alloc(n);
    while (rounds--) {
        for (U y = 0; y < height; ++y) {
            const B *a = src + (size_t)(y ? y - 1 : height - 1) * width;
            const B *b = src + (size_t)y * width;
            const B *c = src + (size_t)(y + 1 == height ? 0 : y + 1) * width;
            B *out = dst + (size_t)y * width;
#if defined(__aarch64__) && defined(__ARM_NEON) && !defined(__TINYC__)
            if (width % 16 == 0) {
                row16(a, b, c, out, width, vld1q_u8_x2(rule));
                continue;
            }
#endif
            for (U x = 0; x < width; ++x) {
                U l = x ? x - 1 : width - 1, r = x + 1 == width ? 0 : x + 1;
                U near = a[l] + a[x] + a[r] + b[l] + b[r] + c[l] + c[x] + c[r];
                out[x] = rule[near + 9 * b[x]];
            }
        }
        B *tmp = src;
        src = dst;
        dst = tmp;
    }
    if (src != cells) memcpy(cells, src, n);
}
