#include <stdio.h>
#include <time.h>
#include "contract.h"
#include "gp_d.h"

static uint32_t truth(int t,const uint32_t *p){
    uint32_t x=p[0],y=p[1],z=p[2],w=p[3];
    switch(t){
    case 0:return 11*x-27*y+z*9+w+37;
    case 1:return x*x+3*x*y-5*y+4;
    case 2:return x*4+(y<9?0:13);
    case 3:return x<11?y*3+1:x+2*y;
    case 4:return (x%5)*7+y/3;
    case 5:return x<y?y-x:x-y;
    case 6:return ((3*x+7)%13);
    case 7:return (x^y)+3*z+2;
    case 8:return x<y?x*2+1:y*3+4;
    case 9:return (x+y)%7;
    case 10:return (x&5)^3;
    case 11:return (x/3)%4;
    case 12:return (x<4?7:x<18?13:23)+2*y;
    case 13:return (x*y)%9;
    case 15:return (3*x+5*y+2)%11;
    case 16:return x+y<27?x+y:27;
    default:return (x*x*3u+1u)^(y*17u+z);
    }
}
static uint32_t run(const GbGuess *g,const uint32_t *x){
    uint32_t u[160]={0};
    for(int i=0;i<g->n;i++){
        GbNode t=g->node[i];
        uint32_t a=u[t.a],b=u[t.b];
        switch(t.op){
        case GP_ARG:u[i]=x[t.imm];break;
        case GP_LIT:u[i]=t.imm;break;
        case GP_ADD:u[i]=a+b;break;
        case GP_SUB:u[i]=a-b;break;
        case GP_MUL:u[i]=a*b;break;
        case GP_MOD:u[i]=a%b;break;
        case GP_DIV:u[i]=a/b;break;
        case GP_AND:u[i]=a&b;break;
        case GP_OR:u[i]=a|b;break;
        case GP_XOR:u[i]=a^b;break;
        case GP_LT:u[i]=a<b;break;
        case GP_EQ:u[i]=a==b;break;
        case GP_IF:u[i]=a?b:u[t.c];break;
        default:abort();
        }
    }
    return u[g->n-1];
}
static void point(const GbFacts *f,int i,uint32_t *p){
    for(int a=0;a<4;a++){p[a]=i%f->dim[a];i/=f->dim[a];}
}
static void validate(const GbGuess *g,int d){
    if(g->n<1 || g->n>160)abort();
    int used[160]={0};
    used[g->n-1]=1;
    for(int i=g->n-1;i>=0;i--){
        GbNode t=g->node[i];
        if(!used[i] || t.op<GP_LIT || t.op>GP_IF)abort();
        if(t.op==GP_ARG && t.imm>=(uint32_t)d)abort();
        if(t.op<=GP_ARG)continue;
        if(t.a<0 || t.a>=i || t.b<0 || t.b>=i)abort();
        used[t.a]=used[t.b]=1;
        if(t.op==GP_DIV || t.op==GP_MOD){
            if(g->node[t.b].op!=GP_LIT || !g->node[t.b].imm)abort();
        }
        if(t.op==GP_IF){
            if(t.c<0 || t.c>=i)abort();
            used[t.c]=1;
        }
    }
}
int main(void){
    uint32_t x[96][4],y[96];
    int calls=0,hits=0;
    clock_t sum=0,max=0;
    for(int t=0;t<17;t++){
        GbFacts f={2,899,6,{31,29,1,1},(const uint32_t (*)[4])x,y};
        if(!t || t==7 || t==14)f=(GbFacts){4,4096,6,{8,8,8,8},(const uint32_t (*)[4])x,y};
        for(int i=0;i<f.n;i++){
            point(&f,(47+i*157)%f.total,x[i]);y[i]=truth(t,x[i]);
        }
        int solved=0;
        GbGuess g;
        while(f.n<=40){
            g.n=0;
            clock_t start=clock();
            int ok=gp_d(&f,&g);
            clock_t elapsed=clock()-start;
            calls++;sum+=elapsed;if(max<elapsed)max=elapsed;
            if(!ok)break;
            validate(&g,f.arity);
            for(int i=0;i<f.n;i++)if(run(&g,x[i])!=y[i])abort();
            int i;
            for(i=0;i<f.total;i++){
                point(&f,i,x[f.n]);y[f.n]=truth(t,x[f.n]);
                if(run(&g,x[f.n])!=y[f.n])break;
            }
            if(i==f.total){solved=1;hits++;break;}
            f.n++;
        }
        printf("%2d  %s  facts=%d nodes=%d\n",t,solved?"pass":"miss",f.n,g.n);
    }
    printf("%d/17, %d calls, CPU mean %.1f us peak %.1f us\n",hits,calls,1e6*sum/CLOCKS_PER_SEC/calls,1e6*max/CLOCKS_PER_SEC);
    return 0;
}
