#include "rc_fold.h"
#include <stdio.h>
#include <stdlib.h>

typedef uint32_t U;
static U total;
static U random_u32(void) {
    static U x=0xb5a19e31u;
    x ^= x<<13; x ^= x>>17; x ^= x<<5;
    return x;
}

static U argument(U *counter, U expected, U x) {
    if ((*counter)++ != expected) abort();
    return x;
}

static void check(U n, U initial, U factor, U salt) {
    U want=initial, original_n=n, step=0, calls=0, out=0xaadfc375u;
    for (U i=0; i<n; ++i) want=want*factor+((i*917636u)^(i*i)^salt);
    RC_FOLD_WITH(out, argument(&step,0,initial), argument(&step,1,n),
                 argument(&step,2,factor), j, value,
        U left=j*917636u, right=j*j;
        if (calls++ != j || out != 0xaadfc375u) abort();
        value=left^right^salt;
        // Mutating these bindings cannot change the captured arguments.
        n=0; factor=1; initial=0;
    );
    if (out!=want || step!=3 || calls!=original_n) abort();
    ++total;
}
int main(void) {
    const U values[]={0,1,31,49,2147483648u,UINT32_MAX};
    for (U n=0; n<65; ++n)
        for (U i=0; i<6; ++i)
            for (U j=0; j<6; ++j)
                check(n,values[i],values[j],random_u32());
    for (U i=0; i<512; ++i) {
        U n=random_u32()%10001, h=random_u32(), c=random_u32();
        check(n,h,c,random_u32());
    }
    // Starting from the destination itself is also well-defined.
    U h=7;
    RC_FOLD_WITH(h,h,3,2,j,val, val=j;);
    if (h!=60) return 1;
    printf("fold: %u producer checks and destination alias passed\n",total);
    return 0;
}
