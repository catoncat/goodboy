// Behavior channel. Independent of the two other experimental receivers.
// A candidate program is a pair of binary nodes followed by a row vote.
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <limits.h>
static _Noreturn void ob_fail(const char *s){fprintf(stderr,"%s\n",s);exit(2);}
#include "core.h"
static int signal_bias(KSearch *e,int i);
#include "gated.h"
typedef struct {int a,b,c,f,g,vote;} Gene;
typedef struct {int64_t x,y,z,l,r;} Row;
static Row panel[32][12];
static Gene winner;
static int trained;
static __int128 op(int f,__int128 a,__int128 b){
    switch(f){
        case 0:return a+b;case 1:return a-b;case 2:return a*b;
        case 3:return a>b?a:b;case 4:return a<b?a:b;
        default:return a<0?-a:a;
    }
}
static int vote(Gene p,int64_t x,int64_t y,int64_t z,int64_t u){
    int64_t v[]={u,x,y,z,0,1};
    __int128 a=op(p.f,v[p.a],v[p.b]);
    __int128 b=op(p.g,a,v[p.c]);
    return p.vote==0?(b>0)-(b<0):p.vote==1?(b==0):p.vote==2?(b<0):(b>0);
}
static void fit(unsigned char bits[4]){
    int best=-1000;
    for(int a=0;a<6;a++)for(int b=0;b<6;b++)for(int c=0;c<6;c++){
        if(a&&b&&c)continue;
        for(int f=0;f<6;f++)for(int g=0;g<6;g++)for(int v=0;v<4;v++){
            Gene p={a,b,c,f,g,v};
            int score=0;
            for(int i=0;i<32;i++){
                int sum=0;
                for(int j=0;j<12;j++){
                    Row r=panel[i][j];
                    sum+=vote(p,r.x,r.y,r.z,r.l)-vote(p,r.x,r.y,r.z,r.r);
                }
                int wanted=(bits[i/8]>>(i%8))&1;
                if(sum)score+=((sum<0)==wanted)?1:-1;
            }
            if(score>best){winner=p;best=score;}
        }
    }
    trained=1;
    fprintf(stderr,"program %d %d %d %d %d %d agreement_margin %d\n",winner.a,winner.b,winner.c,winner.f,winner.g,winner.vote,best);
}
static int signal_bias(KSearch *e,int i){
    if(!trained)return 0;
    int s=0;
    for(int j=0;j<12;j++)s+=vote(winner,e->terms[0].v[j],e->terms[1].v[j],e->goal.v[j],e->terms[i].v[j]);
    return s/2;
}
static unsigned int state=171113;
static unsigned draw(unsigned n){state=state*1664525u+1013904223u;return (state>>8)%n;}
int main(int argc,char **argv){
    if(argc!=2)return 2;
    Memory m={0};FILE *db=fopen("start.db","rb");
    if(!db||fread(&m,sizeof m,1,db)!=1)return 2;fclose(db);
    int make=!strcmp(argv[1],"--choose");
    if(!make){
        FILE *f=fopen("choices.txt","r");if(!f)return 2;
        for(int i=0;i<32;i++)for(int j=0;j<12;j++){
            Row *r=&panel[i][j];
            if(fscanf(f,"%"SCNd64"%"SCNd64"%"SCNd64"%"SCNd64"%"SCNd64,&r->x,&r->y,&r->z,&r->l,&r->r)!=5)return 2;
        }
        fclose(f);f=fopen(argv[1],"rb");unsigned char data[4];
        if(!f)return 2;size_t n=fread(data,1,4,f);
        if((n&&n!=4)||fgetc(f)!=EOF)return 2;fclose(f);if(n)fit(data);
    }
    int count=0;
    for(;;){
        KSearch *e=calloc(1,sizeof *e);if(!e)return 2;
        e->budget=16000;
        for(int j=0;j<4;j++)e->terms[j].expr[0]="xy01"[j];
        for(int j=0;j<12;j++){
            if(scanf("%"SCNd64"%"SCNd64"%"SCNd64,e->terms[0].v+j,e->terms[1].v+j,e->goal.v+j)!=3){
                free(e);return make&&count!=32?2:0;
            }
            e->terms[3].v[j]=1;
        }
        query(&m,e);
        if(make){
            if(e->n>=49&&e->tries>=1700&&count<32){
                int a=4+draw(45),b=4+draw(44);if(b>=a)b++;
                if(draw(2)){int t=a;a=b;b=t;}
                for(int j=0;j<12;j++)printf("%"PRId64" %"PRId64" %"PRId64" %"PRId64" %"PRId64"\n",e->terms[0].v[j],e->terms[1].v[j],e->goal.v[j],e->terms[a].v[j],e->terms[b].v[j]);
                count++;
            }
        }else printf("%s %d\n",e->done?e->solution.expr:"?",e->tries);
        free(e);
    }
}
