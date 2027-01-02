#include <stdio.h>
#include <time.h>
#include <assert.h>
#include "contract.h"
#include "gp_a.h"

static uint32_t truth(int t,const uint32_t *x) {
    uint32_t a=x[0], b=x[1], c=x[2], d=x[3];
    switch(t) {
    case 0:return 7-a*13+b*9+c*4-d;
    case 1:return b*6+(a<5?0:27);
    case 2:return a<7?2*b+5:4*a-b;
    case 3:return (a%5)*7+3*(b/3)+2;
    case 4:return 4*a*b+2*a*a+3;
    case 5:return (a^b)^37;
    case 6:return (a+b)%7;
    case 7:return a>b?a-b:b-a;
    case 8:return a<4?2:a<11?7:22;
    case 9:return a*0x80000002u+b*0xfffffffbu+47;
    case 10:return a&173u;
    case 11:return a%5==2?b+9:c*2;
    case 12:return a==2 && b==7 && c==3 && d==5;
    default:return (a*a*54731u+b*1837u)^(a*101u+b*91u);
    }
}
static uint32_t run(const GbGuess *g,const uint32_t *x) {
    uint32_t v[160]={0};
    assert(g->n>0 && g->n<=160);
    for(int i=0;i<g->n;i++) {
        GbNode p=g->node[i];
        if(p.op>=GP_ADD) assert(p.a>=0 && p.a<i && p.b>=0 && p.b<i);
        uint32_t a=v[p.a],b=v[p.b];
        switch(p.op) {
        case GP_ARG: assert(p.imm<4); v[i]=x[p.imm]; break;
        case GP_LIT:v[i]=p.imm;break;
        case GP_ADD:v[i]=a+b;break;
        case GP_SUB:v[i]=a-b;break;
        case GP_MUL:v[i]=a*b;break;
        case GP_XOR:v[i]=a^b;break;
        case GP_OR:v[i]=a|b;break;
        case GP_AND:v[i]=a&b;break;
        case GP_DIV:case GP_MOD:
            assert(b && g->node[p.b].op==GP_LIT);
            v[i]=p.op==GP_DIV?a/b:a%b;break;
        case GP_LT:v[i]=a<b;break;
        case GP_EQ:v[i]=a==b;break;
        case GP_IF:assert(p.c>=0 && p.c<i);v[i]=a?b:v[p.c];break;
        default:assert(0);
        }
    }
    return v[g->n-1];
}
static void point(const GbFacts *f,int index,uint32_t *x) {
    for(int j=0;j<4;j++) { x[j]=index%f->dim[j]; index/=(int)f->dim[j]; }
}
int main(void) {
    for(int t=0;t<=13;t++) {
        uint32_t x[96][4],y[96];
        GbFacts f={2,256,6,{16,16,1,1},(const uint32_t (*)[4])x,y};
        if(t==0 || t==12) { f.arity=4; f.total=4096; for(int j=0;j<4;j++) f.dim[j]=8; }
        if(t==10) { f.arity=1; f.dim[0]=256; f.dim[1]=1; }
        if(t==11) { f.arity=3; f.total=2048; f.dim[2]=8; }
        if(t>=12) f.n=96;
        for(int i=0;i<f.n;i++) {
            point(&f,(i*83+i*i*2+7)%f.total,x[i]);
            if(t==12) point(&f,(331*i+37)%4096,x[i]);
            y[i]=truth(t,x[i]);
        }
        double us=0;
        int ok=0;
        GbGuess g;
        for(;;) {
            g.n=0;
            clock_t begin=clock();
            int found=gp_a(&f,&g);
            double dt=1e6*(clock()-begin)/CLOCKS_PER_SEC;
            if(dt>us) us=dt;
            if(!found) break;
            for(int r=0;r<f.n;r++) assert(run(&g,x[r])==y[r]);
            int live[160]={0};
            live[g.n-1]=1;
            for(int j=g.n-1;j>=0;j--) {
                GbNode p=g.node[j];
                assert(live[j]);
                if(p.op==GP_ARG) assert(p.imm<(unsigned)f.arity);
                if(p.op>=GP_ADD) live[p.a]=live[p.b]=1;
                if(p.op==GP_IF) live[p.c]=1;
            }
            int i;
            uint32_t q[4];
            for(i=0;i<f.total;i++) {
                point(&f,(i*151+3)%f.total,q);
                if(run(&g,q)!=truth(t,q)) break;
            }
            if(i==f.total) { ok=1; break; }
            if(f.n==96) break;
            memcpy(x[f.n],q,sizeof q);
            y[f.n++]=truth(t,q);
        }
        if(t<12) assert(ok);
        printf("%2d  %-7s  n=%d  nodes=%d  max=%.0f us\n",t,ok?"PASS":g.n?"limit":"abstain",f.n,g.n,us);
    }
    return 0;
}
