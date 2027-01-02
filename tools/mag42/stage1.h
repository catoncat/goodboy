#ifndef MAG42_POLICY_H
#define MAG42_POLICY_H
#include "cycle.h"

// The caller supplies a proven recurrence. This function expresses a preference.
// The action rechecks its own domain. No access to program names or input files.
static inline int mag_prefer(unsigned mode, unsigned q, uint32_t n, uint64_t w,
                             uint32_t rev, uint32_t x, uint32_t a,
                             uint32_t b, uint32_t s) {
    (void)rev; (void)x;
    if (mode==0) return 0;
    if (mode==1) return n*100ull >= w*q;
    if (mode==2) return n >= q && (n>=w || w>65536 || (uint64_t)n*16<w);
    if (mode==3) {
        if (a!=1 || !s || s>=32 || !b || ((b>>s)<<s)!=b) return 0;
        uint32_t period=1u<<(32-__builtin_ctz(b));
        return n*100ull >= (uint64_t)period*q;
    }
    if (mode==9) return 1;
    return 0;
}

static inline int mag_try(unsigned mode, unsigned q, uint32_t *keys, uint32_t *ids,
                          uint32_t n, uint64_t width, uint32_t reverse,
                          uint32_t x, uint32_t a, uint32_t b, uint32_t shift,
                          uint32_t *result) {
    return mag_prefer(mode,q,n,width,reverse,x,a,b,shift) &&
        gb_cycle_rank(keys,ids,n,reverse,x,a,b,shift,result);
}
#endif
