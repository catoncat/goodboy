// Offline ablation only. Compare the current checked streaming rank, the new
// bounded lowering, forced fusion and an alternative with split histograms.
#define _POSIX_C_SOURCE 200809L
#include "../runtime/proven_rank.h"
#include <stdio.h>
#include <string.h>
#include <time.h>

typedef uint32_t U;
enum pattern { UNIFORM, HOT, UP, DOWN, CONST, SWITCH, LOCAL, GROUPED, MIX, BURST, BIAS, START_HOT, LATE_HOT, ARENA };
static const char *names[] = {"uniform","hot","up","down","constant","switch","local","grouped","mix","burst","bias","start_hot","late_hot","arena"};
typedef struct { U n, bits; enum pattern shape; } Sample;

static inline U produce(Sample c, U i, U *s) {
    U mask = (1u << c.bits)-1;
    if (c.shape == ARENA) {
        *s = *s * 1664525u + 1013904223u;
        return *s >> 20;
    }
    *s ^= *s << 13; *s ^= *s >> 17; *s ^= *s << 5;
    switch (c.shape) {
    case UP: return (U)((uint64_t)i * (mask+1)/c.n);
    case DOWN: return mask - (U)((uint64_t)i * (mask+1)/c.n);
    case CONST: return mask/3;
    case HOT: return (*s & 15) ? mask/3 : (*s>>4)&mask;
    case SWITCH: return i < 100 ? 0 : (*s & mask);
    case LOCAL: return ((i>>2) + (*s & 63)) & mask;
    case GROUPED: return ((i>>6)*31337u) & mask;
    case MIX: return ((*s>>8) * (i+3)) & mask;
    case BURST: return ((i/23)*5771u + (i/73)) & mask;
    case BIAS: return (*s%5) ? mask-1 : (*s>>11)&mask;
    case START_HOT: return (i<c.n/10 && (*s&15)) ? mask/2 : (*s>>4)&mask;
    case LATE_HOT: return (i>c.n/10 && (*s&15)) ? mask/2 : (*s>>4)&mask;
    default: return *s & mask;
    }
}

static U consume(Sample c, U *keys, U *ids) {
    U h=0;
    if (c.shape == ARENA) {
        for (U i=0; i<c.n; ++i) h=h*31 + (ids[i]^keys[ids[i]]);
    } else {
        h=107;
        for (U i=0; i<c.n; ++i) h=h*131 + (keys[ids[i]] + 17*ids[i])*(i+1);
    }
    return h;
}

static void stream(Sample c, U s, U rev, U *keys, U *ids) {
    RcRank r=rc_rank_begin(keys,c.n,1ull<<c.bits);
    for (U i=0; i<c.n; ++i) rc_rank_put(&r,produce(c,i,&s));
    rc_rank_finish(&r,ids,rev);
}
static void proof(Sample c, U s, U rev, U *keys, U *ids) {
    RC_PROVEN_RANK(keys,ids,c.n,1ull<<c.bits,rev,i,(produce(c,i,&s)));
}

// A direct producer keeps the public input generator branch out of
// both inner loops. The normal distribution probe uses a dynamic shape.
static void stream_lcg(Sample c, U s, U rev, U *keys, U *ids) {
    RcRank r=rc_rank_begin(keys,c.n,4096);
    for (U i=0; i<c.n; ++i) {
        s=s*1664525u+1013904223u;
        rc_rank_put(&r,s>>20);
    }
    rc_rank_finish(&r,ids,rev);
}

static void proof_lcg(Sample c, U s, U rev, U *keys, U *ids) {
    RC_PROVEN_RANK_WITH(keys,ids,c.n,4096,rev,i,key,
        s=s*1664525u+1013904223u;
        key=s>>20;
    );
}

// First attempt: remove per-key tests, retain the old 32-key observation.
static void guard(Sample c, U s, U rev, U *keys, U *ids) {
    RcRank r=rc_rank_begin(keys,c.n,1ull<<c.bits);
    U head=r.width ? RC_RANK_SAMPLE : 0;
    for (U i=0; i<head; ++i) keys[i]=produce(c,i,&s);
    if (head) rc_rank_probe(&r);
    if (r.bins) {
        for (U i=head; i<c.n; ++i) ++r.bins[keys[i]=produce(c,i,&s)];
        rc_proven_scatter(keys,ids,c.n,r.bins,r.width,rev);
    } else {
        for (U i=head; i<c.n; ++i) keys[i]=produce(c,i,&s);
        rc_order(keys,c.n,ids,rev,RC_ORDER_AUTO);
    }
}

static void eager(Sample c, U s, U rev, U *keys, U *ids) {
    U width=1u<<c.bits;
    U *bins=calloc(width,sizeof(U));
    if (!bins) exit(2);
    for (U i=0; i<c.n; ++i) ++bins[keys[i]=produce(c,i,&s)];
    rc_proven_scatter(keys,ids,c.n,bins,width,rev);
}

// Split the input at a fixed partition. Each bin stores the start of
// the first and second half in stable order. Scatter both in parallel.
static void split(Sample c, U s, U rev, U *keys, U *ids) {
    U width=1u<<c.bits;
    U *a=calloc(width*2,sizeof(U));
    if (!a) exit(2);
    U *b=a+width;
    U half=c.n/2, mid=rev ? c.n-half : half;
    U *first=rev ? b : a, *second=rev ? a : b;
    for (U i=0; i<mid; ++i) ++first[keys[i]=produce(c,i,&s)];
    for (U i=mid; i<c.n; ++i) ++second[keys[i]=produce(c,i,&s)];
    U total=0;
    for (U k=0; k<width; ++k) {
        U one=a[k], two=b[k];
        a[k]=total;
        b[k]=total+one;
        total+=one+two;
    }
    for (U i=0; i<half; ++i) {
        U x=rev?c.n-1-i:i, y=rev?c.n-1-half-i:half+i;
        ids[a[keys[x]]++]=x;
        ids[b[keys[y]]++]=y;
    }
    if (c.n&1) {
        U t=rev?0:c.n-1;
        ids[b[keys[t]]++]=t;
    }
    free(a);
}

// Split the scatter, not the histogram. The two ends of a key's interval
// approach each other as the two ends of the input are consumed.
static void inward(Sample c, U s, U rev, U *keys, U *ids) {
    U width=1u<<c.bits;
    U *a=calloc(width*2,sizeof(U));
    if (!a) exit(2);
    for (U i=0; i<c.n; ++i) ++a[keys[i]=produce(c,i,&s)];
    rc_proven_inward(keys,ids,c.n,a,width,rev);
}

static double micros(void) {
    struct timespec t;
    if (clock_gettime(CLOCK_MONOTONIC,&t)) exit(2);
    return t.tv_sec*1e6+t.tv_nsec*1e-3;
}

typedef void (*Plan)(Sample, U, U, U *, U *);
static void measure(const char *splitset, Sample c, U trials, U plans) {
    Plan runs[]={stream,proof,guard,eager,split,inward};
    if (c.shape==ARENA) {
        runs[0]=stream_lcg;
        runs[1]=proof_lcg;
    }
    size_t bytes=(size_t)c.n*sizeof(U);
    U *keys=malloc(bytes), *ids=malloc(bytes), *want=malloc(bytes), *order=malloc(bytes);
    if (!keys || !ids || !want || !order) exit(2);
    for (U rev=0; rev<2; ++rev) for (U r=0; r<trials; ++r) {
        U seed=c.shape==ARENA?2774813107u+7919*r:
               (c.n*71939u^c.bits*192031u^r*3251407u^c.shape*50291u)+1u;
        U s=seed;
        for (U i=0; i<c.n; ++i) want[i]=produce(c,i,&s);
        rc_order(want,c.n,order,rev,RC_ORDER_AUTO);
        U goal=consume(c,want,order);
        double us[6]={0};
        U reps=1+32000/c.n;
        for (U p=0; p<plans*2; ++p) {
            U k=((p<plans?p:plans*2-p-1)+r)%plans;
            U result=0;
            double start=micros();
            for (U q=0; q<reps; ++q) {
                runs[k](c,seed,rev,keys,ids);
                result=consume(c,keys,ids);
            }
            us[k]+=(micros()-start)/(reps*2);
            if (result!=goal || memcmp(keys,want,bytes) || memcmp(ids,order,bytes)) {
                fprintf(stderr,"bad keys or ids: plan=%u n=%u shape=%s seed=%u rev=%u\n",k,c.n,names[c.shape],seed,rev);
                exit(1);
            }
        }
        printf("%s,%s,%u,%u,%u,%u,%08x",splitset,names[c.shape],c.n,1u<<c.bits,rev,seed,goal);
        for (U k=0; k<plans; ++k) printf(",%.4f",us[k]);
        putchar('\n');
    }
    free(keys); free(ids); free(want); free(order);
}

int main(int argc, char **argv) {
    if (argc != 2) return 2;
    int train=!strcmp(argv[1],"train");
    printf("split,shape,n,width,reverse,seed,answer,stream,proof%s\n",train?",guard,eager,splitbins,inward":"");
    if (train) {
        const U sizes[]={1024,16384,65536}, bits[]={4,8,12,16};
        for (U i=0; i<3; ++i) for (U j=0; j<4; ++j) {
            measure("train",(Sample){sizes[i],bits[j],UNIFORM},5,6);
            measure("train",(Sample){sizes[i],bits[j],HOT},5,6);
        }
        for (U k=UP;k<=GROUPED;++k)
            measure("train",(Sample){65536,12,(enum pattern)k},5,6);
    } else if (!strcmp(argv[1],"test")) {
        const U sizes[]={317,4921,34007,89011}, bits[]={3,7,11,13,15};
        for (U i=0; i<4; ++i) for (U j=0; j<5; ++j) {
            measure("test",(Sample){sizes[i],bits[j],MIX},5,2);
            measure("test",(Sample){sizes[i],bits[j],UNIFORM},5,2);
        }
        for (U k=HOT;k<=GROUPED;++k)
            measure("test",(Sample){89011,13,(enum pattern)k},5,2);
        for (U k=BURST;k<=LATE_HOT;++k)
            measure("test",(Sample){47179,11,(enum pattern)k},7,2);
    } else if (!strcmp(argv[1],"arena")) {
        measure("official",(Sample){100000,12,ARENA},24,2);
    } else return 2;
    return 0;
}
