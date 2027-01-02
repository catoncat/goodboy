#include <errno.h>
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

typedef int64_t I;
typedef struct { I x, y; } Pair;
static I mag(I a) { return a < 0 ? -a : a; }
static I hi(I a, I b) { return a > b ? a : b; }
static I lo(I a, I b) { return a < b ? a : b; }

static I value(int task, I x, I y) {
    I a = mag(x), b = mag(y);
    switch (task) {
    // Manhattan distance from a unit half-length horizontal loading dock.
    case 201: return b + hi(0, a - 1);
    // Shortest open route from zero that visits both street numbers.
    case 202: return lo(a,b) + mag(x-y);
    // At least one order is mandatory. Adding the second costs one unit.
    case 203: return hi(x,y) + hi(0,lo(x,y)-1);
    // One compulsory transfer. Maximize the smaller resulting balance.
    case 204: return hi(lo(x-1,y+1),lo(x+1,y-1));
    // Shared integer waypoints of the two routes starting at zero.
    case 205: return 1 + hi(0,lo(x,y)) - lo(0,hi(x,y));
    // Maximum drawdown from any preceding high in the path 0, x, y.
    case 206: return hi(hi(0,0-x),hi(0,x)-y);
    // Squared displacement along axes meeting at sixty degrees.
    case 207: return x*(x+y) + y*y;
    // Number of primitive lattice steps along the displacement.
    case 208:
        while (b) { I r = a % b; a = b; b = r; }
        return a;
    // Index of the concentric unit-width band.
    case 209: {
        I r = 0;
        while ((r+1)*(r+1) <= a*a+b*b) ++r;
        return r;
    }
    // Ascending unit charges for crossing each successive boundary.
    case 210: {
        I distance = mag(y-x);
        return distance*(distance+1)/2;
    }
    // Active carry stages in the binary addition of the two magnitudes.
    case 211: {
        I carry = 0, count = 0;
        while (a || b) {
            carry = ((a & 1) + (b & 1) + carry) >> 1;
            count += carry;
            a >>= 1;
            b >>= 1;
        }
        return count;
    }
    // Shortest grid routes. The largest partial product fits in int64_t
    // throughout the full input domain, before each exact division.
    case 212: {
        I routes = 1;
        for (I i = 1; i <= lo(a,b); ++i) routes = routes * (hi(a,b)+i) / i;
        return routes;
    }
    default: abort();
    }
}

static uint64_t stream;
static I draw(I first, I last) {
    stream = stream * UINT64_C(2862933555777941757) + UINT64_C(3037000493);
    return first + (I)((stream >> 32) % (uint64_t)(last-first+1));
}
static I sign(void) { return draw(0,1) ? 1 : -1; }

static Pair initial(unsigned i) {
    I low = draw(2,5);
    I high = draw(8,12);
    switch (i) {
    case 0: return (Pair){0, high};
    case 1: return (Pair){-high, 0};
    case 2: return (Pair){low, low};
    case 3: return (Pair){-low, -low};
    case 4: return (Pair){1, high};
    case 5: return (Pair){high, 1};
    case 6: return (Pair){-high, -low};
    case 7: return (Pair){-low, -high};
    case 8: return (Pair){high, -low};
    case 9: return (Pair){low, -high};
    case 10: return (Pair){-high, low};
    default: return (Pair){-low, high};
    }
}

static Pair unseen(unsigned i) {
    if (i == 12) return (Pair){28,28};
    if (i == 13) return (Pair){-28,-28};
    if (i == 14) return (Pair){0,0};
    I x = draw(-28,28);
    I y = draw(-28,28);
    switch (i % 4) {
    case 1: {
        I radius = draw(22,28);
        x = draw(-radius,radius);
        y = sign() * (radius-mag(x));
        break;
    }
    case 2: x = 4*draw(-7,7); y = 4*draw(-7,7); break;
    case 3: x = sign()*draw(13,28); break;
    }
    return (Pair){x,y};
}

int main(int argc, char **argv) {
    if (argc != 3) return 2;
    char *end;
    errno = 0;
    long task = strtol(argv[1], &end, 10);
    if (errno || end == argv[1] || *end || task < 201 || task > 212) return 2;
    errno = 0;
    uintmax_t seed = strtoumax(argv[2], &end, 10);
    if (errno || end == argv[2] || *end || seed > UINT64_MAX) return 2;
    stream = (uint64_t)seed ^ ((uint64_t)task * UINT64_C(9650029242287828579));
    unsigned char used[57][57] = {{0}};
    for (unsigned i = 0; i < 128; ++i) {
        Pair p;
        do {
            p = i < 12 ? initial(i) : unseen(i);
        } while (used[p.x+28][p.y+28]);
        used[p.x+28][p.y+28] = 1;
        if (printf("%" PRId64 " %" PRId64 " %" PRId64 "\n",
                   p.x, p.y, value((int)task,p.x,p.y)) < 0) return 1;
    }
    return fflush(stdout) == EOF;
}
