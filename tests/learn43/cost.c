// Single-process CPU checkpoints. Reuse the frozen implementations verbatim.
#define main frozen_entry
#include "../../evidence/learn43/messages/k/receive.c"
#undef main
static void read_message(const char *path,int compact){
    grammar();
    FILE *f=fopen(path,"rb");if(!f)ob_fail("message");
    Chart t;int count;
    for(;;){
        if(compact){
            count=fgetc(f);if(count==EOF)break;
            if(count<1||count>ROWS)ob_fail("chart size");
        }else count=ROWS;
        int n=(int)fread(t,3,count,f);
        if(!compact&&!n)break;
        if(n!=count)ob_fail("short chart");
        for(int i=n;i<ROWS;i++)memcpy(t[i],t[i%n],3);
        learn(t,0);learn(t,1);
    }
    if(ferror(f)||fclose(f))ob_fail("read");
}
int main(int argc,char **argv){
    if(argc!=4)return 2;
    int limit=atoi(argv[2]),strong=!strcmp(argv[1],"strong");
    if(limit<16000||limit>48000)return 2;
    Memory m={0};
    if(strong){
        FILE *f=fopen(argv[3],"rb");
        if(!f||fread(&m,sizeof m,1,f)!=1||fclose(f))ob_fail("snapshot");
    }else read_message(argv[3],!strcmp(argv[1],"compact"));
    fprintf(stderr,"setup %ld\n",(long)(clock()*1000000.0/CLOCKS_PER_SEC));
    KSearch *e=calloc(1,sizeof *e);
    if(!e)ob_fail("oom");
    while(1){
        memset(e->terms,0,4*sizeof(KTerm));memset(e->slots,0,sizeof e->slots);
        e->tries=e->n=e->done=0;e->budget=limit;
        for(int i=0;i<4;i++)e->terms[i].expr[0]="xy01"[i];
        for(int j=0;j<12;j++){
            int n=scanf("%"SCNd64"%"SCNd64"%"SCNd64,e->terms[0].v+j,e->terms[1].v+j,e->goal.v+j);
            if(!j&&n==EOF){free(e);return 0;}
            if(n!=3)ob_fail("rows");
            e->terms[3].v[j]=1;
        }
        if(strong)query(&m,e);else solve(e);
        if(e->tries>limit)ob_fail("budget");
        if(e->done)k_valid(e->solution.expr);
        printf("%s %d %ld\n",e->done?e->solution.expr:"?",e->tries,(long)(clock()*1000000.0/CLOCKS_PER_SEC));
    }
}
