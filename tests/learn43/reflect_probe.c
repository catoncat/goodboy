#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <limits.h>
#include <string.h>
static _Noreturn void ob_fail(const char *why){fprintf(stderr,"%s\n",why);exit(2);}
#include "core.h"
#include "experience.h"
#include "reflect.h"
int main(int argc,char **argv){
    EsMemory m={0};EProgram p={0};int runs=0,match=0;
    if(argc<3)return 1;
    if(strcmp(argv[1],"-")){
        FILE *f=fopen(argv[1],"rb");
        if(!f||fread(&m,sizeof m,1,f)!=1)ob_fail("state");fclose(f);
    }
    int steps=atoi(argv[2]);
    clock_t t=clock();
    if(steps)es_reflect(&m,&p,steps<0,abs(steps),argc==4?fopen(argv[3],"w"):NULL);
    fprintf(stderr,"prefix %d %d cpu_us %d\n",p.first,p.end,(int)((clock()-t)*1e6/CLOCKS_PER_SEC));
    for(;;){
        KSearch *e=es_engine();
        for(int i=0;i<12;i++)if(scanf("%"SCNd64"%"SCNd64"%"SCNd64,e->terms[0].v+i,e->terms[1].v+i,e->goal.v+i)!=3){free(e);goto end;}
        t=clock();es_query(&m,e,steps?&p:NULL,NULL);
        printf("%s %d %d\n",e->done?e->solution.expr:"?",e->tries,(int)((clock()-t)*1e6/CLOCKS_PER_SEC));
        if(p.end<=e->n){int i=0;for(;i<p.end;i++)if(strcmp(p.words[i],e->terms[i].expr))break;match+=i==p.end;}
        runs++;free(e);
    }
end:fprintf(stderr,"stem %d/%d\n",match,runs);
}
