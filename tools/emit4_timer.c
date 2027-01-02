// One translation per process. Exclude process startup but include output.
#if !defined(__APPLE__) && !defined(_POSIX_C_SOURCE)
#define _POSIX_C_SOURCE 200809L
#endif
#define GOODBOY_NATIVE
#include "frontend.c"
#include <time.h>
static double micros(void) {
    struct timespec t;
    if (clock_gettime(CLOCK_PROCESS_CPUTIME_ID,&t)!=0) abort();
    return (double)t.tv_sec*1000000+t.tv_nsec*.001;
}
int main(int argc,char **argv){
    double t=micros();
    int status=goodboy_translate(argc,argv,stdout);
    if (fflush(stdout)) return 1;
    fprintf(stderr,"%.3f\n",micros()-t);
    return status;
}
