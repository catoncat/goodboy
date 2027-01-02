// Offline ablation. Only the source of the histogram changes. All variants
// materialize keys, the full index permutation and an ordered reduction.
#define _POSIX_C_SOURCE 200809L
#include "../runtime/order.h"
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

typedef uint32_t U;
typedef enum { RANDOM, HOT, CONSTANT, ASC, DESC, LATE, FRESH, ARENA } Shape;
typedef enum { ORIGINAL, CHECKED, FUSED } Plan;
typedef struct { U n, bits; Shape shape; } Case;
static const char *names[] = {"random","hot","constant","asc","desc","outlier","fresh","arena"};

static inline U key_at(Case c, U i, U *x) {
    U mask = (1u << c.bits)-1;
    if (c.shape == ARENA) {
        *x = *x * 1664525u + 1013904223u;
        return *x >> (32-c.bits);
    }
    *x ^= *x << 13; *x ^= *x >> 17; *x ^= *x << 5;
    switch (c.shape) {
    case HOT: return (*x & 7) ? 0 : (*x >> 3) & mask;
    case CONSTANT: return mask/2;
    case ASC: return (U)((uint64_t)i * (mask+1)/c.n);
    case DESC: return mask - (U)((uint64_t)i * (mask+1)/c.n);
    case LATE: return i+1 == c.n ? UINT32_MAX : *x & mask;
    case FRESH: return ((*x >> 10) * (i+7)) & mask;
    default: return *x & mask;
    }
}

static U consume(Case c, const U *keys, const U *ids) {
    if (c.shape == ARENA) {
        U h=0;
        for (U i=0;i<c.n;++i) h=h*31+(ids[i]^keys[ids[i]]);
        return h;
    }
    // Different initial state, multiplier, payload and dependence on position.
    U h=7459;
    for (U i=0;i<c.n;++i) h = h*131 + (keys[ids[i]] + 5*ids[i])*(i+1);
    return h;
}

static void scatter(U *bins, const U *keys, U *ids, U n, U width, U rev) {
    U offset=0;
    for (U k=0;k<width;++k) {
        U count=bins[k]; bins[k]=offset; offset+=count;
    }
    for (U i=0;i<n;++i) {
        U id=rev?n-1-i:i;
        ids[bins[keys[id]]++]=id;
    }
}

// The bound is only a hint here. A late violation never indexes outside
// the table and forces a complete ordinary sort of the generated keys.
static U run(Case c, U seed, U rev, Plan plan, U *restrict keys, U *restrict ids) {
    U width=1u << c.bits;
    if (width > 262144) plan=ORIGINAL;
    U *bins = plan==ORIGINAL ? NULL : calloc(width,sizeof *bins);
    if (plan!=ORIGINAL && !bins) exit(2);
    int valid = 1;
    if (plan==FUSED) {
        for (U i=0;i<c.n;++i) {
            U key=key_at(c,i,&seed);
            keys[i]=key;
            if (key < width) ++bins[key]; else valid=0;
        }
    } else {
        for (U i=0;i<c.n;++i) keys[i]=key_at(c,i,&seed);
        if (plan==CHECKED) {
            for (U i=0;i<c.n;++i) {
                if (keys[i] >= width) { valid=0; break; }
                ++bins[keys[i]];
            }
        }
    }
    if (bins && valid) scatter(bins,keys,ids,c.n,width,rev);
    else rc_order(keys,c.n,ids,rev,RC_ORDER_AUTO);
    free(bins);
    return consume(c,keys,ids);
}

static double clock_us(void) {
    struct timespec t;
    if (clock_gettime(CLOCK_MONOTONIC,&t)) exit(2);
    return t.tv_sec*1e6 + t.tv_nsec/1e3;
}

static void measure(const char *split, Case c, U rounds) {
    size_t size = (size_t)c.n * sizeof(U);
    U *keys=malloc(size), *ids=malloc(size), *ref=malloc(size);
    if (!keys || !ids || !ref) exit(2);
    for (U rev=0; rev<2; ++rev) for (U r=0; r<rounds; ++r) {
        U seed = c.shape == ARENA ? 2774813107u + 7919*r :
                 1 + (3238907u * r ^ (c.n * 98971u) ^ (c.bits * 19973u));
        U want=run(c,seed,rev,ORIGINAL,keys,ref);
        for (U i=0;i<c.n;++i) {
            U curr=ref[i], prev=i?ref[i-1]:curr;
            if (curr>=c.n || keys[prev]>keys[curr] ||
                (i && keys[prev]==keys[curr] && (rev ? prev<=curr : prev>=curr))) exit(3);
        }
        double total[3]={0};
        U batches = 1 + 40000 / c.n;
        for (U t=0;t<6;++t) {
            U p = ((t<3?t:5-t)+r)%3;
            double start=clock_us();
            U answer=0;
            for (U rep=0;rep<batches;++rep)
                answer=run(c,seed,rev,(Plan)p,keys,ids);
            total[p] += (clock_us()-start)/(2*batches);
            if (answer!=want || memcmp(ref,ids,size)) {
                fprintf(stderr,"disagreement: %s n=%u bits=%u rev=%u seed=%u plan=%u\n",
                        names[c.shape],c.n,c.bits,rev,seed,p);
                exit(1);
            }
        }
        printf("%s,%s,%u,%u,%u,%u,%08x,%.4f,%.4f,%.4f\n",split,names[c.shape],
               c.n,1u<<c.bits,rev,seed,want,total[0],total[1],total[2]);
    }
    free(ref); free(keys); free(ids);
}

int main(void) {
    puts("split,shape,n,width,reverse,seed,answer,original_us,checked_us,fused_us");
    U sizes[]={512,8192,65536}, bits[]={4,8,12,16};
    for (size_t i=0;i<3;++i) for (size_t j=0;j<4;++j) {
        measure("train",(Case){sizes[i],bits[j],RANDOM},9);
        measure("train",(Case){sizes[i],bits[j],HOT},9);
    }
    for (Shape kind=CONSTANT;kind<=LATE;++kind)
        measure("train",(Case){65536,12,kind},9);
    U unseen[]={1579,21113,92009}, widths[]={5,11,15};
    for (size_t i=0;i<3;++i) for (size_t j=0;j<3;++j) {
        measure("test",(Case){unseen[i],widths[j],FRESH},9);
        measure("test",(Case){unseen[i],widths[j],RANDOM},9);
    }
    measure("official",(Case){100000,12,ARENA},24);
}
