// Test the split decision for different shapes with the same n*m.
#define _POSIX_C_SOURCE 200809L
#include "library.c"

typedef void (*Method)(Z*, const U*, U, const U*, U);
static void direct(Z *out, const U *a, U n, const U *b, U m) {
    memset(out,0,(n+m)*sizeof *out);
    add_rows(out,a,n,b,m);
}
static void padded(Z *out, const U *a, U n, const U *b, U m) {
    (void)n;
    convolution(out,a,m,b,m);
}
static void adaptive(Z *out, const U *a, U n, const U *b, U m) {
    convolution(out,a,n,b,m);
}
static double nanos(void) {
    struct timespec t;
    if (clock_gettime(CLOCK_PROCESS_CPUTIME_ID,&t)!=0) abort();
    return t.tv_sec*1e9+t.tv_nsec;
}
static void run_shape(U n,U m) {
    U a[1024]={0}, b[1024]={0}, seed=103u;
    Z out[2048], expected[2048]={0};
    Method methods[]={direct,padded,adaptive};
    const char *names[]={"direct","pad","adaptive"};
    for (U i=0;i<n;++i) a[i]=(seed=seed*1664525+1013904223)%BASE;
    for (U i=0;i<m;++i) b[i]=(seed=seed*1664525+1013904223)%BASE;
    for (U i=0;i<n;++i)
        for (U j=0;j<m;++j) expected[i+j]+=(Z)a[i]*b[j];
    U laps=128;
    for (U r=0;r<9;++r) {
        for (U p=0;p<3;++p) {
            U id=(p+r)%3;
            Method f=methods[id];
            double start=nanos();
            Z sum=0;
            for (U j=0;j<laps;++j) {
                a[0]^=1u;
                f(out,a,n,b,m);
                sum+=out[j%n];
            }
            double duration=nanos()-start;
            if (memcmp(expected,out,(n+m)*sizeof *out)) abort();
            printf("%u,%u,%u,%s,%.2f,%llu\n",n,m,r,names[id],duration/laps,(unsigned long long)sum);
        }
    }
}
int main(void) {
    puts("n,m,round,method,cpu_ns_per_convolution,checksum");
    run_shape(224,224);
    run_shape(112,448);
    run_shape(56,896);
    run_shape(32,32);
    return 0;
}
