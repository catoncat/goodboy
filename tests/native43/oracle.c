// C11 differential oracle. Digits denote their own weights.
// cc -std=c11 -O2 oracle.c -o oracle
// ./oracle generate > inputs && ./oracle answers < inputs > expected
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

enum { SHORT = 7 };

static void fail(const char *reason) {
    fprintf(stderr, "oracle: %s\n", reason);
    exit(2);
}

static void enumerate(char *line, unsigned n) {
    static const char alphabet[] = "1234?-";
    line[n] = '\0';
    puts(line);
    if (n == SHORT) return;
    for (size_t j = 0; j < sizeof alphabet - 1; ++j) {
        line[n] = alphabet[j];
        enumerate(line, n + 1);
    }
}

static void repeat(int symbol, size_t n) {
    for (size_t i = 0; i < n; ++i) putchar(symbol);
}

static void generate(void) {
    char line[SHORT + 1];
    enumerate(line, 0);

    // For equal weights of four the total is 10*n*(n-1). Cross 2^32
    // in each direction, then undo past zero and start a new prefix.
    repeat('4', 20724);
    fputs("?4?-?4?", stdout);
    repeat('-', 20726);
    puts("?132?-?1?");
    puts("213?-?1?");

    // A long nonuniform history, partial rollback, replacement, complete
    // rollback. Probe on both sides of ordinary power-of-two boundaries.
    for (size_t i = 0; i < 65537; ++i) {
        if ((i & (i - 1)) == 0) putchar('?');
        putchar("1423"[i % 4]);
        if ((i & (i - 1)) == 0) putchar('?');
    }
    repeat('-', 32769);
    fputs("??", stdout);
    repeat('3', 32771);
    putchar('?');
    repeat('-', 65542);
    puts("??24");

    // A reproducible mix with many observations and interleaved pops.
    uint32_t r = 35417477;
    for (size_t i = 0; i < 160001; ++i) {
        r = r * UINT32_C(1664525) + UINT32_C(1013904223);
        putchar((r >> 29) < 3 ? '-' : '1' + (int)((r >> 21) & 3u));
        if (i % 509 == 0) putchar('?');
    }
    puts("??");
}

typedef struct {
    unsigned char *data;
    size_t n, cap;
    uint64_t mass, squares, indexed;
} History;

static void append(History *h, unsigned w) {
    if (h->n == h->cap) {
        if (h->cap > SIZE_MAX / 2) fail("history too large");
        h->cap = h->cap ? h->cap * 2 : 64;
        unsigned char *data = realloc(h->data, h->cap);
        if (!data) fail("out of memory");
        h->data = data;
    }
    h->mass += w;
    h->squares += w * w;
    h->indexed += (uint64_t)h->n * w;
    h->data[h->n++] = (unsigned char)w;
}

static void undo(History *h) {
    if (!h->n) return;
    unsigned w = h->data[--h->n];
    h->mass -= w;
    h->squares -= w * w;
    h->indexed -= (uint64_t)h->n * w;
}

static void observe(const History *h) {
    // Sum of cross products plus each weight times its number of successors.
    // The first numerator is even. Reduction modulo 2^64 before halving can
    // only change the quotient by a multiple of 2^63, preserving its low 32 bits.
    uint64_t products = (h->mass * h->mass - h->squares) / 2;
    uint64_t extras = (h->n ? h->n - 1 : 0) * h->mass - h->indexed;
    uint32_t answer = (uint32_t)(products + extras);
    if (h->n <= SHORT) {
        uint32_t pairs = 0;
        for (size_t j = 0; j < h->n; ++j)
            for (size_t i = 0; i < j; ++i)
                pairs += h->data[i] * (h->data[j] + 1u);
        if (pairs != answer) fail("ordered-pair and closed-form disagreement");
        answer = pairs;
    }
    printf("%" PRIu32 "\n", answer);
}

static void answers(void) {
    History h = {0};
    int ch, partial = 0;
    while ((ch = getchar()) != EOF) {
        if (ch == '\r' && (ch = getchar()) != '\n') fail("expected LF after CR");
        if (ch == '\n') {
            observe(&h);
            h.n = h.mass = h.squares = h.indexed = 0;
            partial = 0;
            continue;
        }
        partial = 1;
        if (ch == '?') observe(&h);
        else if (ch == '-') undo(&h);
        else if (ch >= '0' && ch <= '9') append(&h, (unsigned)(ch - '0'));
        else fail("expected a weight, '?' or '-'");
    }
    if (ferror(stdin)) fail("read failed");
    if (partial) observe(&h);
    free(h.data);
}

int main(int argc, char **argv) {
    if (argc == 2 && !strcmp(argv[1], "generate")) generate();
    else if (argc == 2 && !strcmp(argv[1], "answers")) answers();
    else fail("usage: oracle generate | oracle answers");
    if (fflush(stdout) || ferror(stdout)) fail("write failed");
    return 0;
}
