#ifndef GB_FORGE_H
#define GB_FORGE_H
#include <stdint.h>
#include <string.h>

// Per-input instructions. 'from' is the low bit; 'mask' is the local
// unsigned digit. Lanes are ordered low to high, with constant gaps allowed.
typedef struct { uint32_t from,mask; } GBPass;
typedef struct { GBPass lane[3]; unsigned count; } GBRoute;

static GBRoute gb_route(uint32_t varied, unsigned synth) {
    GBRoute p={0};
    if (!synth) {
        for (unsigned s=0;s<32;s+=11) {
            if ((varied>>s)&2047u) p.lane[p.count++]=(GBPass){s,2047};
        }
        return p;
    }
    // Shortest cover of the set bits. Each edge is one stable scatter.
    // Pay one pass first, then one unit for every histogram cell. Any mask
    // fits in three lanes, with at most 6144 cells, strictly below 8192.
    uint32_t bit[32],cost[33]={0},prev[33],len=0;
    for (uint32_t bits=varied;bits;bits&=bits-1) bit[len++]=(uint32_t)__builtin_ctz(bits);
    for (unsigned j=1;j<=len;j++) {
        cost[j]=UINT32_MAX;
        for (unsigned i=j;i>0;i--) {
            unsigned span=bit[j-1]-bit[i-1]+1;
            if (span>11) break;
            unsigned trial=cost[i-1]+8192u+(1u<<span);
            if (trial<cost[j]) { cost[j]=trial; prev[j]=i-1; }
        }
    }
    p.count=cost[len]/8192u;
    if (p.count>3) return (GBRoute){0};
    unsigned k=p.count;
    while (len && k) {
        unsigned i=prev[len],span=bit[len-1]-bit[i]+1;
        p.lane[--k]=(GBPass){bit[i],(1u<<span)-1u};
        len=i;
    }
    return p;
}

static int gb_valid(GBRoute p,uint32_t varied) {
    if (p.count>3 || !p.count) return 0;
    uint64_t mask=0;
    unsigned next=0;
    for (unsigned i=0;i<p.count;i++) {
        GBPass d=p.lane[i];
        if (d.from<next || d.from>31 || !d.mask || d.mask>2047 || (d.mask&(d.mask+1u))) return 0;
        next=d.from+32u-(unsigned)__builtin_clz(d.mask);
        mask|=(uint64_t)d.mask<<d.from;
    }
    return !(varied&~mask);
}
static inline unsigned gb_digit(GBPass d,uint32_t x) { return (x>>d.from)&d.mask; }

// mode 1/2/3: anchored lanes. 4/5/6: synthesize a route.
// Within each triple: serial histograms, shared scan, shared scan + carry.
static int gb_scatter(const uint32_t *keys,uint32_t n,uint32_t *ids,
                      uint32_t reverse,uint32_t varied,unsigned mode) {
    GBRoute p=gb_route(varied,mode>3);
    if (!gb_valid(p,varied)) return 0;
    const unsigned passes=p.count, fused=mode%3!=1;
    // One word carries the next bucket as well as its row number. Drop the
    // forwarding instruction if there is no proof that every index fits.
    const unsigned forward=passes>1 && mode%3==0 && n<=(1u<<21);
    uint32_t count[3][2048];
    uint32_t *tmp=passes>1?table(n):NULL;
    uint32_t *out=(passes&1)?ids:tmp;
    const uint32_t *in=NULL;
    for (unsigned i=0;i<passes;i++) memset(count[i],0,(p.lane[i].mask+1)*sizeof(uint32_t));
    if (fused) {
        for (uint32_t i=0;i<n;i++) {
            uint32_t x=keys[i];
            count[0][gb_digit(p.lane[0],x)]++;
            if (passes>1) count[1][gb_digit(p.lane[1],x)]++;
            if (passes>2) count[2][gb_digit(p.lane[2],x)]++;
        }
    }
    for (unsigned i=0;i<passes;i++) {
        GBPass d=p.lane[i];
        uint32_t *h=count[i];
        if (!fused) for (uint32_t j=0;j<n;j++) h[gb_digit(d,keys[j])]++;
        offsets(h,d.mask+1);
        if (forward && i+1==passes) {
            for (uint32_t j=0;j<n;j++) {
                uint32_t word=in[j];
                out[h[word>>21]++]=word&0x1fffffu;
            }
        } else if (forward && i+2==passes) {
            GBPass next=p.lane[i+1];
            for (uint32_t j=0;j<n;j++) {
                uint32_t id=in?in[j]:(reverse?n-1-j:j),x=keys[id];
                out[h[gb_digit(d,x)]++]=id|(gb_digit(next,x)<<21);
            }
        } else {
            for (uint32_t j=0;j<n;j++) {
                uint32_t id=in?in[j]:(reverse?n-1-j:j);
                out[h[gb_digit(d,keys[id])]++]=id;
            }
        }
        in=out;
        out=out==ids?tmp:ids;
    }
    free(tmp);
    return 1;
}
#endif
