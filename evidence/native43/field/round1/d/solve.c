#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include <math.h>
#define N 12
#define CAP 100000
#define H 262144
#ifndef DEPTH
#define DEPTH 9
#endif
typedef int V[N];
typedef struct { int l,r; char op,len; short pen; } Node;
static V val[CAP],goal;
static Node t[CAP];
static unsigned sig[CAP], ht[H],w[N];
static int start[24],nr,tries,best,bl,br;
static char bo;
static int ba,positive,pivot;
static unsigned hash(const int *v){
 unsigned h=0;
 for(int j=0;j<N;j++) h+=w[j]*v[j];
 return h;
}
static int idx(unsigned h){return (h*2654435761u)>>(32-18);}
static int weight(char op){return op=='m'||op=='n'?4:op=='a'?3:op=='1'?4:op=='0'?2:op=='-'?1:0;}
static void proposal(char op,int l,int r,int outer){
 int sc=100*(t[l].len+t[r].len+!!op+outer)+t[l].pen+t[r].pen+weight(op)+outer*weight('a')-(op=='-'&&t[l].op=='0'?108:0);
 if(sc<best)best=sc,bl=l,br=r,bo=op,ba=outer;
}
static void found(char op,int l,int r){proposal(op,l,r,0);}
static void add(char op,int l,int r,const int *v){
 tries++;
 unsigned h=hash(v);
 int p=idx(h),i;
 while((i=ht[p])){
  if(sig[i]==h && !memcmp(val[i],v,sizeof(V)))return;
  p=(p+1)&(H-1);
 }
 if(nr>=CAP)return;
 i=nr++;ht[p]=i;sig[i]=h;memcpy(val[i],v,sizeof(V));
 t[i]=(Node){l,r,op,t[l].len+t[r].len+1,t[l].pen+t[r].pen+weight(op)-(op=='-'&&t[l].op=='0'?108:0)};
 if(!memcmp(v,goal,sizeof(V)))found(0,i,0);
}
static void meet(int i,char op,unsigned h){
 tries++;
 int k,p=idx(h);
 while((k=ht[p])){
  if(sig[k]==h){
   int j;
   for(j=0;j<N;j++){
    int u=val[i][j],v=val[k][j];
    if((op=='+'?u+v:op=='-'?u-v:v-u)!=goal[j])break;
   }
   if(j==N){
    if(op=='r')found('-',k,i);else found(op,i,k);
    return;
   }
  }
  p=(p+1)&(H-1);
 }
}
static int covers[2][4096],masks[2][4096],nm[2];
static void match(int i){
 unsigned g=hash(goal),h=sig[i];
 meet(i,'+',g-h);meet(i,'-',h-g);meet(i,'r',g+h);
 int lo=0,hi=0;
 for(int j=0;j<N;j++){
  lo|=(val[i][j]<goal[j])<<j;
  hi|=(val[i][j]>goal[j])<<j;
 }
 if(!lo||!hi){
  int d=!!hi,m=lo|hi;
  int prev=covers[d][m];
  if(!prev||100*t[i].len+t[i].pen<100*t[prev].len+t[prev].pen){
   if(!prev)masks[d][nm[d]++]=m;
   covers[d][m]=i;
   for(int k=0;k<nm[d];k++){
    int z=masks[d][k];tries++;
    if(!(z&m))found(d?'n':'m',i,covers[d][z]);
   }

  }
 }
}
// A single high-magnitude observation screens pairs before vector checks.
static void paircheck(int i,int k){
 const int *a=val[i], *b=val[k];
 int u=a[pivot],v=b[pivot],g=goal[pivot];
 tries+=positive?5:1;
 if(u*v==g||(positive&&u*v==-g)){
  int j=0;
  while(j<N&&a[j]*b[j]==goal[j])j++;
  if(j==N)found('*',i,k);
  else if(positive){
   j=0;while(j<N&&abs(a[j]*b[j])==goal[j])j++;
   if(j==N)proposal('*',i,k,1);
  }
 }
 if(!positive)return;
#define CK(op,expr,gate) if(gate){int j=0;while(j<N&&abs(expr)==goal[j])j++;if(j==N)proposal(op,i,k,1);}
 CK('+',a[j]+b[j],abs(u+v)==g)
 CK('-',a[j]-b[j],abs(u-v)==g)
 CK('m',a[j]>b[j]?a[j]:b[j],abs(u>v?u:v)==g)
 CK('n',a[j]<b[j]?a[j]:b[j],abs(u<v?u:v)==g)
}
// Invert products using only rows where the target is nonzero.
// On the other rows either factor may vanish. Check this after joining.
static int chain[CAP],heads[65536];
static uint32_t maghash(const int *v,const int *nz,int n){
 uint32_t h=0;
 for(int k=0;k<n;k++)h+=w[k]*(unsigned)abs(v[nz[k]]);
 return (h*2654435761u)>>16;
}
static void factors(void){
 int nz[N],n=0;
 for(int j=0;j<N;j++)if(goal[j])nz[n++]=j;
 if(n<3)return;
 memset(heads,0,sizeof(heads));
 // Only divisors can participate. Link shortest first.
 for(int i=nr-1;i>=1;i--){
  int k=0;
  for(;k<n;k++){
   int j=nz[k],d=val[i][j];
   if(!d||goal[j]%d)break;
  }
  tries++;
  if(k!=n)continue;
  unsigned h=maghash(val[i],nz,n);
  chain[i]=heads[h];heads[h]=i;
 }
 int fuel=60000;
 for(int i=1;i<nr&&fuel>0;i++){
  V q;
  int k=0;
  for(;k<n;k++){
   int j=nz[k],d=val[i][j];
   if(!d||goal[j]%d)break;
   q[j]=goal[j]/d;
  }
  tries++;
  if(k!=n)continue;
  unsigned h=maghash(q,nz,n);
  for(int r=heads[h];r&&fuel>0;r=chain[r]){
   if(t[i].len+t[r].len+1>best/100+1)break;
   tries++;fuel--;
   int exact=1,mag=positive;
   for(int j=0;j<N&&(exact||mag);j++){
    long long x=(long long)val[i][j]*val[r][j];
    exact&=x==goal[j];mag&=llabs(x)==goal[j];
   }
   if(exact||mag){proposal('*',i,r,!exact);if(exact)break;}
  }
 }
}
static void print(int i){if(i){putchar(t[i].op);print(t[i].l);print(t[i].r);}}
static void solve(V x,V y){
 nr=1;tries=0;pivot=0;positive=1;
 for(int j=0;j<N;j++){if(goal[j]<0)positive=0;if(abs(goal[j])>abs(goal[pivot]))pivot=j;}
 best=99999;memset(ht,0,sizeof(ht));memset(covers,0,sizeof(covers));nm[0]=nm[1]=0;
 V v={0};start[1]=1;
 add('x',0,0,x);add('y',0,0,y);add('0',0,0,v);
 for(int j=0;j<N;j++)v[j]=1;
 add('1',0,0,v);
 for(int s=1;s<=DEPTH;s++){
  if(s>1){
   for(int i=start[s-1];i<start[s];i++){
    for(int j=0;j<N;j++)v[j]=abs(val[i][j]);
    add('a',i,0,v);
   }
   for(int a=1;a*2<s;a++){
    int b=s-1-a;
    for(int i=start[a];i<start[a+1];i++)for(int k=(a==b?i:start[b]);k<start[b+1];k++){
#define TRY(op,expr) for(int j=0;j<N;j++){int u=val[i][j],q=val[k][j];v[j]=(expr);}add(op,i,k,v)
     TRY('+',u+q);TRY('-',u-q);
     for(int j=0;j<N;j++)v[j]=val[k][j]-val[i][j];
     add('-',k,i,v);
     TRY('*',u*q);TRY('m',u>q?u:q);TRY('n',u<q?u:q);
    }
   }
  }
  start[s+1]=nr;
  for(int i=start[s];i<nr;i++)match(i);
  if(best/100>s+2){
   for(int a=1;a<=s&&a+s<=10;a++)
    for(int i=start[a];i<start[a+1];i++)for(int k=(a==s?i:start[s]);k<nr;k++)paircheck(i,k);
  }
  if((s==7||s==9)&&best/100>s+2)factors();
  if(best/100<=s+2 && s>=3)break;
 }
 if(best==99999)putchar('?');else{if(ba)putchar('a');if(bo)putchar(bo);print(bl);print(br);}
 printf(" %d\n",tries);
}
int main(void){
 V x,y;
 unsigned rng=123;
 for(int j=0;j<N;j++)w[j]=(rng=rng*1664525u+1013904223u);
 for(;;){
  int valid=1;
  for(int j=0;j<N;j++){
   long long a,b,g;
   if(scanf("%lld%lld%lld",&a,&b,&g)!=3)return 0;
   if(a < -28||a>28||b < -28||b>28||g < -2000000000||g>2000000000)valid=0;
   x[j]=(int)a;y[j]=(int)b;goal[j]=(int)g;
  }
  if(!valid){puts("? 0");continue;}
  solve(x,y);
 }
}
