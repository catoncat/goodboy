#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#define N 12
#define CAP 90000
#define H 131072
#define DEPTH 9
typedef int V[N];
typedef struct { int l,r; char op,len; short pen; } Node;
static V val[CAP],goal;
static Node t[CAP];
static unsigned sig[CAP], ht[H],w[N];
static int start[24],nr,tries,best,bl,br;
static char bo,head,wrap;
static int atom,bw;
static int ba,positive,pivot;
static unsigned hash(const int *v){
 unsigned h=0;
 for(int j=0;j<N;j++) h+=w[j]*v[j];
 return h;
}
static int idx(unsigned h){return (h*2654435761u)>>(32-17);}
static int weight(char op){return op=='m'||op=='n'?4:op=='a'?3:op=='1'?4:op=='0'?2:op=='-'?1:0;}
static void proposal(char op,int l,int r,int outer){
 int sc=100*(t[l].len+t[r].len+!!op+outer)+t[l].pen+t[r].pen+weight(op)+outer*weight('a')-(op=='-'&&t[l].op=='0'?108:0);
 if(wrap)sc+=200;
 if(sc<best)best=sc,bl=l,br=r,bo=op,ba=outer,head=wrap,bw=atom;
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
 tries+=4;
#define CK(op,expr,gate) if(gate){int j=0;while(j<N&&abs(expr)==goal[j])j++;if(j==N)proposal(op,i,k,1);}
 CK('+',a[j]+b[j],abs(u+v)==g)
 CK('-',a[j]-b[j],abs(u-v)==g)
 CK('m',a[j]>b[j]?a[j]:b[j],abs(u>v?u:v)==g)
 CK('n',a[j]<b[j]?a[j]:b[j],abs(u<v?u:v)==g)
}
// A nonzero observation forces both factors to be divisors.
static void factors(int end){
 static int slots[16384],next[CAP];
 memset(slots,0,sizeof(slots));
 for(int i=1;i<end;i++){
  unsigned h=0,q=0;
  int j=0;tries++;
  for(;j<N;j++)if(goal[j]){
   int d=val[i][j];
   if(!d||goal[j]%d)break;
   h+=w[j]*abs(d);q+=w[j]*abs(goal[j]/d);
  }
  if(j<N)continue;
  h=(h*2654435761u)>>18;q=(q*2654435761u)>>18;
  next[i]=slots[h];slots[h]=i;
  int fuel=192;
  for(int r=slots[q];r&&fuel--;r=next[r]){
   int e=1,a=positive;
   tries++;
   for(j=0;j<N&&(e||a);j++){
    long long x=(long long)val[i][j]*val[r][j];
    e&=x==goal[j];a&=llabs(x)==goal[j];
   }
   if(e||a)proposal('*',i,r,!e);
  }
 }
}
static void residuals(void){
 V g;memcpy(g,goal,sizeof(g));
 for(atom=1;atom<start[2];atom++)for(int sign=-1;sign<=1;sign+=2){
  wrap=sign==1?'+':'-';
  positive=1;
  for(int j=0;j<N;j++){
   goal[j]=(g[j]-val[atom][j])*sign;
   if(goal[j]<0)positive=0;
  }
  if(t[atom].op!='0'||sign<0)factors(start[9]);
 }
 wrap=0;memcpy(goal,g,sizeof(g));
}
static void print(int i){if(i){putchar(t[i].op);print(t[i].l);print(t[i].r);}}
// For fixed slopes the tightest supporting intercept is determined.
// Cover all equality rows with a low-cost max (or min) of supports.
typedef struct { int mask,cost; char e[40]; } Plane;
static Plane pl[81];
static int memo[4096],pick[4096],np;
static int cover(int m){
 if(!m)return 0;
 if(memo[m])return memo[m];
 int bestcost=1000000;
 for(int i=0;i<np;i++)if(pl[i].mask&(m&-m)){
  tries++;
  int cost=pl[i].cost+cover(m&~pl[i].mask);
  if(cost<bestcost)bestcost=cost,pick[m]=i;
 }
 return memo[m]=bestcost;
}
static void linear(char *e,int a,int b,int c){
 int k[3]={a,b,c},p=0;
 for(int sign=1;sign>=-1;sign-=2)
  for(int i=0;i<3;i++)for(int j=0;j<sign*k[i];j++){
   if(!p&&sign<0)e[p++]='0';
   if(p){memmove(e+1,e,p);e[0]=sign>0?'+':'-';p++;}
   e[p++]="xy1"[i];
  }
 if(!p)e[p++]='0';
 e[p]=0;
}
static int envelope(V x,V y,int limit){
 int win=1000000;
 char result[512];
 for(int sign=1;sign>=-1;sign-=2){
  np=0;int all=0;
  for(int a=-4;a<=4;a++)for(int b=-4;b<=4;b++){
   int c=INT32_MAX,m=0;
   tries++;
   for(int j=0;j<N;j++){
    int z=sign*(goal[j]-a*x[j]-b*y[j]);
    if(z<c)c=z,m=0;
    if(z==c)m|=1<<j;
   }
   if(abs(c)>limit)continue;
   Plane *f=pl+np++;
   f->mask=m;all|=m;
   linear(f->e,a,b,c*sign);
   f->cost=7+(int)strlen(f->e)+3*abs(c);
  }
  if(all!=4095)continue;
  memset(memo,0,sizeof(memo));
  int score=cover(all),p=0;
  if(score>=win)continue;
  while(all){
   Plane *f=pl+pick[all];
   all&=~f->mask;
   if(all)result[p++]=sign>0?'m':'n';
   strcpy(result+p,f->e);p+=strlen(f->e);
  }
  win=score;
 }
 if(win>=96)return 0;
 printf("%s %d\n",result,tries);
 return 1;
}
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
  if(positive&&best/100>s+2){
   for(int a=1;a<=s&&a+s<=10&&a<=4;a++)
    for(int i=start[a];i<start[a+1];i++)for(int k=(a==s?i:start[s]);k<nr;k++)paircheck(i,k);
  }
  if(s>=3&&best/100>s+2)factors(nr);
  // A homogeneous envelope has fewer free parameters than a translated one.
  if(s==3&&best/100>5&&envelope(x,y,0))return;
  if(s==5&&best/100>9&&envelope(x,y,4))return;
  if(best/100<=s+2 && s>=3)break;
  if(s>=7&&best/100<=11)break;
 }
 if(best/100>11)residuals();
 if(best==99999)putchar('?');else{if(head){putchar(head);print(bw);}if(ba)putchar('a');if(bo)putchar(bo);print(bl);print(br);}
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
