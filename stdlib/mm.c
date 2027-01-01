#include "goodboy.h"

#if defined(__aarch64__) && defined(__ARM_NEON) && !defined(__TINYC__)
#include <arm_neon.h>
#ifndef GOODBOY_MM_NO_FMA
/* A double with 27 trailing fraction zeros has at most 26 significant
 * bits. With unbiased exponents in [-510, 511], every product of two
 * accepted values is exactly representable, finite and normal or zero.
 * The fused instruction then rounds at precisely the same point as the
 * original multiply followed by add. Inspect bits, not the FP environment. */
static const uint64_t mm_first = UINT64_C(513) << 52;
static const uint64_t mm_span = UINT64_C(1022) << 52;
static const uint64_t mm_mask = (UINT64_C(1) << 27) - 1;

static inline int mm_word(const F *p) {
    uint64_t mag;
    memcpy(&mag, p, sizeof mag);
    mag &= INT64_MAX;
    return !mag || (mag - mm_first < mm_span && !(mag & mm_mask));
}

static int mm_exact(const F *data, size_t count) {
    while (count >= 8) {
        uint64x2_t seen = vdupq_n_u64(0);
        for (U i = 0; i < 8; i += 2) {
            uint64x2_t v = vreinterpretq_u64_f64(vld1q_f64(data + i));
            uint64x2_t mag = vandq_u64(v, vdupq_n_u64(INT64_MAX));
            uint64x2_t bad = vcgeq_u64(vsubq_u64(mag, vdupq_n_u64(mm_first)), vdupq_n_u64(mm_span));
            seen = vorrq_u64(seen, vorrq_u64(mag, vbicq_u64(bad, vceqzq_u64(mag))));
        }
        if ((vgetq_lane_u64(seen, 0) | vgetq_lane_u64(seen, 1)) & mm_mask) return 0;
        data += 8;
        count -= 8;
    }
    for (size_t i = 0; i < count; ++i)
        if (!mm_word(data + i)) return 0;
    return 1;
}

static void mm_fused(F *restrict out, const F *left, const F *right,
                     U height, U inner, U cols, U width) {
    for (U y = 0; y < height; y += 8) for (U x = 0; x < width; x += 4) {
        float64x2_t lo[8] = {0}, hi[8] = {0};
        U k = 0;
        for (; inner - k >= 2; k += 2) {
            const F *p = right + (size_t)k * cols + x;
            float64x2_t b = vld1q_f64(p), c = vld1q_f64(p + cols);
            float64x2_t d = vld1q_f64(p + 2), e = vld1q_f64(p + cols + 2);
            for (U i = 0; i < 8; ++i) {
                float64x2_t a = vld1q_f64(left + (size_t)(y+i) * inner + k);
                lo[i] = vfmaq_laneq_f64(lo[i], b, a, 0);
                hi[i] = vfmaq_laneq_f64(hi[i], d, a, 0);
                lo[i] = vfmaq_laneq_f64(lo[i], c, a, 1);
                hi[i] = vfmaq_laneq_f64(hi[i], e, a, 1);
            }
        }
        if (k < inner) {
            const F *p = right + (size_t)k * cols + x;
            float64x2_t b = vld1q_f64(p), d = vld1q_f64(p + 2);
            for (U i = 0; i < 8; ++i) {
                F a = left[(size_t)(y+i) * inner + k];
                lo[i] = vfmaq_n_f64(lo[i], b, a);
                hi[i] = vfmaq_n_f64(hi[i], d, a);
            }
        }
        for (U i = 0; i < 8; ++i) {
            F *p = out + (size_t)(y+i) * cols + x;
            vst1q_f64(p, lo[i]);
            vst1q_f64(p + 2, hi[i]);
        }
    }
}
#endif
#endif

// Both kernels accumulate in k order. Unproven products use separate
// multiply and add, enforced by the library build with -ffp-contract=off.
void rc_mm(F *restrict out, const F *left, const F *right, U rows, U inner, U cols) {
    if (!rows || !cols) return;
    U height = 0;
#if defined(__aarch64__) && defined(__ARM_NEON) && !defined(__TINYC__)
    enum { M = 8 };
    height = rows - rows % M;
    U start = 0;
#ifndef GOODBOY_MM_NO_FMA
    // A speculative scan is expensive for skinny products. Probe both
    // operands before traversing one, then prove every value used by FMA.
    size_t na = (size_t)height * inner, nb = (size_t)inner * cols;
    if (height >= 32 && cols >= 32 && inner >= 4 &&
        mm_word(left) && mm_word(right) && mm_word(left + na - 1) && mm_word(right + nb - 1) &&
        mm_exact(left, na) && mm_exact(right, nb)) {
        start = cols - cols % 4;
        mm_fused(out, left, right, height, inner, cols, start);
    }
#endif
    // Each register owns two independent columns. Load two successive
    // coefficients of each left-hand row at once, then use them in order.
    for (U y = 0; y < height; y += M) for (U x = start; cols - x >= 2; x += 2) {
        float64x2_t acc[M] = {0};
        U k = 0;
        for (; inner - k >= 2; k += 2) {
            const F *p = right + (size_t)k * cols + x;
            float64x2_t b = vld1q_f64(p), c = vld1q_f64(p + cols);
            for (U i = 0; i < M; ++i) {
                float64x2_t a = vld1q_f64(left + (size_t)(y+i) * inner + k);
                acc[i] = vaddq_f64(acc[i], vmulq_laneq_f64(b, a, 0));
                acc[i] = vaddq_f64(acc[i], vmulq_laneq_f64(c, a, 1));
            }
        }
        if (k < inner) {
            float64x2_t b = vld1q_f64(right + (size_t)k * cols + x);
            for (U i = 0; i < M; ++i)
                acc[i] = vaddq_f64(acc[i], vmulq_n_f64(b, left[(size_t)(y+i) * inner + k]));
        }
        for (U i = 0; i < M; ++i)
            vst1q_f64(out + (size_t)(y+i) * cols + x, acc[i]);
    }
    if (cols & 1) for (U y = 0; y < height; ++y) {
        F sum = 0;
        for (U k = 0; k < inner; ++k)
            sum += left[(size_t)y * inner + k] * right[(size_t)k * cols + cols - 1];
        out[(size_t)y * cols + cols - 1] = sum;
    }
#endif
    // Remaining rows, or the entire product on machines without NEON.
    for (U y = height; y < rows; ++y) {
        F *row = out + (size_t)y * cols;
        for (U j = 0; j < cols; ++j) row[j] = 0;
        for (U k = 0; k < inner; ++k) {
            const F *b = right + (size_t)k * cols;
            F a = left[(size_t)y * inner + k];
            for (U j = 0; j < cols; ++j) row[j] += a * b[j];
        }
    }
}
