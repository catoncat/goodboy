#ifndef GB_OBSERVE_H
#define GB_OBSERVE_H
#include <stdint.h>
#include <stddef.h>

// An instruction is three bytes: operator, left register, right register.
// Nothing takes an address from the candidate without reducing it modulo n.
// The result can only prefer one of two already legal orderings.
static inline uint32_t gb_op(uint32_t op,uint32_t x,uint32_t y) {
    switch (op) {
    case 0: return x^y;
    case 1: return x-y;
    case 2: return x+y;
    case 3: return x*y;
    case 4: return x|y;
    case 5: return x&y;
    case 6: return x>>(y&31);
    case 7: return x<<(y&31);
    case 8: return (uint32_t)__builtin_popcount(x);
    case 9: return x?(uint32_t)__builtin_clz(x):32;
    case 10: return x<y;
    case 11: return x>y?x:y;
    case 12: return ~x;
    case 13: return (x>>(y&31))|(x<<((0u-y)&31));
    case 14: return x?y:0;
    case 15: return (uint32_t)(((uint64_t)x*y)>>32);
    default: return x;
    }
}

static inline uint64_t gb_observe(const uint32_t *v,uint32_t n,const uint32_t *code) {
    if (!n) return 0;
    unsigned samples=code[0] & 127u, length=code[5]&7u;
    uint64_t acc=0;
    uint32_t state=code[4];
    for (uint32_t i=0;i<samples;i++) {
        uint32_t address=code[1]+code[2]*i;
        if (code[6]&1u) address+=state;
        uint32_t p=(uint32_t)(((uint64_t)address*n)>>32);
        uint32_t q=(uint32_t)(((uint64_t)p+code[3])%n);
        uint32_t r[15]={v[p],v[q],n,code[4],state,i,1u,(uint32_t)acc};
        for (unsigned j=0;j<length;j++) {
            uint32_t word=code[8+j];
            r[8+j]=gb_op(word&255u,r[((word>>8)&255u)%(8+j)],
                                   r[((word>>16)&255u)%(8+j)]);
        }
        state=r[7+length];
        switch (code[7]&3u) {
        case 0: acc+=state;break;
        case 1: acc|=state;break;
        case 2: if (acc<state) acc=state;break;
        default: acc^=state;
        }
    }
    return acc;
}

// Hand-selected signals. Give this control the exact width and varied bits
// already computed by the unmodified sort, at no extra scan cost.
static inline uint64_t gb_named(const uint32_t *v,uint32_t n,uint64_t width,
                               uint32_t varied,const uint32_t *c) {
    if (!n) return 0;
    unsigned samples=c[0]&127u;
    uint64_t up=0,jump=0,eq=0;
    uint32_t adjacent=0;
    for (uint32_t i=0;i<samples;i++) {
        uint32_t p=(uint32_t)(((uint64_t)(c[1]+c[2]*i)*n)>>32);
        uint32_t x=v[p],y=v[((uint64_t)p+c[3])%n];
        up+=x>y;
        jump+=x>y?x-y:y-x;
        eq+=x==y;
        adjacent+=((x>>10)!=(y>>10));
    }
    uint64_t named[]={n,width,width*256/n,up,jump,jump/n,eq,adjacent,
                      __builtin_popcount(varied),varied?(unsigned)__builtin_clz(varied):32,
                      jump/width,up*(width>>6)/n};
    return named[c[4]%12];
}
#endif
