// Compiled as part of mm_search.py after the candidate kernel declarations.
#include <time.h>

typedef struct { U m, k, n; } Shape;
static U rng = 17;
static U draw(void) {
    rng ^= rng<<13; rng ^= rng>>17; rng ^= rng<<5; return rng;
}
static double stamp(void) {
    struct timespec t;
    if (clock_gettime(CLOCK_MONOTONIC, &t)) exit(2);
    return (double)t.tv_sec * 1e9 + t.tv_nsec;
}
static double value(void) {
    // Finite nonintegral operands of mixed signs. Reassociation and FMA
    // can both change the bit pattern, unlike on the arena's integer data.
    return ((int)(draw() & 65535)-32768) / 7919.0;
}
static void measure(Shape d, U rounds) {
    U m=d.m, k=d.k, n=d.n;
    F *a=malloc((m*k+1)*sizeof *a), *b=malloc((k*n+1)*sizeof *b);
    F *out=malloc((m*n+1)*sizeof *out), *ref=malloc((m*n+1)*sizeof *ref);
    if (!a || !b || !out || !ref) exit(2);
    for (U i=0;i<m*k;++i) a[i]=value();
    for (U i=0;i<k*n;++i) b[i]=value();
    for (U y=0;y<m;++y) for (U j=0;j<n;++j) {
        F acc=0;
        for (U p=0;p<k;++p) acc += a[y*k+p]*b[p*n+j];
        ref[y*n+j]=acc;
    }
    const U count=sizeof kernels/sizeof kernels[0];
    U indices[sizeof kernels/sizeof kernels[0]];
    for (U i=0;i<count;++i) {
        indices[i]=i;
        memset(out, 0xff, (m*n+1)*sizeof *out);
        out[m*n]=27;
        kernels[i].fn(out,a,b,m,k,n);
        if (memcmp(out,ref,m*n*sizeof *ref) || out[m*n]!=27) {
            fprintf(stderr,"%s mismatch on %ux%ux%u\n",kernels[i].name,m,k,n);
            exit(1);
        }
    }
    if (rounds) {
        const U reps=1+520000/(m*k*n);
        for (U r=0;r<rounds;++r) {
            for (U i=count;i>1;--i) {
                U j=draw()%i, t=indices[j]; indices[j]=indices[i-1]; indices[i-1]=t;
            }
            for (U i=0;i<count;++i) {
                Kernel kn=kernels[indices[i]];
                double start=stamp();
                for (U j=0;j<reps;++j) kn.fn(out,a,b,m,k,n);
                double ns=stamp()-start;
                if (memcmp(out,ref,m*n*sizeof *ref)) exit(1);
                printf("%ux%ux%u,%s,%u,%.2f\n",m,k,n,kn.name,r,ns/reps);
            }
        }
    }
    free(a); free(b); free(out); free(ref);
}
int main(int argc, char **argv) {
    for (U i=0;i<50;++i) {
        Shape d = {draw()%16,draw()%23,draw()%36};
        measure(d,0);
    }
    for (int i=1;i<argc;++i) {
        Shape d;
        if (sscanf(argv[i],"%ux%ux%u",&d.m,&d.k,&d.n)!=3 ||
            !d.m || !d.n || !d.k || d.m>512 || d.n>512 || d.k>512) return 2;
        measure(d,9);
    }
    return 0;
}
