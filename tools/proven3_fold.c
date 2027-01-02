// Independent follow-up. Compare reductions after the same four-lane
// generator and stable rank. No compiler feature depends on this probe.
#define _POSIX_C_SOURCE 200809L
#include "../runtime/proven_rank.h"
#include <time.h>
#include <stdio.h>
#include <string.h>
typedef uint32_t U;
static double micros(void) {
    struct timespec t;
    if (clock_gettime(CLOCK_MONOTONIC,&t)) exit(2);
    return t.tv_sec*1e6+t.tv_nsec*1e-3;
}

static U consume(U *ks, U *ids, U n, int arena, U k) {
    U init=arena?0:0x9e3779b9u;
    U h=init;
    U base=arena?31:137;
    U p=base*base;
    U q=p*p;
    U i=0, y=0,z=0,w=0;
    if (k==1) {
        h=0; y=init;
        for (; n-i>=2; i+=2) {
            U a=ids[i], b=ids[i+1];
            h=h*p+(arena?(a^ks[a]):ks[a]*(i+1)+a);
            y=y*p+(arena?(b^ks[b]):ks[b]*(i+2)+b);
        }
        h=h*base+y;
    }
    if (k==2) {
        h=0; w=init;
        for (; n-i>=4; i+=4) {
            U a=ids[i], b=ids[i+1], c=ids[i+2], d=ids[i+3];
            h=h*q+(arena?(a^ks[a]):ks[a]*(i+1)+a);
            y=y*q+(arena?(b^ks[b]):ks[b]*(i+2)+b);
            z=z*q+(arena?(c^ks[c]):ks[c]*(i+3)+c);
            w=w*q+(arena?(d^ks[d]):ks[d]*(i+4)+d);
        }
        h=((h*base+y)*base+z)*base+w;
    }
    if (k==3) {
        h=0; w=init;
        for (; i<n; ++i) {
            U a=ids[i];
            U next=h*q+(arena?(a^ks[a]):ks[a]*(i+1)+a);
            h=y; y=z; z=w; w=next;
        }
        return ((h*base+y)*base+z)*base+w;
    }
    if (arena) {
        for (;i<n;++i) h=h*31+(ids[i]^ks[ids[i]]);
    } else {
        for (;i<n;++i) h=h*137+ks[ids[i]]*(i+1)+ids[i];
    }
    return h;
}

static void study(const char *split, U n, U a, U b, U shift, U rounds) {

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
        U goal=consume(want,order,n,arena,0);
        U reps=1+32000/n;
        double t[4]={0};
        for (U p=0;p<8;++p) {
            U k=((p<4?p:7-p)+r)%4, end=0,h=0;
            double begin=micros();
            for (U j=0; j<reps; ++j) {
                end=s;
                RC_PROVEN_AFFINE(ks,ids,n,1ull<<(32-shift),rev,i,end,a,b,shift);
                h=consume(ks,ids,n,arena,k);
            }
            t[k]+=(micros()-begin)/(reps*2);
            if (h!=goal || end!=final || memcmp(ks,want,bytes) || memcmp(ids,order,bytes)) {
                fprintf(stderr,"mismatch: n=%u plan=%u seed=%u rev=%u\n",n,k,s,rev);
                exit(3);
            }
        }
        printf("%s,%u,%u,%u,%u,%u,%u,%08x,%.3f,%.3f,%.3f,%.3f\n",
               split,n,a,b,shift,rev,s,goal,t[0],t[1],t[2],t[3]);
    }
    free(ks);free(ids);free(want);free(order);
}

int main(void) {
    puts("split,n,a,b,shift,rev,seed,goal,one,two,four,rotate");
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
