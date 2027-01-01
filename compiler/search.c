#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
enum {N=12,M=113000,H=262144,S=256};
typedef struct {int a[N];} Vec;
typedef struct {int l,r,c; char op;} Tree;
static Vec v[M],goal;
static Tree t[M],winner;
static int seen[H],n,end[11],score,fold,nonneg,tries;
static int heads[65536],next[M],row[N][S],links[N][M];

static long long op(char f,long long a,long long b){
 switch(f){
 case '+':return a+b; case '-':return a-b; case '*':return a*b;
 case 'm':return a>b?a:b; case 'n':return a<b?a:b;
 case 'a':return llabs(a); default:return -a;
 }
}
static void print(Tree e){
 if(e.op=='~')printf("-0");else putchar(e.op);
 if(e.l)print(t[e.l]);
 if(e.r)print(t[e.r]);
}
static void offer(Tree u,int a){
 int q=8*(u.c+a)-a;
 if(q<score){score=q;winner=u;fold=a;}
}
static void add(Tree u,Vec w){
 tries++;
 unsigned h=0;
 for(int k=0;k<N;k++)h=h*16777619u+w.a[k];
 h=(h*2654435769u)>>(32-18);
 while(seen[h]){
  if(!memcmp(v+seen[h],&w,sizeof w))return;
  h=(h+1)&(H-1);
 }
 if(n>=M-1)return;
 seen[h]=++n;v[n]=w;t[n]=u;
 if(!memcmp(&w,&goal,sizeof w))offer(u,0);
}
static void gen(int c,int i,int j,char f){
 Vec w;for(int k=0;k<N;k++)w.a[k]=op(f,v[i].a[k],v[j].a[k]);
 add((Tree){i,j,c,f},w);
}
static void layer(int c){
 for(int i=end[c-2]+1;i<=end[c-1];i++){
  if(c==2)gen(c,i,0,'~');
  gen(c,i,0,'a');
 }
 for(int a=1;a*2<c;a++){
  int b=c-1-a;
  for(int i=end[a-1]+1;i<=end[a];i++)
  for(int j=end[b-1]+1;j<=end[b];j++)if(j>=i){
   gen(c,i,j,'+');gen(c,i,j,'-');gen(c,j,i,'-');
   gen(c,i,j,'*');gen(c,i,j,'m');gen(c,i,j,'n');
  }
 }
 end[c]=n;
}
// Each subtree is a point in observation space. A single relational join
// checks both ordinary and sign-folded roots. Verify every coordinate.
static void test(int i,int j,char f,int a){
 tries++;
 Tree u={i,j,t[i].c+t[j].c+1,f};
 if((u.c+a)*8-a>=score)return;
 for(int k=0;k<N;k++){
  long long z=op(f,v[i].a[k],v[j].a[k]);
  if((a?llabs(z):z)!=goal.a[k])return;
 }
 offer(u,a);
}
static unsigned key(int x,int y,int z){
 return (x*3128534119u+y*1867937057u+z*2571272893u)>>16;
}
static void join(void){
 int built[N]={1};
 memset(heads,0,sizeof heads);memset(row,0,sizeof row);
 for(int i=n;i>0;i--){
  int *u=v[i].a;
  unsigned h=key(u[0],u[1],u[2]);next[i]=heads[h];heads[h]=i;
  for(int k=0;k<1;k++){
   int *p=&row[k][u[k]&(S-1)];links[k][i]=*p;*p=i;
  }
 }
 for(int a=nonneg;a>=0;a--){
  // A selector must copy one of its children at each observation.
  // Orient A to cover point 0. B must cover the first point A misses.
  for(int s=0;s<=a;s++){
   int value=s?-goal.a[0]:goal.a[0];
   for(int i=row[0][value&255];i;i=links[0][i]){
    if(v[i].a[0]!=value)continue;
    int k=1;
    while(k<N&&(v[i].a[k]==goal.a[k]||(a&&v[i].a[k]==-goal.a[k])))k++;
    if(k==N)continue;
    int mn=1,mx=1;
    for(int m=0;m<N;m++){
     int x=v[i].a[m],g=goal.a[m];
     mn&=x>=(a?-g:g);mx&=x<=g;
    }
    if(!mn&&!mx)continue;
    if(!built[k]){
     built[k]=1;
     for(int j=n;j>0;j--){
      int *p=&row[k][v[j].a[k]&255];links[k][j]=*p;*p=j;
     }
    }
    for(int b=0;b<=a;b++){
     int y=b?-goal.a[k]:goal.a[k];
     for(int j=row[k][y&255];j;j=links[k][j]){
      if((t[i].c+t[j].c+1+a)*8-a>=score)break;
      if(tries>1800000)return;
      if(mx)test(i,j,'m',a);if(mn)test(i,j,'n',a);
     }
    }
   }
  }
  // Arithmetic roots determine their partner at three selected points.
  for(int i=1;i<=n&&(2*t[i].c+1+a)*8-a<score;i++){
   for(int f=0;f<4-a;f++){
    int b[3][2],k=0;
    for(;k<3;k++){
     int x=v[i].a[k],y=goal.a[k];
     if(f==2&&(!x||y%x))break;
     for(int s=0;s<=a;s++,y=-y)
      b[k][s]=f==0?y-x:f==1?x-y:f==2?y/x:y+x;
    }
    if(k<3)continue;
    for(int mask=0;mask<(a?8:1);mask++){
     unsigned h=key(b[0][mask&1],b[1][mask>>1&1],b[2][mask>>2]);
     if(++tries>1800000)return;
     for(int j=heads[h];j;j=next[j]){
      if((t[i].c+t[j].c+1+a)*8-a>=score)break;
      if(f==3)test(j,i,'-',a);else test(i,j,"+-*"[f],a);
     }
    }
   }
  }
 }
}
static void solve(Vec x,Vec y){
 n=tries=0;score=1000;nonneg=1;memset(seen,0,sizeof seen);
 for(int k=0;k<N;k++)if(goal.a[k]<0)nonneg=0;
 for(int k=0;k<3;k++){
  int p=k;for(int j=k+1;j<N;j++)if(abs(goal.a[j])>abs(goal.a[p]))p=j;
  Vec *w[]={&goal,&x,&y};
  for(int j=0;j<3;j++){int *u=w[j]->a,b=u[p];u[p]=u[k];u[k]=b;}
 }
 Vec z={0};
 add((Tree){0,0,1,'x'},x);add((Tree){0,0,1,'y'},y);add((Tree){0,0,1,'0'},z);
 for(int j=0;j<N;j++)z.a[j]=1;
 add((Tree){0,0,1,'1'},z);end[1]=n;
 for(int c=2;c<=9&&score>c*8;c++){
  layer(c);
  if(c>=6&&score>c*8)join();
  if(c>=6&&score<=(c+4)*8)break;
  if(tries>1800000)break;
 }
 if(score==1000)putchar('?');else{if(fold)putchar('a');print(winner);}
 printf(" %d\n",tries);
}
int main(void){
 Vec x,y;
 for(;;){
  int ok=1;
  for(int i=0;i<N;i++){
   long long a,b,c;if(scanf("%lld%lld%lld",&a,&b,&c)!=3)return 0;
   if(a< -28||a>28||b< -28||b>28||c< -1500000000||c>1500000000)ok=0;
   x.a[i]=a;y.a[i]=b;goal.a[i]=c;
  }
  if(ok)solve(x,y);else puts("? 0");
 }
}
