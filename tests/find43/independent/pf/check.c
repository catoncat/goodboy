#include "contract.h"
#include "gp_f.h"
#include <assert.h>
#include <stdio.h>
#include <time.h>

static uint32_t run(const GbGuess *g,const uint32_t *x) {
    uint32_t v[160]={0};
    unsigned used[160]={0};
    assert(g->n>0 && g->n<=160);
    for(int i=0;i<g->n;i++) {
        GbNode t=g->node[i];
        if(t.op==GP_LIT) {v[i]=t.imm;continue;}
        if(t.op==GP_ARG) {assert(t.imm<4);v[i]=x[t.imm];continue;}
        assert((unsigned)t.a<(unsigned)i && (unsigned)t.b<(unsigned)i);
        used[t.a]=used[t.b]=1;
        uint32_t a=v[t.a],b=v[t.b];
        switch(t.op) {
        case GP_ADD:v[i]=a+b;break;
        case GP_SUB:v[i]=a-b;break;
        case GP_MUL:v[i]=a*b;break;
        case GP_AND:v[i]=a&b;break;
        case GP_OR:v[i]=a|b;break;
        case GP_XOR:v[i]=a^b;break;
        case GP_LT:v[i]=a<b;break;
        case GP_EQ:v[i]=a==b;break;
        case GP_DIV:case GP_MOD:
            assert(b && g->node[t.b].op==GP_LIT);
            v[i]=t.op==GP_MOD?a%b:a/b;break;
        case GP_IF:
            assert((unsigned)t.c<(unsigned)i);used[t.c]=1;
            v[i]=a?b:v[t.c];break;
        default:assert(0);
        }
    }
    for(int i=0;i<g->n-1;i++) assert(used[i]);
    return v[g->n-1];
}

static uint32_t truth(int t,uint32_t a,uint32_t b) {
    switch(t) {
    case 0:return a*11-b*4+1;
    case 1:return a*b+3*a-2;
    case 2:return b*2+(a<6?15:0);
    case 3:return 5*(a%7)+b;
    case 4:return a<6?2*b+1:5*b+7;
    case 5:return a<b?b-a:a-b;
    case 6:return a*3+(a%3)*4+5*(b%4);
    case 7:return (a+b)%11;
    case 8:return (a*b)%13;
    default:return (a^0xf03205abu);
    }
}
int main(void) {
    int passed=0;
    for(int t=0;t<10;t++) {
        uint32_t x[96][4]={{0}},y[96];
        GbFacts f={2,256,0,{16,16,1,1},(const uint32_t (*)[4])x,y};
        int seed[]={0,255,15,240,98};
        int ok=0;
        GbGuess g={0};
        for(int k=0;k<5;k++) {
            int v=seed[k];
            x[k][0]=v/16;x[k][1]=v%16;
            y[k]=truth(t,x[k][0],x[k][1]);f.n++;
        }
        clock_t start=clock();
        int calls=0;
        while(f.n<96) {
            g.n=0; calls++;
            if(!gp_f(&f,&g)) break;
            for(int k=0;k<f.n;k++) assert(run(&g,x[k])==y[k]);
            int i;
            for(i=0;i<256;i++) {
                unsigned v=(i*73+51)&255;
                uint32_t *z=x[f.n]; z[0]=v/16;z[1]=v%16;
                y[f.n]=truth(t,z[0],z[1]);
                if(run(&g,z)!=y[f.n]) {f.n++;break;}
            }
            if(i==256) {ok=1;break;}
        }
        printf("case %d %s rows=%d nodes=%d %.1f us/round incl. judge\n",t,
            ok?"pass":"abstain",f.n,g.n,1e6*(clock()-start)/CLOCKS_PER_SEC/calls);
        passed+=ok;
    }
    printf("%d/10\n",passed);
    return passed!=10;
}
