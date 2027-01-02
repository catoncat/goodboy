#ifndef GOODBOY_SIFT_H
#define GOODBOY_SIFT_H
#include "checked_runtime.h"

// The prefix contains the first counterexamples, in discovery order.
// Every other test remains in original order. No pair is tried twice.
typedef struct {
    U *order;
    U proposals, tests, candidate, index, prefix;
} GbSift;

static inline GbSift gb_sift_start(U proposals,U tests) {
    GbSift s={.proposals=proposals,.tests=tests};
    s.order=rc_vector(proposals?tests:0,sizeof(U));
    if (proposals) {
        for (U i=0;i<tests;i++) s.order[i]=i;
    }
    return s;
}

static inline void gb_sift_check(GbSift *s,bool pass) {
    if (pass) { ++s->index; return; }
    if (s->index>=s->prefix) {
        U *p=s->order+s->prefix, test=s->order[s->index];
        memmove(p+1,p,(s->index-s->prefix)*sizeof(U));
        *p=test;
        ++s->prefix;
    }
    ++s->candidate;
    s->index=0;
}
#endif
