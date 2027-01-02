// Four algebraically equivalent producers and the previous checked producer.
// Keep all keys and indices. Verify both arrays and the final state per trial.
#define _POSIX_C_SOURCE 200809L
#include "../runtime/proven_rank.h"
#include <time.h>
#include <stdio.h>
#include <string.h>
typedef uint32_t U;
typedef U (*Plan)(U,U,U,U,U,U,U*,U*);

#define PRODUCE(expr) RC_PROVEN_RANK_WITH(ks,ids,n,1ull<<(32-sh),rev,i,val, expr; val=s>>sh;)
#define PROBE(name) static U name(U n,U s,U a,U b,U sh,U rev,U *ks,U *ids)
PROBE(legacy) {
    RcRank r=rc_rank_begin(ks,n,1ull<<(32-sh));
    for (U i=0; i<n; ++i) {
        s=s*a+b;
        rc_rank_put(&r,s>>sh);
    }
    rc_rank_finish(&r,ids,rev);
    return s;
}
PROBE(one) {
    PRODUCE(s=s*a+b);
    return s;
}
PROBE(two) {
    U a2=a*a, b2=b*(a+1), p=s*a+b;
    PRODUCE(U next=s*a2+b2; s=p; p=next);
    return s;
}
PROBE(four) {
    RC_PROVEN_AFFINE(ks,ids,n,1ull<<(32-sh),rev,i,s,a,b,sh);
    return s;
}
PROBE(eight) {
    U a2=a*a, a4=a2*a2, a8=a4*a4, b8=b*(a+1)*(a2+1)*(a4+1);
    U p=s*a+b, q=p*a+b, r=q*a+b, t=r*a+b, u=t*a+b, v=u*a+b, w=v*a+b;
    PRODUCE(U next=s*a8+b8; s=p; p=q; q=r; r=t; t=u; u=v; v=w; w=next);
    return s;
}

static double micros(void) {
    struct timespec t;
    if (clock_gettime(CLOCK_MONOTONIC,&t)) exit(2);
    return t.tv_sec*1e6+t.tv_nsec*1e-3;
}

static U consume(U *ks, U *ids, U n, int arena) {
    U h=0;
    if (arena) {
        for (U i=0;i<n;++i) h=h*31+(ids[i]^ks[ids[i]]);
    } else {
        for (U i=0;i<n;++i) h=h*137+ks[ids[i]]*(i+1)+ids[i];
    }
    return h;
}

static void study(const char *split, U n, U a, U b, U shift, U rounds) {
    Plan plans[]={legacy,one,two,four,eight};
    int arena=!strcmp(split,"public");
    size_t bytes=sizeof(U)*n;
    U *ks=malloc(bytes),*ids=malloc(bytes),*want=malloc(bytes),*order=malloc(bytes);
    if (!ks || !ids || !want || !order) exit(2);
    for (U rev=0; rev<2; ++rev) for (U r=0; r<rounds; ++r) {
        U s=arena ? 2774813107u+7919*r : n*3173903u+r*287293u+1;
        U final=s;
        for (U i=0; i<n; ++i) {
            final=final*a+b;
            want[i]=final>>shift;
        }
        rc_order(want,n,order,rev,RC_ORDER_AUTO);
        U goal=consume(want,order,n,arena);
        U reps=1+32000/n;
        double t[5]={0};
        for (U p=0;p<10;++p) {
            U k=((p<5?p:9-p)+r)%5, end=0,h=0;
            double begin=micros();
            for (U j=0; j<reps; ++j) {
                end=plans[k](n,s,a,b,shift,rev,ks,ids);
                h=consume(ks,ids,n,arena);
            }
            t[k]+=(micros()-begin)/(reps*2);
            if (h!=goal || end!=final || memcmp(ks,want,bytes) || memcmp(ids,order,bytes)) {
                fprintf(stderr,"mismatch: n=%u plan=%u seed=%u rev=%u\n",n,k,s,rev);
                exit(3);
            }
        }
        printf("%s,%u,%u,%u,%u,%u,%u,%08x,%.3f,%.3f,%.3f,%.3f,%.3f\n",
               split,n,a,b,shift,rev,s,goal,t[0],t[1],t[2],t[3],t[4]);
    }
    free(ks);free(ids);free(want);free(order);
}

int main(void) {
    puts("split,n,a,b,shift,rev,seed,goal,legacy,one,two,four,eight");
    study("train",4096,22695477,1,24,11);
    study("train",65536,1103515245,12345,20,11);
    study("train",75013,3141592653u,12345321,18,11);
    study("test",737,69069,362437,25,13);
    study("test",16381,214013,2531011,22,13);
    study("test",63031,134775813,1,17,13);
    study("test",120217,747796405,2891336453u,19,13);
    study("wrap",8193,1,1,21,5);
    study("wrap",9001,0,UINT32_MAX,19,5);
    study("wrap",8809,30064,757757,27,5);
    study("public",100000,1664525,1013904223,20,24);
    return 0;
}
