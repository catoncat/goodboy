#include "goodboy.h"

#if defined(__aarch64__) && defined(__ARM_NEON) && !defined(__TINYC__)
#include <arm_neon.h>
#endif

// See tools/mm_search.py. Keep each dot product in increasing k order.
// The library is built with -ffp-contract=off so each product rounds first.
void rc_mm(F *restrict out, const F *left, const F *right, U rows, U inner, U cols) {
    if (!rows || !cols) return;
    U height = 0;
#if defined(__aarch64__) && defined(__ARM_NEON) && !defined(__TINYC__)
    enum { M = 8 };
    height = rows - rows % M;
    // Each register owns two independent columns. Load two successive
    // coefficients of each left-hand row at once, then use them in order.
    for (U y = 0; y < height; y += M) for (U x = 0; cols - x >= 2; x += 2) {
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
