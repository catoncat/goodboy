// Calibrate one decision in a running process, including feature and allocation cost.
#define _POSIX_C_SOURCE 200809L
#include <stdio.h>
#include <time.h>
#include <string.h>
#include "proven_rank.h"
#include "policy.h"

typedef struct { uint32_t n, width, rev, x, b, shift; } Case;
static volatile uint32_t sink;
static uint64_t tick(void) {
    struct timespec t;
    if (clock_gettime(CLOCK_PROCESS_CPUTIME_ID,&t)) abort();
    return (uint64_t)t.tv_sec*1000000000ull+t.tv_nsec;
}
static __attribute__((noinline)) uint32_t run(unsigned mode, unsigned q, Case c,
                                              uint32_t *k,uint32_t *p) {
    uint32_t end;
    if (mag_try(mode,q,k,p,c.n,c.width,c.rev,c.x,1,c.b,c.shift,&end)) return end;
    return rc_proven_affine(k,p,c.n,c.width,c.rev,c.x,1,c.b,c.shift);
}
int main(void) {
    unsigned id,n,power,step,start,rev,mode,q,round;
    uint32_t *data = calloc(4u<<20,sizeof *data);
    if (!data) return 1;
    uint32_t *k=data,*p=data+(1u<<20),*r=p+(1u<<20),*t=r+(1u<<20);
    while (scanf("%u%u%u%u%u%u%u%u%u",&id,&n,&power,&step,&start,&rev,&mode,&q,&round)==9) {
        if (power>30 || power<1 || !n || n>(1u<<20)) abort();
        unsigned s=32-power;
        Case c={n,1u<<power,rev,start<<s,step<<s,s};
        uint32_t expected=run(0,0,c,r,t);
        if (run(mode,q,c,k,p)!=expected || memcmp(k,r,4ull*n) || memcmp(p,t,4ull*n)) abort();
        unsigned reps=1+40000/n;
        uint64_t begin=tick();
        for (unsigned j=0;j<reps;++j) {
            uint32_t end=run(mode,q,c,k,p);
            sink+=end+p[j%n]+k[(j*7)%n];
        }
        uint64_t elapsed=tick()-begin;
        printf("%u %u %u %u %llu %u\n",round,id,mode,q,(unsigned long long)elapsed,reps);
    }
    free(data);
    return ferror(stdin);
}
