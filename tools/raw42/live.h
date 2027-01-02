#ifndef GB_LIVE_H
#define GB_LIVE_H
#include <stdint.h>
// Route and pass types are copied from the frozen solver.
@TYPES@
typedef struct {
    GBRoute plan;
    uint32_t base,covered;
    uint32_t bins[3][2048];
} GBWork;
enum { GB_WATCH=1,GB_DISCARD=2,GB_RESTART=3,GB_RESUME=4,GB_REPLAN=5 };
int gb_begin(GBWork *,const uint32_t *,uint32_t,unsigned);
void gb_expand(GBWork *,const uint32_t *,uint32_t,uint32_t,unsigned);
void gb_done(GBWork *,const uint32_t *,uint32_t,uint32_t *,uint32_t,unsigned);

static inline void gb_accept(GBWork *s,const uint32_t *keys,uint32_t i,uint32_t x,unsigned how) {
    if (__builtin_expect(((x^s->base)&~s->covered)!=0,0)) gb_expand(s,keys,i,x,how);
    if (how==GB_WATCH) return;
    GBPass *d=s->plan.lane;
    s->bins[0][(x>>d[0].from)&d[0].mask]++;
    if (s->plan.count>1) s->bins[1][(x>>d[1].from)&d[1].mask]++;
    if (s->plan.count>2) s->bins[2][(x>>d[2].from)&d[2].mask]++;
}
#endif
