#include "contract.h"
#include "gp_b.h"
#include <stdio.h>
#include <time.h>
#include <assert.h>

static uint32_t truth(int t,uint32_t a,uint32_t b,uint32_t c) {
    switch(t) {
    case 0: return 7u-11*a+13*b+5*c;
    case 1: return a*a+3*a*b+b+1;
    case 2: return b*4+(a<6?0:11);
    case 3: return a<b?b-a:a-b;
    case 4: return a%5+7*(b/3);
    case 5: return (a+2*b+1)%7;
    case 6: return a<3?9:a<8?13:27;
    case 7: return (a^b)+c*2;
    case 8: return (a&5)^(b<<3);
    case 9: return (a+b)%5;
    case 10:return (a*a+a)/2;
    case 11:return a/3*11+a%3*2;
    case 12:return a<5?a*2+b:a+3*b+5;
    case 13:return a<b?a:b;
    case 14:return (a*23u+b*11u)^37u;
    default:return 0;
    }
}
static uint32_t run(const GbGuess *g,const uint32_t *x) {
    uint32_t v[160]={0};
    int used[160]={0};
    assert(g->n>0 && g->n<=160);
    for(int i=0;i<g->n;i++) {
        GbNode e=g->node[i];
        if(e.op>=GP_ADD) {
            assert(e.a>=0 && e.a<i && e.b>=0 && e.b<i);
            used[e.a]=used[e.b]=1;
            if(e.op==GP_IF) {assert(e.c>=0 && e.c<i); used[e.c]=1;}
            if(e.op==GP_DIV || e.op==GP_MOD) assert(g->node[e.b].op==GP_LIT && v[e.b]);
            if(e.op==GP_SHL || e.op==GP_SHR) assert(g->node[e.b].op==GP_LIT && v[e.b]<32);
        }
        uint32_t a=v[e.a],b=v[e.b];
        switch(e.op) {
        case GP_LIT:v[i]=e.imm;break;
        case GP_ARG:assert(e.imm<4); v[i]=x[e.imm];break;
        case GP_ADD:v[i]=a+b;break;
        case GP_SUB:v[i]=a-b;break;
        case GP_MUL:v[i]=a*b;break;
        case GP_XOR:v[i]=a^b;break;
        case GP_AND:v[i]=a&b;break;
        case GP_OR:v[i]=a|b;break;
        case GP_EQ:v[i]=a==b;break;
        case GP_LT:v[i]=a<b;break;
        case GP_IF:v[i]=a?b:v[e.c];break;
        case GP_MOD:v[i]=a%b;break;
        case GP_DIV:v[i]=a/b;break;
        case GP_SHL:v[i]=a<<b;break;
        case GP_SHR:v[i]=a>>b;break;
        default:assert(0);
        }
    }
    for(int i=0;i<g->n-1;i++) assert(used[i]);
    return v[g->n-1];
}

static int stress(void);
int main(void) {
    uint32_t x[96][4]={0},y[96];
    GbFacts f={3,13*9*5,0,{13,9,5,1},(const uint32_t (*)[4])x,y};
    int solved=0,calls=0;
    clock_t ticks=0;
    for(int t=0;t<15;t++) {
        int ok=0;
        f.n=0;
        GbGuess g={0};
        for(int i=0;i<6;i++) {
            unsigned r=(i*163+17)%585;
            x[i][0]=r%13; x[i][1]=r/13%9; x[i][2]=r/117;
            y[i]=truth(t,x[i][0],x[i][1],x[i][2]); f.n++;
        }
        for(;f.n<96;f.n++) {
            g.n=0;
            clock_t start=clock();
            int found=gp_b(&f,&g);
            ticks+=clock()-start; calls++;
            if(!found) break;
            for(int i=0;i<f.n;i++) if(run(&g,x[i])!=y[i]) {
                printf("INVALID case %d n=%d row=%d\n",t,f.n,i);return 1;
            }
            int i=0;
            for(;i<f.total;i++) {
                unsigned r=(i*251+7)%585;
                uint32_t *p=x[f.n];
                p[0]=r%13; p[1]=r/13%9; p[2]=r/117;
                y[f.n]=truth(t,p[0],p[1],p[2]);
                if(run(&g,p)!=y[f.n]) break;
            }
            if(i==f.total) { solved++;ok=1;break; }
        }
        printf("%2d %s n=%d nodes=%d\n",t,ok?"pass":"miss",f.n,g.n);
    }
    printf("%d/15 across %d calls, mean %.1f us\n",solved,calls,1e6*ticks/CLOCKS_PER_SEC/calls);
    return solved!=15 || stress();
}
static unsigned state=928;
static unsigned rn(void) {
    state=1664525*state+1013904223;
    return state;
}
static int stress(void) {
    uint32_t x[96][4],y[96];
    int trunc=0,nn=0;
    clock_t worst=0,mid=0;
    for(int r=0;r<500;r++) {
        int k=r%4+1;
        GbFacts f={k,4096,1+(int)(rn()%96),{1,1,1,1},(const uint32_t (*)[4])x,y};
        f.dim[0]=4096;
        for(int j=1;j<k;j++) { f.dim[0]/=8;f.dim[j]=8; }
        unsigned seed=rn(),step=rn()|1u;
        for(int i=0;i<f.n;i++) {
            unsigned v=(seed+i*step)%4096;
            for(int j=0;j<4;j++) {x[i][j]=v%f.dim[j];v/=f.dim[j];}
            unsigned a=x[i][0],b=x[i][1],c=x[i][2],d=x[i][3];
            switch((r/4)%7) {
            case 0:y[i]=rn();break;
            case 1:y[i]=a*0x80000000u+b*0xffffffffu+d*c+12;break;
            case 2:y[i]=a<5?b*d:a-c;break;
            case 3:y[i]=(a*17+b*19+d*7+6)%13;break;
            case 4:y[i]=(a+b)%5+(c+d)%3;break;
            case 5:y[i]=(a<20)+(a==2)*3+d;break;
            default:y[i]=(unsigned)(i>=f.n/2);
            }
        }
        GbGuess g={0};
        clock_t st=clock();
        int accept=gp_b(&f,&g);
        clock_t dt=clock()-st;
        if(worst<dt) worst=dt;
        mid+=dt;
        if(dt>CLOCKS_PER_SEC/1000) trunc++;
        if(accept) {
            nn++;
            for(int i=0;i<f.n;i++) if(run(&g,x[i])!=y[i]) {
                printf("bad r=%d n=%d i=%d\n",r,f.n,i);return 1;
            }
        }
    }
    printf("500 calls, accepted %d, >1ms %d, mean %.1f us worst %.1f us\n",nn,trunc,2e3*mid/CLOCKS_PER_SEC,1e6*worst/CLOCKS_PER_SEC);
    return 0;
}
