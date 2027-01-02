#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <limits.h>
static _Noreturn void ob_fail(const char *s){fprintf(stderr,"%s\n",s);exit(2);}
#include "core.h"
#include "strong.h"
/* Induce the graph of an interaction independently in two languages.
   The first is for printing proofs. The second is for finding partners. */
typedef int64_t I;
typedef struct {signed char u,v,z;} Row;
typedef struct {int a,b,c,d;uint64_t hits;} Plane; // z=au+bv+cuv+d
typedef struct {char body[12];int n;Plane p[4];int lower,upper;} Law;
static Law law[32]; static int nl;
static int pop(uint64_t f){return __builtin_popcountll(f);}
static int fit(Row *r,const char *s){
    for(int i=0;i<64;i++){
        int ok=1;if(k_eval(s,r[i].u,r[i].v,&ok)!=r[i].z || !ok)return 0;
    }return 1;
}
static int formula(Row *r,char *dst){
    const char *t[]={"x","y","0","1","ax","ay"};
    char sub[220][12];int n=0;
    for(int i=0;i<6;i++)strcpy(sub[n++],t[i]);
    for(int k=0;k<5;k++)for(int i=0;i<6;i++)for(int j=0;j<6;j++)
        sprintf(sub[n++],"%c%s%s","+-*mn"[k],t[i],t[j]);
    char b[32];int best=12;
    for(int i=0;i<n;i++)for(int h=-2;h<40;h++){
        if(h==-2)strcpy(b,sub[i]);
        else if(h==-1)sprintf(b,"a%s",sub[i]);
        else sprintf(b,"%c%s%s","+-*mn"[h/8],h%8<4?sub[i]:t[h%4],h%8<4?t[h%4]:sub[i]);
        int l=(int)strlen(b);
        if(l<best && fit(r,b)){best=l;strcpy(dst,b);}
    }return best<12;
}
static void induce(Row *r){
    Law q={0};Plane pool[400];int count=0;
    for(int a=-2;a<=2;a++)for(int b=-2;b<=2;b++)for(int c=-1;c<=1;c++)for(int d=-1;d<=1;d++){
        Plane p={a,b,c,d,0};
        for(int i=0;i<64;i++)if(a*r[i].u+b*r[i].v+c*r[i].u*r[i].v+d==r[i].z)
            p.hits|=UINT64_C(1)<<i;
        if(pop(p.hits)>=10)pool[count++]=p;
    }
    uint64_t rest=UINT64_MAX;
    while(rest && q.n<4){
        int best=0,j=-1;
        for(int i=0;i<count;i++){
            int score=pop(rest&pool[i].hits);
            if(score>best)best=score,j=i;
        }
        if(j<0)return;
        q.p[q.n++]=pool[j];rest&=~pool[j].hits;
    }
    if(rest || !formula(r,q.body))return;
    q.lower=q.upper=1;
    for(int i=0;i<64;i++){
        if(r[i].z<r[i].u || r[i].z<r[i].v)q.lower=0;
        if(r[i].z>r[i].u || r[i].z>r[i].v)q.upper=0;
    }
    for(int k=0;k<nl;k++)if(!strcmp(law[k].body,q.body))return;
    if(nl>=32)return;
    fprintf(stderr,"plan %s guard=%d/%d V in",q.body,q.lower,q.upper);
    for(int i=0;i<q.n;i++){
        Plane p=q.p[i];fprintf(stderr," (Z%+dU%+d)/(%d%+dU)",-p.a,-p.d,p.b,p.c);
    }
    fprintf(stderr,"\n");law[nl++]=q;
}
enum {N=4608,H=8192,W=(N+63)/64};
typedef struct {I key;int id;} Slot;
static Slot idx[12][H];static uint64_t mask[12][N][W];static int used[12];
static int slot(int j,I v,int add){
    unsigned h=((uint64_t)v*UINT64_C(11400714819323198485))>>(64-13);
    while(idx[j][h].id && idx[j][h].key!=v)h=(h+1)&(H-1);
    if(add && !idx[j][h].id){
        idx[j][h]=(Slot){v,++used[j]};
        memset(mask[j][used[j]-1],0,sizeof mask[j][0]);
    }
    return idx[j][h].id-1;
}
static void build(KSearch *e,int n){
    memset(idx,0,sizeof idx);memset(used,0,sizeof used);
    for(int i=0;i<n;i++)for(int j=0;j<12;j++){
        int k=slot(j,e->terms[i].v[j],1);mask[j][k][i/64]|=UINT64_C(1)<<(i%64);
    }
}
static int pay(KSearch *e){if(k_stop(e))return 0;e->tries++;return 1;}
static void probe(KSearch *e,Law *q,int i,int n){
    if(!pay(e))return; // one vector lookup, including failed and unconstrained probes
    uint64_t avail[W];int w=(n+63)/64;int restricted=0;
    memset(avail,255,w*8);
    for(int j=0;j<12;j++){
        I u=e->terms[i].v[j],z=e->goal.v[j];
        if((q->lower && u>z)||(q->upper && u<z))return;
        int any=0,k[4],nk=0;
        for(int h=0;h<q->n;h++){
            Plane p=q->p[h];I top=z-p.a*u-p.d,bot=p.b+p.c*u;
            if(!bot){any|=!top;continue;}
            if(top%bot==0){int id=slot(j,top/bot,0);if(id>=0)k[nk++]=id;}
        }
        if(any)continue;
        if(!nk)return;
        restricted++;
        uint64_t some=0;
        for(int a=0;a<w;a++){
            uint64_t one=mask[j][k[0]][a];
            for(int h=1;h<nk;h++)one|=mask[j][k[h]][a];
            some|=(avail[a]&=one);
        }
        if(!some)return;
    }
    if(!restricted)return;int limit=5;
    for(int a=0;a<w&&!k_stop(e);a++)for(uint64_t b=avail[a];b&&!k_stop(e);b&=b-1){
        if(--limit<0)return;int t=a*64+__builtin_ctzll(b);if(t>=n)break;
        k_try(e,q->body,i,t,0);
        if(e->done)fprintf(stderr,"hit %s U=%s V=%s work=%d\n",q->body,e->terms[i].expr,e->terms[t].expr,e->tries);
    }
}
static void pair(KSearch *e,int a,int b){
    const char *op[]={"*xy","+xy","-xy","-yx","mxy","nxy"};
    for(int k=0;k<6;k++){
        if((a==b&&k>=2)||(!k&&(a==2||a==3||b==2||b==3))||(k==1&&(a==2||b==2)))continue;
        k_try(e,op[k],a,b,1);
    }
}
static void sumjoin(KSearch *e,int i){
    KTerm t;
    for(int neg=0;neg<2;neg++){
        if(!pay(e))return;
        for(int j=0;j<12;j++)t.v[j]=e->goal.v[j]+(neg?1:-1)*e->terms[i].v[j];
        int h=k_find(e,&t);
        if(h>=0)k_try(e,neg?"-yx":"+xy",i,h,0);
    }
}
/* Ordinary agenda, also used when no inferred index was applicable. */
static void agenda(KSearch *e,int n){
    int list[3][80],num[3]={0};
    for(int i=0;i<n&&pay(e);i++){
        int l=1,g=1,d=1,eq=0;
        for(int j=0;j<12;j++){
            I a=e->terms[i].v[j],b=e->goal.v[j];
            l&=a<=b;g&=a>=b;d&=a?(b%a==0):!b;eq+=a==b;
        }
        for(int k=0;k<3;k++)if((k==0?l&&eq:k==1?g&&eq:d)&&num[k]<80){
            for(int t=0;t<num[k]&&!k_stop(e);t++)k_try(e,k==0?"mxy":k==1?"nxy":"*xy",i,list[k][t],0);
            list[k][num[k]++]=i;
        }
    }
}
static void solve(KSearch *e){
    for(int i=0;i<4;i++){
        if(!pay(e))return;
        int p=k_find(e,e->terms+i);if(p<0)e->slots[-1-p]=i+1;e->n++;
        if(!memcmp(e->terms[i].v,e->goal.v,sizeof e->goal.v)){e->done=1;e->solution=e->terms[i];return;}
    }
    for(int i=0;i<2;i++)k_try(e,"-0x",i,0,1);
    for(int i=0;i<2;i++)k_try(e,"ax",i,0,1);
    for(int i=0;i<2;i++)for(int j=0;j<=i;j++)pair(e,i,j);
    for(int i=2;i<4;i++)for(int j=0;j<=i;j++)pair(e,i,j);
    int one=e->n;
    for(int i=4;i<one;i++)k_try(e,"ax",i,0,1);
    int atoms=e->n;
    for(int i=0;i<atoms&&!k_stop(e);i++)sumjoin(e,i);
    agenda(e,atoms);
    int order[64],m=0;
    for(int i=4;i<atoms&&!k_stop(e);i++){
        if(!pay(e))return;
        int t=m++;const char *s=e->terms[i].expr;
        int rank=3*strlen(s)+3*!!strchr(s,'0')+2*!!strchr(s,'1')+4*(*s=='a'&&strlen(s)>3)
                 +4*(*s=='m'||*s=='n')*!!strchr(s,'1')-4*(*s=='a' && strpbrk(s,"+-") && !strpbrk(s,"01"));
        while(t>0 && order[t-1]/128>rank){order[t]=order[t-1];t--;}
        order[t]=128*rank+i;
    }
    for(int h=0;h<m&&h<24&&!k_stop(e);h++){
        int i=order[h]%128;
        for(int j=0;j<4;j++)pair(e,i,j);
        for(int j=0;j<=h;j++)pair(e,i,order[j]%128);
    }
    for(int h=24;h<m;h++)if(order[h]%128<one)
        for(int j=0;j<2;j++)pair(e,order[h]%128,j);
    for(int h=24;h<m&&!k_stop(e);h++){
        int i=order[h]%128;const char *s=e->terms[i].expr;
        if(*s!='a' || strpbrk(s,"mn0"))continue;
        for(int j=0;j<one;j++){
            const char *r=e->terms[j].expr;
            if(j<4 || (strchr(r,'x')&&strchr(r,'y')) || *r=='a')pair(e,i,j);
        }
    }
    int base=e->n;
    for(int i=atoms;i<base&&!k_stop(e);i++){
        const char *s=e->terms[i].expr;
        if(strlen(s)<=5&&!strchr(s,'*')){
            k_try(e,"*xx",i,0,1);k_try(e,"+xx",i,0,1);
        }
        k_try(e,"ax",i,0,1);
    }
    if(k_stop(e))return;
    int n=e->n;fprintf(stderr,"bank %d %d %d %d cost=%d\n",one,atoms,base,n,e->tries);
    int signedmap[16384]={0};
    for(int i=0;i<n;i++){
        unsigned h=bucket(e->terms[i].v);while(signedmap[h])h=(h+1)&16383;
        signedmap[h]=i+1;
    }
    for(int i=0;i<n&&!k_stop(e);i++)signed_join(e,i,signedmap);
    if(k_stop(e))return;
    if(nl && n<=N){
        build(e,n);
        for(int i=0;i<n&&!k_stop(e);i++)for(int k=0;k<nl&&!k_stop(e);k++){
            Law *q=law+k;
            if(!strchr(q->body,'x')||!strchr(q->body,'y'))continue;
            if(q->n==1 && !q->p[0].c)continue; /* covered by signed joins */
            if(i>65 && strlen(q->body)>3)continue;
            probe(e,q,i,n);
        }
    }
    if(!k_stop(e))agenda(e,n);
    for(int i=atoms;i<base&&!k_stop(e);i++)for(int j=0;j<4&&!k_stop(e);j++){
        int old=e->n;pair(e,i,j);
        for(int h=old;h<e->n&&!k_stop(e);h++)k_demand(e,h);
    }
}
int main(int argc,char **argv){
    if(argc!=2)ob_fail("rx FILE");
    FILE *f=fopen(argv[1],"rb");if(!f)ob_fail("open");Row r[64];
    Row panel[12][64];int np=0;
    while(np<12 && fread(r,1,sizeof r,f)==sizeof r){
        int old=nl;induce(r);if(nl>old)memcpy(panel[np++],r,sizeof r);
    }
    /* Replay a recovered response with its first wire fed by another
       experiment, and the other wire grounded. Refit the resulting cloud
       from scratch, without inheriting the parents' inverse programs. */
    for(int a=0;a<np;a++)for(int b=0;b<np;b++){
        int valid=1;
        for(int j=0;j<64;j++){
            r[j]=panel[a][j];int ok=1;I z=k_eval(law[b].body,r[j].z,0,&ok);
            if(!ok || z < -128 || z>127){valid=0;break;}
            r[j].z=(signed char)z;
        }
        if(valid){int old=nl;induce(r);if(nl>old)fprintf(stderr,"born from %s -> %s(.,0)\n",law[a].body,law[b].body);}
    }
    fclose(f);
    for(;;){
        KSearch *e=calloc(1,sizeof *e);if(!e)ob_fail("allocation");
        e->budget=16000;
        for(int i=0;i<4;i++)e->terms[i].expr[0]="xy01"[i];
        for(int j=0;j<12;j++){
            int k=scanf("%"SCNd64"%"SCNd64"%"SCNd64,&e->terms[0].v[j],&e->terms[1].v[j],&e->goal.v[j]);
            if(!j&&k==EOF){free(e);return 0;}
            if(k!=3)ob_fail("row");e->terms[3].v[j]=1;
        }
        solve(e);
        if(e->done)k_valid(e->solution.expr);
        printf("%s %d\n",e->done?e->solution.expr:"?",e->tries);fflush(stdout);free(e);
    }
}
