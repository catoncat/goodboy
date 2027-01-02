#include "contract.h"
#include "gp_e.h"
#include <stdio.h>
#include <time.h>
#include <assert.h>

static uint32_t eval(const GbGuess *g,const uint32_t *x){
    uint32_t z[160]={0};
    assert(g->n>0 && g->n<=160);
    for(int i=0;i<g->n;i++) {
        GbNode t=g->node[i];
        assert(t.op<GP_ADD || (t.a>=0 && t.a<i && t.b>=0 && t.b<i));
        assert(t.op!=GP_IF || (t.c>=0 && t.c<i));
        uint32_t a=z[t.a],b=z[t.b];
        switch(t.op) {
        case GP_ARG: assert(t.imm<4); z[i]=x[t.imm];break;
        case GP_LIT: z[i]=t.imm;break;
        case GP_ADD: z[i]=a+b;break;
        case GP_SUB: z[i]=a-b;break;
        case GP_MUL: z[i]=a*b;break;
        case GP_AND: z[i]=a&b;break;
        case GP_OR: z[i]=a|b;break;
        case GP_XOR: z[i]=a^b;break;
        case GP_DIV: assert(b && g->node[t.b].op==GP_LIT);z[i]=a/b;break;
        case GP_MOD: assert(b && g->node[t.b].op==GP_LIT);z[i]=a%b;break;
        case GP_SHR: assert(b<32 && g->node[t.b].op==GP_LIT);z[i]=a>>b;break;
        case GP_SHL: assert(b<32 && g->node[t.b].op==GP_LIT);z[i]=a<<b;break;
        case GP_EQ: z[i]=a==b;break;
        case GP_LT: z[i]=a<b;break;
        case GP_IF: z[i]=a?b:z[t.c];break;
        default: assert(0);
        }
    }
    return z[g->n-1];
}
static uint32_t oracle(int k,const uint32_t *x){
    uint32_t a=x[0],b=x[1],c=x[2],d=x[3];
    switch(k){
    case 0:return a*7-b*17+c*101+d+0xfffffffau;
    case 1:return a<6?b*5+3:b*5+14;
    case 2:return a*b+3*b+7;
    case 3:return (a%7)*5+b;
    case 4:return a<b?b-a:a-b;
    case 5:return ((a^b)&7)+2;
    case 6:return a<3?4:a<9?11:21;
    case 7:return (a+b)%5;
    case 8:return a*a+3*b*b+2*a*b-6*c;
    case 9:return a*3+(b&5)*7;
    case 10:return (a+b<13)?a+1:b*6;
    case 11:return a%2?b*3+1:b-11;
    case 12:return (a*3+5)%17;
    case 14:return (a^(a>>2))+b;
    case 15:return (a%5)+3*(b/5);
    case 16:return (3*a+7*b+2)%11;
    case 17:return (a+b)%2?b+7:a*3;
    default:return a*0x839152afu-0x32567318u;
    }
}
static void point(int p,const GbFacts *f,uint32_t *x){
    for(int i=0;i<4;i++){x[i]=p%f->dim[i];p/=(int)f->dim[i];}
}
int main(void){
    int solved=0,calls=0;
    clock_t elapsed=0,worst=0;
    for(int k=0;k<18;k++) {
        uint32_t x[96][4],y[96];
        GbFacts f={2,221,5,{17,13,1,1},(const uint32_t(*)[4])x,y};
        if(k==0 || k==8){f.arity=4;f.dim[2]=4;f.dim[3]=3;f.total*=12;}
        if(k==12 || k==13){f.arity=1;f.dim[1]=1;f.total=113;f.dim[0]=113;}
        for(int i=0;i<f.n;i++){point((i*47+9)%f.total,&f,x[i]);y[i]=oracle(k,x[i]);}
        for(;;){
            GbGuess g={0};
            clock_t start=clock();
            int ok=gp_e(&f,&g);
            clock_t dt=clock()-start;
            elapsed+=dt;if(dt>worst)worst=dt;
            ++calls;
            if(!ok){printf("%2d abstain at %d\n",k,f.n);break;}
            for(int i=0;i<f.n;i++)assert(eval(&g,x[i])==y[i]);
            int p;
            uint32_t u[4];
            for(p=0;p<f.total;p++){
                point(p,&f,u);
                if(eval(&g,u)!=oracle(k,u))break;
            }
            if(p==f.total){printf("%2d pass n=%d nodes=%d\n",k,f.n,g.n);++solved;break;}
            assert(f.n<96);
            memcpy(x[f.n],u,sizeof u);y[f.n++]=oracle(k,u);
        }
    }
    printf("%d/18 mean %.1f us max %.1f us\n",solved,1e6*elapsed/CLOCKS_PER_SEC/calls,1e6*worst/CLOCKS_PER_SEC);
    return solved!=18;
}
