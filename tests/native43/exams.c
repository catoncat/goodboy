#include <errno.h>
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

typedef int64_t I;
typedef struct { I x, y; } Pair;

static I high(I a, I b) { return a > b ? a : b; }
static I low(I a, I b) { return a < b ? a : b; }
static I mag(I a) { return a < 0 ? -a : a; }

static I answer(unsigned task, I x, I y) {
    switch (task) {
    case 101: return mag(x-y) + high(x+y, 0);
    case 102: return low(x+1, mag(x-y));
    case 103: return high(x*x, y) - mag(x);
    case 104: return mag(x*y) - mag(x-y);
    case 105: return (x+1)*(y+1) - low(x,y);
    case 106: return high(x*x, y*y) - low(x,y);
    case 107: return low(high(x,0), y) + mag(y);
    case 108: return low(x*x, y*y) + high(x,y);
    case 109: return mag(mag(x) - mag(y));
    case 110: return mag(x*x-y);
    case 111: return x*y + high(0-x,y);
    case 112: return high(0, mag(x+y)-1);
    case 113: return x * (x*y+1);
    case 114: return low(x,1-y);
    case 115: return high(x-mag(y),low(y,0));
    case 116: return low(x*y,high(x+y,1));
    default: abort();
    }
}

static uint64_t state;
static unsigned draw(unsigned n) {
    state = state * UINT64_C(6364136223846793005) + UINT64_C(1442695040888963407);
    return (unsigned)(state >> 32) % n;
}
static I span(I lo, I hi) { return lo + draw((unsigned)(hi-lo+1)); }
static I sign(void) { return draw(2) ? 1 : -1; }

static Pair training(unsigned i) {
    I small = span(1,5);
    I large = span(7,12);
    I v = span(1,11);
    switch (i) {
    case 0: return (Pair){small, large};
    case 1: return (Pair){large, small};
    case 2: return (Pair){-small,-large};
    case 3: return (Pair){-large,-small};
    case 4: return (Pair){large,-small};
    case 5: return (Pair){small,-large};
    case 6: return (Pair){-small,large};
    case 7: return (Pair){-large,small};
    case 8: return (Pair){0,v};
    case 9: return (Pair){sign()*v,0};
    case 10: v *= sign(); return (Pair){v,v};
    default: v *= sign(); return (Pair){v,-v};
    }
}

static Pair held_out(unsigned i) {
    if (i == 12) return (Pair){0,0};
    if (i == 13) return (Pair){-28,28};
    if (i == 14) return (Pair){28,-28};
    I x = span(-28,28);
    I y = span(-28,28);
    switch (i % 5) {
    case 0: x = span(-2,2); break;
    case 1: y = span(-2,2); break;
    case 2: y = x + span(-2,2); break;
    case 3: y = -x + span(-2,2); break;
    }
    return (Pair){x,high(-28,low(28,y))};
}

static int repeated(const Pair *pairs, unsigned n, Pair p) {
    for (unsigned i = 0; i < n; ++i)
        if (p.x == pairs[i].x && p.y == pairs[i].y) return 1;
    return 0;
}

int main(int argc, char **argv) {
    if (argc != 3) return 2;
    char *end;
    errno = 0;
    long task = strtol(argv[1], &end, 10);
    if (errno || end == argv[1] || *end || task < 101 || task > 116) return 2;
    errno = 0;
    uintmax_t seed = strtoumax(argv[2], &end, 10);
    if (errno || end == argv[2] || *end || seed > UINT64_MAX) return 2;
    state = (uint64_t)seed ^ (UINT64_C(11400714819323198485) * (unsigned)task);
    Pair pairs[128];
    for (unsigned i = 0; i < 128; ++i) {
        Pair p;
        do {
            p = i < 12 ? training(i) : held_out(i);
        } while (repeated(pairs,i,p));
        pairs[i] = p;
        if (printf("%" PRId64 " %" PRId64 " %" PRId64 "\n",
                   p.x, p.y, answer((unsigned)task,p.x,p.y)) < 0) return 1;
    }
    return fflush(stdout) == EOF;
}
