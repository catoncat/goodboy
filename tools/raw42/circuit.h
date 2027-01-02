#ifndef GB_CIRCUIT_H
#define GB_CIRCUIT_H
#include "observe.h"

// A small writeable circuit. Bits in a row are driven by the input, not
// instruction destinations. Two banks retain set and toggle histories.
// A walk can feed an old row back into the address of the next burst.
static inline uint64_t gb_circuit(const uint32_t *k,uint32_t n,const uint32_t *c) {
    if (!n) return 0;
    uint64_t on[8]={0}, odd[8]={0}, acc=0, last=0;
    uint32_t state=0,prev=0;
    for (unsigned j=0;j<(c[0]&31u);j++) {
        uint32_t p=c[1]+c[2]*j;
        if (c[8]&1u) p+=state*0x9e3779b9u;
        p=(uint32_t)(((uint64_t)p*n)>>32);
        for (unsigned b=0;b<(c[3]&15u);b++) {
            uint32_t input=k[p];
            uint32_t z=(input^((c[8]&2u)?prev:0u))>>(c[4]&31u);
            prev=input;
            uint32_t id=z*c[5];
            unsigned addr=(id>>(c[6]&31u))&511u, row=addr>>6;
            uint64_t bit=1ull<<(addr&63u);
            uint64_t before=on[row];
            on[row]|=bit;
            odd[row]^=bit;
            switch (c[7]&7u) {
            case 0: acc+=!(before&bit);break;
            case 1: acc+=__builtin_popcountll(before^last);break;
            case 2: acc+=__builtin_popcountll(odd[row]);break;
            case 3: acc+=!(on[row]&last);break;
            case 4: acc+=__builtin_popcountll(on[row]);break;
            case 5: acc+=__builtin_popcountll(odd[row]&last);break;
            case 6: acc|=on[row];break;
            case 7: acc+=!((before|(before>>1)|(before<<1))&bit);break;
            }
            last=(c[8]&4u)?odd[row]:on[row];
            state=(uint32_t)(last^(last>>32));
            if (++p==n) p=0;
        }
    }
    return acc;
}
static inline uint64_t gb_eval(unsigned kind,const uint32_t *keys,uint32_t n,
                               uint64_t width,uint32_t varied,const uint32_t *c) {
    if (kind==1) return gb_named(keys,n,width,varied,c);
    if (kind==2) return gb_observe(keys,n,c);
    return gb_circuit(keys,n,c);
}

static inline unsigned gb_choose(unsigned kind,const uint32_t *keys,uint32_t n,
                                uint64_t width,uint32_t varied,const uint32_t *c,
                                uint64_t cut,unsigned inv) {
    unsigned base=kind>3?kind-3:kind;
    unsigned branch=(gb_eval(base,keys,n,width,varied,c)>cut)^inv;
    if (kind<=3) return branch;
    c+=16+20*branch;
    // Zero samples encode a constant leaf, including a pruned correction.
    if (!c[0]) return c[18]&1u;
    cut=c[16]|((uint64_t)c[17]<<32);
    return (gb_eval(base,keys,n,width,varied,c)>cut)^(c[18]&1u);
}
#endif
