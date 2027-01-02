#include <stdint.h>
#include <inttypes.h>
#include <limits.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
static _Noreturn void ob_fail(const char*s){fprintf(stderr,"%s\n",s);exit(2);}
#include "core.h"
#include "strong.h"
// A chart is an unordered relation of scalar events. No operator IDs.
// For each orientation invent a forward expression and a cover of inverse witnesses.
enum {ROWS=32,MAXP=4096,MAXR=256};
typedef struct {char s[10];int l,r;char op;} P;
typedef struct {int f,g,h,free_eq,free_zero;} Rule;
static P pg[MAXP];
static Rule rules[MAXR];
static int np,nr;
static int64_t calc(char op,int64_t a,int64_t b,int*ok){
 if(op=='/'){if(!b||(a==INT64_MIN&&b==-1)||a%b){*ok=0;return 0;}return a/b;}
 return k_op(op,a,b,ok);
}
static int64_t run(int p,int64_t a,int64_t b,int*ok){
 if(p<4)return p==0?a:p==1?b:p-2;
 P *q=&pg[p];
 int64_t u=run(q->l,a,b,ok),v=run(q->r,a,b,ok);
 return calc(q->op,u,v,ok);
}
static void add(char op,int a,int b){
 if(np>=MAXP)ob_fail("grammar");
 P q={.l=a,.r=b,.op=op};q.s[0]=op;
 if(np>=4){strcat(q.s,pg[a].s);if(op!='a')strcat(q.s,pg[b].s);}
 pg[np++]=q;
}
static void grammar(void){
 for(int i=0;i<4;i++)add("xy01"[i],0,0);
 int lo=0,hi=4;
 for(int pass=0;pass<2;pass++){
  for(int i=lo;i<hi;i++){
   add('a',i,2);
   for(int j=0;j<4;j++)for(const char*o="+-*mn/";*o;o++){
    if(!pass&&j>i)continue;
    add(*o,i,j);
    if(*o=='-'||*o=='/')add(*o,j,i);
   }
  }
  lo=hi;hi=np;
 }
}
typedef signed char Chart[ROWS][3];
static uint64_t synthesis;
static void learn(Chart t,int side){
 int f=-1,g=-1,h=-1;
 uint32_t mask[MAXP]={0},eq=0,zz=0;
 for(int i=0;i<ROWS;i++){
  int a=t[i][side],z=t[i][2];
  if(a==z)eq|=1u<<i;
  if(!a&&!z)zz|=1u<<i;
 }
 for(int p=4;p<np;p++){
  if(!strchr(pg[p].s,'x')||!strchr(pg[p].s,'y')||strchr(pg[p].s,'/'))continue;
  synthesis++;
  int i=0;
  for(;i<ROWS;i++){
   int ok=1;
   if(run(p,t[i][side],t[i][1-side],&ok)!=t[i][2]||!ok)break;
  }
  if(i==ROWS){f=p;break;}
 }
 if(f<0)return;
 for(int p=0;p<np;p++){
  if(!strchr(pg[p].s,'y'))continue;
  synthesis++;
  for(int i=0;i<ROWS;i++){
   int ok=1;
   if(run(p,t[i][side],t[i][2],&ok)==t[i][1-side]&&ok)mask[p]|=1u<<i;
  }
  if(mask[p]==UINT32_MAX){g=p;break;}
 }
 int we=0,wz=0;
 if(g<0){
  for(int kind=0;kind<3&&g<0;kind++){
   uint32_t any=kind==1?zz:kind==2?eq:0;
   for(int p=0;p<np&&g<0;p++){
    if(__builtin_popcount(mask[p])<7)continue;
    if((mask[p]|any)==UINT32_MAX){g=p;we=kind==2;wz=kind==1;break;}
    if(kind)continue;
    for(int q=0;q<p;q++)if((mask[p]|mask[q])==UINT32_MAX){g=q;h=p;break;}
   }
  }
 }
 if(g<0||nr>=MAXR)return;
 for(int i=0;i<nr;i++)if(rules[i].f==f)return;
 rules[nr++]=(Rule){f,g,h,we,wz};
 fprintf(stderr,"plan %d emit=%s inverse=%s|%s eq*=%d zero*=%d\n",nr-1,pg[f].s,pg[g].s,h<0?"":pg[h].s,we,wz);
}
// A column index over individual coordinates, for disjunctive inverse images.
// Chained postings are accessed by the rarest specified row.
enum {BANK=7000,HASH=2048};
static int heads[12][HASH],counts[12][HASH],links[12][BANK];
static unsigned cell(int64_t a){return ((uint64_t)a*UINT64_C(11400714819323198485))>>53;}
static void index_bank(KSearch *e){
 memset(heads,0,sizeof heads);memset(counts,0,sizeof counts);
 if(e->n>BANK)ob_fail("bank");
 for(int j=0;j<12;j++)for(int i=e->n-1;i>=0;i--){
  int h=cell(e->terms[i].v[j]);links[j][i]=heads[j][h];heads[j][h]=i+1;counts[j][h]++;
 }
}
typedef struct {int n[12];int64_t v[12][4];} Demand;
static int invert(const Demand *d,Rule r,const KTerm*a,Demand*out){
 int constrained=0;
 for(int j=0;j<12;j++){
  int64_t x=a->v[j];int n=0;
  for(int k=0;k<d->n[j];k++){
   int64_t z=d->v[j][k];
   if((r.free_eq&&x==z)||(r.free_zero&&!x&&!z)){n=0;break;}
   for(int w=0;w<1+(r.h>=0);w++){
    int ok=1;int64_t b=run(w?r.h:r.g,x,z,&ok);
    if(!ok||run(r.f,x,b,&ok)!=z||!ok)continue;
    if(n<4)out->v[j][n++]=b;
   }
   if(!n&&k+1==d->n[j])return 0;
  }
  out->n[j]=n;constrained+=n>0;
 }
 return constrained;
}
static int lookup(KSearch*e,const Demand*d,int p,int a,int q,int b){
 if(k_stop(e))return 0;
 e->tries++;
 int row=-1,cost=INT_MAX;
 for(int j=0;j<12;j++)if(d->n[j]){
  int c=0;
  for(int k=0;k<d->n[j];k++)c+=counts[j][cell(d->v[j][k])];
  if(c<cost){row=j;cost=c;}
 }
 if(row<0||!cost)return 0;
 for(int w=0;w<d->n[row];w++)for(int t=heads[row][cell(d->v[row][w])];t&&!k_stop(e);t=links[row][t-1]){
  int i=t-1,j=0;
  for(;j<12;j++)if(d->n[j]){
   int k=0;while(k<d->n[j]&&e->terms[i].v[j]!=d->v[j][k])k++;
   if(k==d->n[j])break;
  }
  if(j<12)continue;
  char inner[KLEN],s[KLEN];e->tries++;
  if(q>=0){if(!k_join(inner,pg[rules[q].f].s,e->terms[b].expr,e->terms[i].expr))continue;}
  else strcpy(inner,e->terms[i].expr);
  if(!k_join(s,pg[rules[p].f].s,e->terms[a].expr,inner))continue;
  int ok=1;
  for(j=0;j<12;j++)if(k_eval(s,e->terms[0].v[j],e->terms[1].v[j],&ok)!=e->goal.v[j]||!ok)break;
  if(j==12){
   e->done=1;strcpy(e->solution.expr,s);
   fprintf(stderr,"proof outer=%d(%s) inner=%d(%s) fill=%s => %s @%d\n",p,e->terms[a].expr,q,q<0?"":e->terms[b].expr,e->terms[i].expr,s,e->tries);return 1;
  }
 }
 return 0;
}
static void chart_search(KSearch*e,int *ord,int n){
 if(!nr||k_stop(e))return;
 index_bank(e);
 Demand root={0};
 for(int j=0;j<12;j++){root.n[j]=1;root.v[j][0]=e->goal.v[j];}
 typedef struct {Demand d;int p,a;} Open;
 Open todo[128];int m=0;
 for(int i=0;i<n&&i<15&&!k_stop(e);i++)for(int p=0;p<nr&&!k_stop(e);p++){
  int a=ord[i];Demand u={0};e->tries++;
  if(!invert(&root,rules[p],e->terms+a,&u))continue;
  if(lookup(e,&u,p,a,-1,0))return;
  if(m<80&&strlen(pg[rules[p].f].s)<=3&&rules[p].h<0)todo[m++]=(Open){u,p,a};
 }
 for(int i=0;i<n&&!k_stop(e);i++)for(int l=0;l<m&&!k_stop(e);l++)for(int q=0;q<nr&&!k_stop(e);q++){
  if(strlen(pg[rules[q].f].s)>3)continue;
  int b=ord[i];Open*u=todo+l;Demand v={0};e->tries++;
  if(invert(&u->d,rules[q],e->terms+b,&v))lookup(e,&v,u->p,u->a,q,b);
 }
}
static void once_signed(KSearch *e,int i,int *map){
    for(int neg=0;neg<(i<160?2:1)&&!k_stop(e);neg++){
        e->tries++;
        int64_t v[12];
        for(int j=0;j<12;j++){
            int64_t a=e->terms[i].v[j];
            v[j]=e->goal.v[j]+(neg?a:-a);
        }
        for(unsigned h=bucket(v);map[h];h=(h+1)&16383){
            int b=map[h]-1;
            const int64_t*u=e->terms[b].v;
            int same=1,opp=1;
            for(int j=0;j<12&&(same||opp);j++){
                same&=u[j]==v[j];opp&=u[j]==-v[j];
            }
            if(same||opp){
                k_try(e,neg?(same?"-yx":"-0+xy"):(same?"+xy":"-xy"),i,b,0);
                break;
            }
        }
    }
}
// Score each operand once. For min/max, a bit indexes a feasible partner.
// Intersect the bitsets for every row not already explained by this operand.
static void broad(KSearch *e,int end){
    if(k_stop(e))return;
    int map[16384]={0};
    for(int i=0;i<end;i++){
        unsigned h=bucket(e->terms[i].v);
        while(map[h])h=(h+1)&16383;
        map[h]=i+1;
    }
    int idx[2][64],cnt[2]={0},fac[64],nf=0;
    uint64_t conflicts[2][12]={{0}},present[2]={0};
    for(int i=0;i<end&&!k_stop(e);i++){
        e->tries++;
        int lt=0,gt=0,div=1,zero=0;
        KTerm want;
        for(int r=0;r<12;r++){
            int64_t u=e->terms[i].v[r],z=e->goal.v[r];
            if(u<z)lt|=1<<r;if(u>z)gt|=1<<r;
            if(!u){if(z)div=0;zero=1;}
            else if(z%u)div=0;else want.v[r]=z/u;
        }
        if(div&&!zero&&!k_stop(e)){
            e->tries++;int p=k_find(e,&want);if(p>=0)k_try(e,"*xy",i,p,0);
        }
        if(div && i!=2 && i!=3 && nf<40){
            if(zero)for(int j=0;j<nf&&!k_stop(e);j++)k_try(e,"*xy",i,fac[j],0);
            fac[nf++]=i;
        }
        for(int k=0;k<2&&!k_stop(e);k++){
            if((k?lt:gt)||(lt|gt)==4095)continue;
            int mask=lt|gt;
            e->tries++;
            uint64_t avail=present[k];
            for(int j=mask;j;j&=j-1)avail &= ~conflicts[k][__builtin_ctz(j)];
            if(avail)k_try(e,k?"nxy":"mxy",i,idx[k][__builtin_ctzll(avail)],0);
            if(cnt[k]<64){
                uint64_t bit=UINT64_C(1)<<cnt[k];present[k]|=bit;
                for(int j=mask;j;j&=j-1)conflicts[k][__builtin_ctz(j)]|=bit;
                idx[k][cnt[k]++]=i;
            }
        }
        once_signed(e,i,map);
    }
}
static void solve(KSearch*e){
 for(int i=0;i<4;i++){
  KTerm t=e->terms[i];e->tries++;
  int p=k_find(e,&t);if(p<0)e->slots[-1-p]=i+1;e->n=i+1;
  if(!memcmp(t.v,e->goal.v,sizeof t.v)){e->solution=t;e->done=1;return;}
 }
 for(int i=0;i<2;i++)k_try(e,"-0x",i,0,1);
 for(int i=0;i<4;i++){
  if(i<2)k_try(e,"ax",i,0,1);
  for(int j=0;j<=i;j++)pair6(e,i,j);
 }
 int one=e->n;
 joins(e,one);
 if(k_stop(e))return;
 for(int i=4;i<one;i++)k_try(e,"ax",i,0,1);
 int end=e->n,n=0;Choice c[128];int ord[128]={0,1,3};
 for(int i=4;i<end;i++){
  const char*s=e->terms[i].expr;e->tries++;
  int score=-3*(int)strlen(s)-(strchr(s,'0')?15:0);
  if(!strpbrk(s,"01"))score+=8;
  if(*s=='a')score+=2;
  if(!strpbrk(s,"xy"))score-=20;
  if(strpbrk(s,"mn")&&strpbrk(s,"01"))score-=2;
  if(*s=='a'&&strchr(s,'1'))score-=2;
  if(*s=='a'&&(s[1]=='m'||s[1]=='n'||(strlen(s)==4&&s[2]==s[3])))score-=25;
  if(strchr(s,'1')&&!strchr(s,'0'))score+=3;
  c[n++]=(Choice){i,score};
 }
 qsort(c,n,sizeof *c,better);
 int beam=n<29?n:29;
 for(int i=0;i<n;i++)ord[i+3]=c[i].id;
 for(int i=0;i<beam&&!k_stop(e);i++){
  int t=c[i].id;
  for(int j=0;j<4;j++)pair6(e,t,j);
  for(int j=0;j<=i;j++)pair6(e,t,c[j].id);
 }
 int base=e->n;
 for(int i=0;i<one&&!k_stop(e);i++)k_demand(e,i);
 for(int i=beam;i<n&&!k_stop(e);i++)if(c[i].id<one)
  for(int j=0;j<2;j++)pair6(e,c[i].id,j);
 for(int i=end;i<base&&!k_stop(e);i++){
  if(strlen(e->terms[i].expr)>5||strchr(e->terms[i].expr,'*'))continue;
  k_try(e,"*xx",i,0,1);if(!strpbrk(e->terms[i].expr,"mn"))k_try(e,"+xx",i,0,1);
 }
 for(int i=end;i<base&&!k_stop(e);i++)if(e->terms[i].expr[0]!='*')k_try(e,"ax",i,0,1);
 broad(e,e->n);
 if(k_stop(e))return;
 fprintf(stderr,"frontier %d cost=%d\n",e->n,e->tries);
 int start=e->tries,planned=0;
 for(int i=beam;i<n&&!k_stop(e);i++){
  int t=c[i].id;
  for(int j=-4;j<=i&&!k_stop(e);j++){
   if(!planned && e->tries-start>=1100){planned=1;chart_search(e,ord,n+3);}
   int prev=e->n;pair6(e,t,j<0?j+4:c[j].id);
   for(int h=prev;h<e->n&&!k_stop(e);h++)k_demand(e,h);
  }
 }
}
int main(int argc,char**argv){
 if(argc!=2)ob_fail("rx FILE");
 FILE*f=fopen(argv[1],"rb");if(!f)ob_fail("message");
 grammar();Chart t;size_t got;
 while((got=fread(t,1,sizeof t,f))){
  if(got!=sizeof t)ob_fail("partial chart");
  learn(t,0);learn(t,1);
 }
 if(ferror(f)||fclose(f))ob_fail("read");
 fprintf(stderr,"compiled %d plans using %"PRIu64" comparisons, grammar=%d\n",nr,synthesis,np);
 KSearch*e=calloc(1,sizeof *e);if(!e)ob_fail("memory");
 for(;;){
  memset(e->terms,0,4*sizeof(KTerm));memset(e->slots,0,sizeof e->slots);
  e->tries=e->n=e->done=0;e->budget=16000;
  for(int i=0;i<4;i++)e->terms[i].expr[0]="xy01"[i];
  for(int j=0;j<12;j++){
   int r=scanf("%"SCNd64"%"SCNd64"%"SCNd64,e->terms[0].v+j,e->terms[1].v+j,e->goal.v+j);
   if(!j&&r==EOF){free(e);return 0;}
   if(r!=3)ob_fail("input");
   e->terms[3].v[j]=1;
  }
  solve(e);
  const char*s=e->done?e->solution.expr:"?";
  if(e->done)k_valid(s);
  if(e->tries>16000)ob_fail("budget");
  printf("%s %d\n",s,e->tries);fflush(stdout);
 }
}
