#include "contract.h"
#include "gp_c.h"
#include <stdio.h>
#include <assert.h>
#include <time.h>
static uint32_t truth(int t,uint32_t x,uint32_t y,uint32_t z){
    switch(t){
    case 0:return x*0xdeadbeefu-y*37+z*8+11;
    case 1:return x*x+5*x+17;
    case 2:return (x^y)+(z%3);
    case 3:return x<7?y*5:y*5+13;
    case 4:return y<4?x*7+1:x*3+2;
    case 5:return x>y?x-y:y-x;
    case 6:return (3*x+2)%11;
    case 7:return x<4?9:x<11?2:5;
    case 8:return x*y+z*3;
    case 9:return (x^(x>>2))&7;
    case 10:return (x%3==1)?y+2:z*5;
    default:return (x+y)%5;
    }
}
static uint32_t run(const GbGuess *g,const uint32_t *x){
    uint32_t v[160];int used[160]={0};
    assert(g->n>0 && g->n<=160);
    for(int i=0;i<g->n;i++){
        GbNode p=g->node[i];
        if(p.op==GP_LIT){v[i]=p.imm;continue;}
        if(p.op==GP_ARG){assert(p.imm<4);v[i]=x[p.imm];continue;}
        assert(p.a>=0 && p.a<i && p.b>=0 && p.b<i);
        used[p.a]=used[p.b]=1;
        uint32_t a=v[p.a],b=v[p.b];
        switch(p.op){
        case GP_ADD:v[i]=a+b;break;
        case GP_SUB:v[i]=a-b;break;
        case GP_MUL:v[i]=a*b;break;
        case GP_AND:v[i]=a&b;break;
        case GP_OR:v[i]=a|b;break;
        case GP_XOR:v[i]=a^b;break;
        case GP_SHL:case GP_SHR:assert(g->node[p.b].op==GP_LIT && b<32);v[i]=p.op==GP_SHL?a<<b:a>>b;break;
        case GP_MOD:case GP_DIV:assert(g->node[p.b].op==GP_LIT && b);v[i]=p.op==GP_MOD?a%b:a/b;break;
        case GP_EQ:v[i]=a==b;break;
        case GP_LT:v[i]=a<b;break;
        default:assert(p.op==GP_IF && p.c>=0 && p.c<i);used[p.c]=1;v[i]=a?b:v[p.c];break;
        }
    }
    for(int i=0;i<g->n-1;i++)assert(used[i]);
    return v[g->n-1];
}
static void point(int i,uint32_t *x){
    x[0]=i%19;x[1]=i/19%13;x[2]=i/247;x[3]=0;
}
static int check(int t,int seed,int *calls,double *elapsed){
    uint32_t xs[96][4],ys[96],a[4];
    GbFacts f={3,1235,0,{19,13,5,1},(const uint32_t (*)[4])xs,ys};
    for(int i=0;i<6;i++){
        point((i*317+seed*37)%1235,xs[i]);
        ys[i]=truth(t,xs[i][0],xs[i][1],xs[i][2]);f.n++;
    }
    while(f.n<=96){
        GbGuess g={0};clock_t start=clock();
        int ok=gp_c(&f,&g);(*calls)++;
        *elapsed+=(double)(clock()-start)/CLOCKS_PER_SEC;
        if(!ok)return 0;
        for(int i=0;i<f.n;i++)assert(run(&g,xs[i])==ys[i]);
        int i=0;
        for(;i<f.total;i++){
            point((i*431+seed*71)%f.total,a);
            uint32_t y=truth(t,a[0],a[1],a[2]);
            if(run(&g,a)!=y){
                if(f.n==96)return 0;
                memcpy(xs[f.n],a,sizeof a);ys[f.n++]=y;break;
            }
        }
        if(i==f.total)return g.n;
    }
    return 0;
}
static int examples(void){
    int score=0,calls=0;double elapsed=0;
    for(int t=0;t<12;t++){
        printf("%2d  ",t);
        for(int i=0;i<3;i++){
            int n=check(t,i,&calls,&elapsed);score+=n!=0;printf(" %2d",n);
        }
        puts("");
    }
    printf("%d/36 verified, %d calls, %.1f us/call CPU\n",score,calls,1e6*elapsed/calls);
    return score!=36;
}
static uint32_t seed=42;
static uint32_t rnd(void){seed=seed*1664525+1013904223;return seed^(seed>>16);}
int main(void){
    uint32_t xs[96][4],ys[96];
    GbFacts f={4,4096,96,{8,8,8,8},(const uint32_t (*)[4])xs,ys};
    for(int m=1;m<=4;m++){
        f.arity=m;f.dim[0]=4096;
        for(int a=1;a<4;a++){f.dim[a]=a<m?8:1;f.dim[0]/=f.dim[a];}
        double tot=0,mx=0;
        for(int v=0;v<80;v++){
            int t=rnd()%4096;
            f.n=v<20?96:1+rnd()%96;
            for(int i=0;i<f.n;i++){
                int z=(t+i*1391)%4096;
                for(int a=0;a<4;a++){xs[i][a]=z%f.dim[a];z/=f.dim[a];}
                ys[i]=v<20?rnd():v%3==0?(xs[i][0]*1999999999u+xs[i][2]*43u-54u):
                    v%3==1?(xs[i][0]<4?xs[i][2]+1:xs[i][1]*7):rnd()%7;
            }
            GbGuess g={0};clock_t st=clock();int ok=gp_c(&f,&g);
            double us=(clock()-st)*1e6/CLOCKS_PER_SEC;
            if(v<20){tot+=us;if(us>mx)mx=us;}
            if(ok)for(int i=0;i<f.n;i++)assert(run(&g,xs[i])==ys[i]);
        }
        printf("%d args 96 random mean %.1fus peak %.1fus\n",m,tot/20,mx);
    }
    printf("bank %zu bytes\n",sizeof(gpc_bank)+1536*sizeof(gpc_col));
    return examples();
}
