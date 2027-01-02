#include <stdio.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
static void *take(size_t n) { void *p=malloc(n); if (!p) abort(); memset(p,0xcc,n); return p; }
#include "../../../compiler/decide_plan.h"
int main(void) {
    int nf, na, nq;
    while (scanf("%d%d%d", &nf,&na,&nq)==3) {
        int q[6],c[6];
        uint64_t act[12];
        for(int k=0;k<na;++k) {
            unsigned long long v;
            if(scanf("%llx", &v)!=1) return 1;
            act[k]=(uint64_t)v;
        }
        for(int k=0;k<nq;++k) {
            if(scanf("%d%d",q+k,c+k)!=2) return 2;
        }
        unsigned char *p=gb_decide_plan(nf,na,act,nq,q,c);
        size_t n=16u<<(2*nf);
        if(fwrite(p,1,n,stdout)!=n) return 3;
        free(p);
    }
    return 0;
}
