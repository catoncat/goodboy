#ifndef GOODBOY_SHRINK_H
#define GOODBOY_SHRINK_H
#include "checked_runtime.h"

// The trial omits [lo,hi) from kept. The first trial omits nothing.
typedef struct {
    GbArray kept;
    U lo, hi, width;
    bool found;
} GbShrink;

static inline GbShrink gb_shrink_start(U n) {
    U *ids=rc_vector(n,sizeof *ids);
    for (U i=0;i<n;++i) ids[i]=i;
    return (GbShrink){.kept={ids,n}};
}

// A predicate can write through aliases and retain them past this trial.
static inline GbArray gb_shrink_sample(const GbShrink *s) {
    U *ids=s->kept.data;
    U tail=s->kept.size-s->hi, n=s->lo+tail;
    U *copy=rc_vector(n,sizeof *copy);
    memcpy(copy,ids,s->lo*sizeof *copy);
    memcpy(copy+s->lo,ids+s->hi,tail*sizeof *copy);
    return (GbArray){copy,n};
}

static inline bool gb_shrink_next(GbShrink *s,bool fails) {
    if (!s->found && !fails) { s->kept.size=0; return false; }
    if (fails) {
        if (s->found) {
            U *ids=s->kept.data;
            memmove(ids+s->lo,ids+s->hi,(s->kept.size-s->hi)*sizeof *ids);
            s->kept.size-=s->hi-s->lo;
        }
        s->found=true;
        // Restart even at width one. A later deletion can enable an earlier one.
        s->lo=0;
        U half=s->kept.size-s->kept.size/2;
        if (!s->width || s->width>half) s->width=half;
    } else if (s->hi<s->kept.size) {
        s->lo=s->hi;
    } else {
        s->lo=0;
        s->width/=2;
    }
    if (!s->width) return false;
    U remaining=s->kept.size-s->lo;
    s->hi=s->lo+(s->width<remaining?s->width:remaining);
    return true;
}
#endif
