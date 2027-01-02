// Optional search provider for Goodboy derive. The validator remains in the compiler.
#define main original_experiment
#include "../../evidence/learn43/messages/k/receive.c"
#undef main
static const unsigned char message[]={
#include "small.inc"
};
int main(int argc,char **argv){
    int empty=argc==2&&!strcmp(argv[1],"--empty");
    if(argc!=1&&!empty)ob_fail("usage: goodboy-cards [--empty]");
    grammar();
    for(size_t i=0;!empty && i<sizeof message;){
        Chart t;unsigned n=message[i++];
        if(!n||n>ROWS||i+3*n>sizeof message)ob_fail("invalid chart");
        for(int j=0;j<ROWS;j++)memcpy(t[j],message+i+3*(j%n),3);
        i+=3*n;
        learn(t,0);learn(t,1);
    }
    KSearch *e=calloc(1,sizeof *e);
    if(!e)ob_fail("out of memory");
    for(;;){
        memset(e->terms,0,4*sizeof(KTerm));
        memset(e->slots,0,sizeof e->slots);
        e->tries=e->n=e->done=0;e->budget=16000;
        for(int i=0;i<4;i++)e->terms[i].expr[0]="xy01"[i];
        for(int j=0;j<12;j++){
            int64_t x,y,z;
            int got=scanf("%" SCNd64 "%" SCNd64 "%" SCNd64,&x,&y,&z);
            if(!j&&got==EOF){free(e);return ferror(stdin)!=0;}
            if(got!=3||x< -28||x>28||y< -28||y>28||z< -1000000000||z>1000000000)
                ob_fail("expected bounded observations");
            e->terms[0].v[j]=x;e->terms[1].v[j]=y;e->terms[3].v[j]=1;e->goal.v[j]=z;
        }
        solve(e);
        if(e->tries>16000)ob_fail("budget");
        if(e->done){
            k_valid(e->solution.expr);
            for(int j=0;j<12;j++){
                int ok=1;
                if(k_eval(e->solution.expr,e->terms[0].v[j],e->terms[1].v[j],&ok)!=e->goal.v[j]||!ok)
                    ob_fail("term failed observed rows");
            }
        }
        printf("%s %d\n",e->done?e->solution.expr:"?",e->tries);
        if(fflush(stdout))ob_fail("write");
    }
}
