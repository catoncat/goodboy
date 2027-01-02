// One C11 translation unit per experiment. Keep held-out cases outside it.
#include <inttypes.h>
#include <limits.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
static _Noreturn void ob_fail(const char *why) {fprintf(stderr,"%s\n",why);exit(2);}
#include "core.h"
#ifndef STRATEGY
#define STRATEGY "policy.h"
#endif
#include STRATEGY
_Static_assert(sizeof(Memory)<=65536,"persistent state exceeds 64 KiB");
int main(int argc,char **argv) {
    if(argc<2||argc>3) ob_fail("driver DB-or-- [SAVE]");
    Memory m={0};
    if(strcmp(argv[1],"-")) {
        FILE *f=fopen(argv[1],"rb");
        if(!f || fread(&m,sizeof m,1,f)!=1 || fgetc(f)!=EOF || fclose(f))ob_fail("bad snapshot");
    }
    for(;;) {
        KSearch *e=calloc(1,sizeof *e);if(!e)ob_fail("memory");
        int64_t x[12],y[12],z[12];
        e->budget=16000;e->mode=K_GROW;
        for(int j=0;j<4;j++)e->terms[j].expr[0]="xy01"[j];
        for(int i=0;i<12;i++){
            int r=scanf("%"SCNd64"%"SCNd64"%"SCNd64,x+i,y+i,z+i);
            if(!i&&r==EOF){free(e);goto finish;}
            if(r!=3)ob_fail("bad query");
            e->terms[0].v[i]=x[i];e->terms[1].v[i]=y[i];e->terms[3].v[i]=1;e->goal.v[i]=z[i];
        }
        clock_t t=clock();
        query(&m,e);
        long long us=(long long)((clock()-t)*1000000.0/CLOCKS_PER_SEC);
        if(e->tries<0||e->tries>16000||e->budget>16000)ob_fail("over budget");
        const char *answer=e->done?e->solution.expr:"?";
        if(e->done)k_valid(answer);
        printf("%s %d %lld\n",answer,e->tries,us);fflush(stdout);
        if(argc==3){
            int result;if(scanf("%d",&result)!=1||result<0||result>1)ob_fail("bad verdict");
            if(result&&!e->done)ob_fail("empty term credited");
            update(&m,answer,result,x,y,z);
        }
        free(e);
    }
finish:
    if(argc==3){
        FILE *f=fopen(argv[2],"wb");
        if(!f||fwrite(&m,sizeof m,1,f)!=1||fclose(f))ob_fail("save");
    }
    return 0;
}
