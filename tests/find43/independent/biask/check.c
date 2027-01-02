#include <stdio.h>
#include <time.h>
#include <assert.h>
#include "gp_k.h"
/* Use the shipped validation, evaluator, scoring and baseline. */
typedef struct {struct {int id;} fields[4];} Decl;
static void gen(const char *fmt,...) {(void)fmt;}
#include "gp_check.h"
#include "gd_corner.h"

static uint32_t check_value(int mode,const uint32_t *v) {
    uint32_t x=v[0],y=v[1],z=v[2],w=v[3];
    switch(mode) {
    case 0:return x+y<26?13:57;
    case 1:return 2*x+3*y<54?5*x+7:3*y+19;
    case 2:return x<y?y-x:x-y;
    case 3:return x+4==y?77:x+2*y;
    case 4:return x*y<115?2*x+y:49-y;
    case 5:return x*y*17+6*x*x+9*y+23;
    case 6:return (x^y)*7+9;
    case 7:return x+y<z+5?x+2*z:y+3;
    case 8:return x+w<y+z?3:11;
    case 9:return x*37-y*73+4294967290u;
    case 10:return (3*x+2*y)%7;
    case 11:return (x+y)/4;
    default:return x<6?y:2*y+1;
    }
}
static void point(const GbFacts *f,int i,uint32_t x[4]) {
    for(int j=3;j>=0;j--) {x[j]=i%f->dim[j]; i/=f->dim[j];}
}
static void add(GbFacts *f,int mode,int i,uint32_t x[][4],uint32_t *y) {
    if(f->n>=96) return;
    point(f,i,x[f->n]);
    for(int j=0;j<f->n;j++) if(!memcmp(x[j],x[f->n],sizeof *x)) return;
    y[f->n]=check_value(mode,x[f->n]); f->n++;
}
static int run(int mode,int maker) {
    int d=mode==7?3:mode==8?4:2;
    uint32_t x[96][4],y[96],v[4],side=d==2?48:d==3?15:8;
    GbFacts f={d,1,0,{1,1,1,1},x,y};
    for(int i=0;i<d;i++) f.total*=(f.dim[i]=side);
    add(&f,mode,0,x,y);
    for(int j=d,stride=1;j-->0;stride*=side) add(&f,mode,stride,x,y);
    for(int r=0;r<12;r++) {
        GbGuess g={0};
        int ok=maker?gp_k(&f,&g):gd_corner(&f,&g);
        if(!ok) break;
        assert(gp_validate(&g,d));
        if(maker) assert(g.n==gp_cost(&g));
        for(int i=0;i<f.n;i++) assert(gp_eval(&g,x[i])==y[i]);
        int k=0;
        for(;k<f.total;k++) {
            point(&f,k,v);
            if(gp_eval(&g,v)!=check_value(mode,v)) break;
        }
        if(k==f.total) {printf(" %2d/%2d/%2d",r,f.n,gp_cost(&g));return 1;}
        add(&f,mode,k,x,y);
        for(int j=d,stride=1;j-->0;stride*=side) {
            if(v[j]+1<side) add(&f,mode,k+stride,x,y);
            if(v[j]) add(&f,mode,k-stride,x,y);
        }
    }
    printf("       --");return 0;
}
int main(void) {
    (void)gp_emit;
    const char *names[]={"sum","weighted","abs","equality","product cut","quadratic","xor","3D","4D","wrap","mod","division","axis"};
    int a=0,b=0;
    puts("revisions/samples/nodes   corner     gp_k");
    for(int i=0;i<13;i++) {
        printf("%-24s",names[i]);a+=run(i,0);b+=run(i,1);puts("");
    }
    printf("verified /13  corner=%d gp_k=%d\n",a,b);
    uint32_t x[96][4],y[96]; GbFacts f={4,4096,96,{8,8,8,8},x,y};
    for(int i=0;i<96;i++) {point(&f,(i*157+13)%4096,x[i]);y[i]=check_value(8,x[i]);}
    GbGuess g={0};clock_t t=clock();
    for(int i=0;i<40;i++) {assert(gp_k(&f,&g)); assert(gp_validate(&g,4));}
    printf("96 rows, 4D, mean CPU %.3f ms\n",(clock()-t)*25.0/CLOCKS_PER_SEC);
    /* A stronger congruence must not invalidate an earlier observation. */
    uint32_t seed=267990763u;
    int proposed=0;
    for(int r=0;r<150;r++) {
        f.n=1+r%32;
        for(int i=0;i<f.n;i++) {
            point(&f,((i*157+r)*835+13)%4096,x[i]);
            seed=1664525u*seed+1013904223u;
            y[i]=seed%5;
        }
        if(!gp_k(&f,&g)) continue;
        proposed++;
        assert(gp_validate(&g,4) && gp_cost(&g)==g.n);
        for(int i=0;i<f.n;i++) assert(gp_eval(&g,x[i])==y[i]);
    }
    printf("150 irregular batches, %d proposals, all sample checks passed\n",proposed);
    return b!=13;
}
