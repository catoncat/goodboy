#define _POSIX_C_SOURCE 200809L
#include <time.h>
#include <stdint.h>
#include "circuit.h"
#include "order.h"

// Private to this single-threaded calibration executable.
#ifdef GB_FROZEN
#include "candidate.h"
#else
static const uint32_t *program;
static uint64_t threshold;
static unsigned family,left,right,flip;
#endif
static unsigned pick(const uint32_t *keys, uint32_t n, uint64_t width, uint32_t varied,
                     unsigned sorted, unsigned descending) {
    if (sorted || descending) return RC_ORDER_RUNS;
    if (!family) return width<=8ull*n?RC_ORDER_COUNT:n<=1536?RC_ORDER_INSERT:RC_ORDER_WIDE;
    return gb_choose(family,keys,n,width,varied,program,threshold,flip)?right:left;
}
#define RC_ORDER_RULE pick(keys,n,width,varied,sorted,descending)
#include "order.c"

#ifndef GB_FROZEN
static volatile uint64_t observed;
uint64_t score(const uint32_t *k,uint32_t n,uint64_t w,uint32_t varied,
               uint32_t kind,const uint32_t *c) {
    return gb_eval(kind,k,n,w,varied,c);
}
static uint64_t tick(void) {
    struct timespec t;
    if (clock_gettime(CLOCK_PROCESS_CPUTIME_ID,&t)) abort();
    return (uint64_t)t.tv_sec*1000000000ull+t.tv_nsec;
}
uint64_t probe(const uint32_t *k,uint32_t n,uint32_t *p,uint32_t rev,uint32_t fixed,
               uint32_t kind,uint32_t first,uint32_t second,const uint32_t *c,
               uint64_t cut,uint32_t inv,unsigned reps) {
    family=kind; left=first; right=second; program=c; threshold=cut; flip=inv;
    uint64_t start=tick();
    for (unsigned i=0;i<reps;i++) {
        rc_order(k,n,p,rev,fixed);
        if (n) observed+=p[i%n];
    }
    return tick()-start;
}
#endif
