// Peak signal discrepancy. A reading unlike its predecessors receives
// more weight as a reference for subsequent readings. A unit floor keeps
// a constant baseline informative when the first excursion arrives.
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>

enum { LIMIT = 4096 };
typedef struct {
    uint32_t mass, first, second, peak;
    uint32_t low, high;
} Summary;

static Summary history[LIMIT + 1];

static Summary observe(Summary s, uint32_t x) {
    // Evaluate the weighted quadratic from the three *old* moments.
    uint32_t distance = s.second + x * x * s.mass - 2u * x * s.first;
    if (distance > s.peak) s.peak = distance;

    // The furthest preceding sample is an endpoint of its range.
    if (!s.mass) s.low = s.high = x;
    int lo = (int)x - (int)s.low;
    int hi = (int)x - (int)s.high;
    uint32_t weight = 1u + (uint32_t)(lo * lo > hi * hi ? lo * lo : hi * hi);
    s.mass += weight;
    s.first += weight * x;
    s.second += weight * x * x;
    if (x < s.low) s.low = x;
    if (x > s.high) s.high = x;
    return s;
}

int main(void) {
    char line[LIMIT + 3];
    while (fgets(line, sizeof line, stdin)) {
        size_t depth = 0;
        for (size_t i = 0; line[i] && line[i] != '\n' && line[i] != '\r'; ++i) {
            if (i == LIMIT) return 2;
            unsigned char c = (unsigned char)line[i];
            if (c == '-') {
                if (depth) --depth;
            } else if (c == '?') {
                printf("%" PRIu32 "\n", history[depth].peak);
            } else if ('0' <= c && c <= '9') {
                history[depth + 1] = observe(history[depth], (uint32_t)(c - '0'));
                ++depth;
            } else {
                return 2;
            }
        }
        printf("%" PRIu32 "\n", history[depth].peak);
    }
    return ferror(stdin) || fflush(stdout) == EOF;
}
