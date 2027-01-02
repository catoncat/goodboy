/*
 * cc -std=c11 -O2 tests/native43/course.c -o course
 * ./course ID SEED prints just x, y and f(x,y), in decimal, one row per line.
 * The first 12 rows are examples. The remaining 116 are held out.
 *
 * The numbered expressions are the answer key. Each stage interleaves
 * several families. No constants other than 0 and 1 occur in the targets.
 * mag, lo and hi denote absolute value, minimum and maximum.
 * On the integer grid [-3,3] x [-3,3], all 100 vectors of 49 outputs
 * are distinct. This small check supplies a witness for every pair.
 */
#include <errno.h>
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

typedef int64_t I;
static I mag(I x) { return x < 0 ? -x : x; }
static I lo(I x, I y) { return x < y ? x : y; }
static I hi(I x, I y) { return x > y ? x : y; }

static I target(int id, I x, I y) {
    switch (id) {
    /* 1-20. Elementary arithmetic, order and one-sided costs. */
    case  1: return x + y;
    case  2: return hi(x, y);
    case  3: return x * y;
    case  4: return x - y;
    case  5: return lo(x, y);
    case  6: return y - x;
    case  7: {
        /* One distance function, two equivalent definitions. */
        I distance = mag(x - y);
        I span = hi(x, y) - lo(x, y);
        if (distance != span) abort();
        return distance;
    }
    case  8: return hi(0, x + y);
    case  9: return x * x + y;
    case 10: return mag(x * y);
    case 11: return lo(hi(x, 0), y);
    case 12: return (x + 1) * y;
    case 13: return mag(x) + y;
    case 14: return hi(x * x, y);
    case 15: return x * x - y;
    case 16: return lo(x, y * y);
    case 17: return x * (y - 1);
    case 18: return mag(x + y);
    case 19: return hi(0, x - y);
    case 20: return lo(0, x + y);

    /* 21-40. Two transformed inputs, including the square and norm families. */
    case 21: return (x + y) * (x - y);
    case 22: return mag(x) + mag(y);
    case 23: return hi(x * x, y * y);
    case 24: return (x + 1) * (y + 1);
    case 25: return x * x + y * y;
    case 26: return hi(x, y) - lo(0, x);
    case 27: return (x - y) * (x - y);
    case 28: return lo(x * x, y * y);
    case 29: return (x - 1) * (y + 1);
    case 30: return mag(x) - mag(y);
    case 31: return hi(x + y, x * y);
    case 32: return (x + y) * (x + y);
    case 33: return lo(mag(x), mag(y));
    case 34: return x * y - (x + y);
    case 35: return hi(mag(x), mag(y));
    case 36: return lo(x + y, x - y);
    case 37: return (x + 1) * (y - 1);
    case 38: return hi(0, x) * hi(0, y);
    case 39: return mag(x * y - 1);
    case 40: return lo(x * y, x + y);

    /* 41-60. Offsets move the branch boundaries. Some inputs change roles. */
    case 41: return (x - 1) * (y - 1);
    case 42: return mag(x - y + 1);
    case 43: return hi(x * y, 0) - y;
    case 44: return mag(x + 1) + mag(y);
    case 45: return lo(hi(x, 1), y + 1);
    case 46: return (x + y) * (x - y + 1);
    case 47: return hi(x * x, y * y + 1);
    case 48: return mag(x * y + x);
    case 49: return lo(0, x - y) * (y + 1);
    case 50: return (x + 1) * (x + 1) - y;
    case 51: return lo(x * x + y, y * y);
    case 52: return hi(x, y) - lo(x - y, 0);
    case 53: return (x + y + 1) * (x - y);
    case 54: return hi(0, x + y - 1);
    case 55: return mag(x * x - y * y);
    case 56: return (x - y) * (x - y + 1);
    case 57: return lo(x, y) + hi(0, x * y);
    case 58: return mag(x) * (mag(y) + 1);
    case 59: return hi(x * x + y, y * y);
    case 60: return (x + y) * lo(x, y - 1);

    /* 61-80. Combine a piecewise choice with a second calculation. */
    case 61: return lo(x * x, y * y) + x * y;
    case 62: return mag(x + 1) - mag(y - 1);
    case 63: return hi(x + y, 0) * (x - y);
    case 64: return lo(hi(x, 0), y) + x * y;
    case 65: return (x - y) * (x + y) + x * y;
    case 66: return hi(x, y) - lo(x * y, x + y);
    case 67: return mag(x + y) + mag(x - y);
    case 68: return (x + 1) * (y + 1) - lo(x, y);
    case 69: return hi(x * y - x, y * y + 1);
    case 70: return lo(mag(x - 1), mag(y + 1));
    case 71: return (x - y) * (x - y) + x * y;
    case 72: return hi(x * x, y * y) - mag(x);
    case 73: return mag((x + 1) * (y + 1) - 1);
    case 74: return lo(x * x, y * y) - hi(x, y);
    case 75: return hi(0, x * y) + mag(x - y);
    case 76: return mag(x * x + y) + mag(y);
    case 77: return (x + y) * (hi(x, y) - lo(x, y));
    case 78: return lo(hi(x, 0), hi(y, 0)) * y;
    case 79: return mag(x * y) - hi(0, x + y);
    case 80: return hi(x * x - y, y * y - x);

    /* 81-100. At most five binary operations and six operations overall. */
    case 81: return (x + 1) * (x + 1) + y * y;
    case 82: return hi(mag(x + y), mag(x * y - 1));
    case 83: return lo((x - 1) * (x - 1), y * y);
    case 84: return (hi(x, 0) + 1) * (lo(y, 0) - 1);
    case 85: return mag((x - y) * (x - y) - x * y);
    case 86: return hi((x + 1) * (y - 1), x + y);
    case 87: return lo(x * x + y, y * y + x);
    case 88: return mag(x * y - x) + mag(y + 1);
    case 89: return (x + y) * (x - y) - hi(x, y);
    case 90: return hi(0, mag(x - y) - lo(x, y));
    case 91: return lo(hi(x + y, 0), mag(x * y));
    case 92: return hi(x * x, (y - 1) * (y - 1));
    case 93: return mag(x + 1) * mag(y - 1) + 1;
    case 94: return (x - y + 1) * (x - y - 1);
    case 95: return lo(x * y, hi(x, y)) - mag(x + y);
    case 96: return (x * x + y * y) * (x + y);
    case 97: return hi(mag(x - y), lo(x * x, y * y));
    case 98: return (x + 1) * (y + 1) + mag(x - y);
    case 99: return mag(x * x - y) * mag(y - 1);
    case 100: return hi(0, (x + y) * (x - y) - 1);
    default: abort();
    }
}

typedef struct { int x, y; } Pair;
enum { TRAIN = 12, TOTAL = 128, RADIUS = 28 };

static uint64_t draw(uint64_t *state) {
    uint64_t z = (*state += UINT64_C(0x9e3779b97f4a7c15));
    z = (z ^ (z >> 30)) * UINT64_C(0xbf58476d1ce4e5b9);
    z = (z ^ (z >> 27)) * UINT64_C(0x94d049bb133111eb);
    return z ^ (z >> 31);
}

static int pick(uint64_t *state, int low, int high) {
    return low + (int)(draw(state) % (unsigned)(high - low + 1));
}

static int signed_draw(uint64_t *state, int low, int high) {
    int value = pick(state, low, high);
    return (draw(state) & 1) ? value : -value;
}

/* Cover both operand orders in each quadrant. The remaining examples put
   points on the axes and both diagonals. Selection never evaluates f. */
static void examples(Pair *rows, uint64_t state) {
    for (int j = 0; j < 8; ++j) {
        int a = pick(&state, 1, 5), b = pick(&state, 6, 12);
        int x = (j & 1) ? b : a, y = (j & 1) ? a : b;
        rows[j] = (Pair){(j & 2) ? -x : x, (j & 4) ? -y : y};
    }
    /* Keep both signs on axis probes, even when the other rows are far
       from decision boundaries. Alternate which coordinate is positive. */
    int sign = (draw(&state) & 1) ? 1 : -1;
    rows[8] = (Pair){0, sign * pick(&state, 2, 5)};
    rows[9] = (Pair){-sign * pick(&state, 2, 5), 0};
    int same = signed_draw(&state, 1, 12);
    int opposite = signed_draw(&state, 1, 12);
    rows[10] = (Pair){same, same};
    rows[11] = (Pair){opposite, -opposite};
    for (int i = TRAIN - 1; i > 0; --i) {
        int j = pick(&state, 0, i);
        Pair tmp = rows[i]; rows[i] = rows[j]; rows[j] = tmp;
    }
}

/* An independent stream shifts toward wider values and probes near ties.
   Sampling without replacement keeps every held-out input new. */
static void validation(Pair *rows, uint64_t state) {
    unsigned char seen[2 * RADIUS + 1][2 * RADIUS + 1] = {{0}};
    for (int i = 0; i < TRAIN; ++i)
        seen[rows[i].x + RADIUS][rows[i].y + RADIUS] = 1;
    for (int i = TRAIN; i < TOTAL; ) {
        int x = pick(&state, -RADIUS, RADIUS);
        int y = pick(&state, -RADIUS, RADIUS);
        int j = i - TRAIN;
        if (j < 16) {
            x = signed_draw(&state, 13, 27);
            y = ((j & 1) ? x : -x) + pick(&state, -1, 1);
        } else if (j < 32) {
            if (j & 1) x = pick(&state, -1, 1);
            else y = pick(&state, -1, 1);
        } else if (j < 80) {
            if (j & 1) x = signed_draw(&state, 13, RADIUS);
            else y = signed_draw(&state, 13, RADIUS);
        }
        if (seen[x + RADIUS][y + RADIUS]) continue;
        seen[x + RADIUS][y + RADIUS] = 1;
        rows[i++] = (Pair){x, y};
    }
}

int main(int argc, char **argv) {
    if (argc != 3) return 2;
    char *end;
    errno = 0;
    long id = strtol(argv[1], &end, 10);
    if (errno || end == argv[1] || *end || id < 1 || id > 100) return 2;
    errno = 0;
    uint64_t seed = strtoull(argv[2], &end, 10);
    if (errno || end == argv[2] || *end) return 2;
    uint64_t key = seed ^ (UINT64_C(0xd6e8feb86659fd93) * (uint64_t)id);
    Pair rows[TOTAL];
    examples(rows, key ^ UINT64_C(0xc245f4b182fa8071));
    validation(rows, key ^ UINT64_C(0x702984b320ffbd71));
    for (int i = 0; i < TOTAL; ++i) {
        I x = rows[i].x, y = rows[i].y;
        if (printf("%" PRId64 " %" PRId64 " %" PRId64 "\n",
                   x, y, target((int)id, x, y)) < 0) return 1;
    }
    return fflush(stdout) != 0;
}
