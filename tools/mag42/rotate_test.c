/* cc -std=c11 -O2 -Wall -Wextra -Werror tools/mag42/check.c -o /tmp/gb-cycle */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

#include "rotate.h"


typedef struct { uint32_t key, tie; } Row;
static int compare(const void *a, const void *b) {
    const Row *x = a, *y = b;
    if (x->key != y->key) return x->key < y->key ? -1 : 1;
    return (x->tie > y->tie) - (x->tie < y->tie);
}

static unsigned accepted, rejected;
static void check(uint32_t n, uint32_t x, uint32_t a, uint32_t b, uint32_t shift,
                  int expected) {
    size_t count = (size_t)n + 1;
    uint32_t *keys = malloc(count * sizeof *keys), *ids = malloc(count * sizeof *ids);
    Row *rows = malloc(count * sizeof *rows);
    if (!keys || !ids || !rows) abort();
    for (unsigned rev = 0; rev <= 1; ++rev) {
        uint32_t end = 42, y = x;
        for (size_t i = 0; i < count; ++i) keys[i] = ids[i] = 42;
        int ok = gb_rotate_rank(keys, ids, n, rev, x, a, b, shift, &end);
        if (ok != expected || keys[n] != 42 || ids[n] != 42) goto bad;
        if (!ok) {
            if (end != 42) goto bad;
            for (uint32_t i = 0; i < n; ++i)
                if (keys[i] != 42 || ids[i] != 42) goto bad;
            ++rejected;
            continue;
        }
        for (uint32_t i = 0; i < n; ++i) {
            y = y * a + b;
            rows[i] = (Row){ y >> shift, rev ? ~i : i };
            if (keys[i] != rows[i].key) goto bad;
        }
        if (end != y) goto bad;
        qsort(rows, n, sizeof *rows, compare);
        for (uint32_t i = 0; i < n; ++i)
            if (ids[i] != (rev ? ~rows[i].tie : rows[i].tie)) goto bad;
        ++accepted;
        continue;
bad:
        fprintf(stderr, "mismatch n=%u x=%u a=%u b=%u shift=%u rev=%u expected=%d\n",
                n, x, a, b, shift, rev, expected);
        exit(1);
    }
    free(rows);
    free(ids);
    free(keys);
}

int main(void) {
    unsigned powers[]={1,2,3,5,9,14,16,18,28,31};
    for (unsigned j=0;j<sizeof powers/sizeof *powers;j++) {
        unsigned s=32-powers[j];
        for (unsigned l=s;l<=31;l+=3) {
            uint32_t step=1u<<l,period=1u<<(32-l);
            uint32_t ns[]={0,1,2,3,13,37,period-1,period,period+1,period*2+1};
            for (unsigned k=0;k<sizeof ns/sizeof *ns;k++) {
                uint32_t n=ns[k], seed=(n+71u)*48271u;
                if (n>150000u) continue;
                check(n,seed,1,step,s,1);
                check(n,~seed,1,0u-step,s,1);
            }
        }
    }
    check(33,7,1,3u<<19,19,0);
    check(21,8,3,1u<<29,29,0);
    check(9,5,1,0,31,0);
    check(3,5,1,2,31,0);
    check(16,3,1,1,32,0);
    check(5,2,1,1,0,0);
    printf("PASS rotation: %u accepted, %u fallback\n",accepted,rejected);
}
