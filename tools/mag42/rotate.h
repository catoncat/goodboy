#ifndef MAG42_ROTATE_H
#define MAG42_ROTATE_H
#include <stdint.h>

// After discarding the invariant low bits, a step of +/-1 visits adjacent
// slots on a circle. Each run is monotone. No position table is needed.
static inline int gb_rotate_rank(uint32_t *keys,uint32_t *ids,uint32_t n,
                                uint32_t reverse,uint32_t x,uint32_t a,
                                uint32_t b,uint32_t s,uint32_t *end) {
    if (a!=1 || !s || s>=32 || !b || ((b>>s)<<s)!=b) return 0;
    uint32_t step=b & (0u-b);
    if (b!=step && 0u-b!=step) return 0;
    unsigned low=(unsigned)__builtin_ctz(step);
    uint32_t p=1u<<(32-low), origin=(x+b)>>low;
    int negative=b!=step;
    for (uint32_t i=0;i<n;i++) keys[i]=(x+(i+1)*b)>>s;
    if (n<=p) {
        uint32_t split=negative?origin+1:p-origin;
        if (split>n) split=n;
        if (negative) {
            for (uint32_t j=0;j<split;j++) ids[j]=split-1-j;
            for (uint32_t j=split;j<n;j++) ids[j]=n-1-(j-split);
        } else {
            for (uint32_t j=0;j<n-split;j++) ids[j]=j+split;
            for (uint32_t j=0;j<split;j++) ids[n-split+j]=j;
        }
    } else {
        uint32_t cycles=n>>(32-low), rem=n&(p-1);
        uint32_t delta=reverse?0u-p:p;
        for (uint32_t j=0;j<p;j++) {
            uint32_t first=(negative?origin-j:j-origin)&(p-1);
            uint32_t count=cycles+(first<rem);
            uint32_t id=reverse?first+(count-1)*p:first;
            do { *ids++=id; id+=delta; } while (--count);
        }
    }
    *end=x+n*b;
    return 1;
}
#endif
