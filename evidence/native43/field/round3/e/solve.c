#include <stdio.h>
#include <stdlib.h>
#include <string.h>
typedef long long I;
typedef struct {I x[12];} Row;
enum {N=40000,H=65536};
static Row v[N],goal;
static struct Term {int a,b;char op;} t[N];
static int tab[H],next[N],cost[N],lo[10],n,best,root;
static I tries;
static Row calc(char op,Row a,Row b){
 Row z;
 for(int k=0;k<12;k++){
  I x=a.x[k],y=b.x[k];
  z.x[k]=op=='+'?x+y:op=='-'?x-y:op=='*'?x*y:op=='a'?llabs(x):
          op=='m'?(x>y?x:y):(x<y?x:y);
 }
 return z;
}
static void emit(int i){
 if(!i)return;
 putchar(t[i].op);emit(t[i].a);emit(t[i].b);
}
static int add(Row a,char op,int l,int r,int c){
 tries++;
 unsigned h=0;
 for(int j=0;j<12;j++)h=h*137+a.x[j];
 h=(h*2654435761u)>>16;
 while(tab[h]){
  if(!memcmp(&a,&v[tab[h]],sizeof a))return 0;
  h=(h+1)%H;
 }
 if(n>=N-4)return 0;
 int i=tab[h]=n++;
 v[i]=a;t[i]=(struct Term){l,r,op};cost[i]=c;
 if(!memcmp(&a,&goal,sizeof a)){root=i;best=c;return c<7;}
 return 0;
}
static unsigned key(I x,I y,I z){
 return ((unsigned)x*1000003u+(unsigned)y*1009u+(unsigned)z)*2654435761u>>16;
}
static void test(Row g,int a,int b,char op,int fold){
 int c=cost[a]+cost[b]+1+fold;
 if(c>=best)return;
 tries++;
 for(int k=11;k>=0;k--){
  I x=v[a].x[k],y=v[b].x[k];
  I z=op=='+'?x+y:op=='-'?x-y:op=='*'?x*y:op=='m'?(x>y?x:y):(x<y?x:y);
  if((fold?llabs(z):z)!=g.x[k])return;
 }
 best=c;t[n]=(struct Term){a,b,op};t[n+1]=(struct Term){n,0,'a'};root=n+fold;
}
// A branch returning an extremum must copy one of its operands on each row.
// Absolute value preserves this property up to sign.
static void branches(Row g,int fold,int limit){
 static int ids[N],masks[N];
 int len=0;
 for(int i=1;i<limit&&cost[i]+2+fold<best;i++){
  int m=0;
  for(int k=0;k<12;k++){
   I a=v[i].x[k],b=g.x[k];
   m|=(a==b||(fold&&a==-b))<<k;
  }
  if(m)ids[len]=i,masks[len++]=m;
  tries++;
 }
 int fuel=250000;
 for(int i=0;i<len;i++){
  if(__builtin_popcount(masks[i])<6)continue;
  for(int j=0;j<len&&cost[ids[i]]+cost[ids[j]]+1+fold<best;j++){
   if(!--fuel)return;
   if((masks[i]|masks[j])!=4095)continue;
   test(g,ids[i],ids[j],'m',fold);
   test(g,ids[i],ids[j],'n',fold);
  }
 }
}
static void join(Row g,int lim,int folds){
 for(int k=0;k<12;k++)if(g.x[k]<0)folds=0;
 for(int i=1;i<lim&&2*cost[i]+1<best;i++){
  I x=v[i].x[0],y=v[i].x[1],z=v[i].x[2];
  for(int s=0;s<(folds?9:1);s++){
   I a=s&1?-g.x[0]:g.x[0],b=s&2?-g.x[1]:g.x[1],c=s&4?-g.x[2]:g.x[2];
   unsigned h[]={key(a-x,b-y,c-z),key(x-a,y-b,z-c),key(a+x,b+y,c+z),0};
   int mul=x&&y&&z&&!(a%x||b%y||c%z);
   if(mul)h[3]=key(a/x,b/y,c/z);
   for(int o=0;o<3+mul;o++){
    if(o==2&&s)continue;
    tries++;
    int budget=96;
    for(int j=tab[h[o]];j&&budget--&&cost[i]+cost[j]+1+(s!=0)<best;j=next[j])
     test(g,o==2?j:i,o==2?i:j,"+--*"[o],s!=0);
   }
  }
 }
 branches(g,0,lim==n?n:lo[7]);
 if(folds&&best>7)branches(g,1,n);
}
static void index_join(void){
 memset(tab,0,sizeof tab);
 for(int i=n-1;i;i--){
  unsigned h=key(v[i].x[0],v[i].x[1],v[i].x[2]);
  next[i]=tab[h];tab[h]=i;
 }
 join(goal,n,1);
}
// For any slopes (a,b), the largest intercept of an affine minorant is
// min_i(goal_i-a*x_i-b*y_i). Its contacts are the rows it can explain.
// Minimum-length set cover over contacts yields an exact max of planes.
// Majorants work dually. Several equally short covers may extrapolate differently.
typedef struct {char s[96];int mask;} Plane;
static char envelope[96];
static int hull_cost;
static int plane(char *buf,int a,int b,int c){
 int d[]={a,b,c},len=0;
 for(int sign=1;sign>=-1;sign-=2)
  for(int i=0;i<3;i++)if(sign*d[i]>0){
   int w=sign*d[i];
   if(!len&&sign<0)buf[len++]='0';
   if(len){memmove(buf+1,buf,len);buf[0]=sign>0?'+':'-';len++;}
   for(int k=1;k<w;k++)buf[len++]='+';
   while(w--)buf[len++]="xy1"[i];
  }
 if(!len)buf[len++]='0';
 buf[len]=0;return len;
}
static void hull(Row x,Row y,int dir){
 Plane p[169];
 int m=0,covered=0;
 for(int a=-6;a<=6;a++)for(int b=-6;b<=6;b++){
  I c=1LL<<62;
  int mask=0;
  tries++;
  for(int k=0;k<12;k++){
   I r=dir*(goal.x[k]-a*x.x[k]-b*y.x[k]);
   if(r<c)c=r,mask=0;
   if(r==c)mask|=1<<k;
  }
  if(llabs(c)>10)continue;
  p[m].mask=mask;
  plane(p[m].s,a,b,dir*c);
  covered|=mask;m++;
 }
 if(covered!=4095)return;
 int dp[4096],prev[4096],pick[4096];
 memset(dp,63,sizeof dp);dp[0]=0;
 for(int s=0;s<4095;s++)if(dp[s]<96){
  int need=(s+1)&~s;
  for(int i=0;i<m;i++)if(p[i].mask&need){
   tries++;
   int h=s|p[i].mask;
   int w=dp[s]+(s!=0)+(int)strlen(p[i].s);
   if(w<dp[h])dp[h]=w,prev[h]=s,pick[h]=i;
  }
 }
 if(dp[4095]>=hull_cost)return;
 int k=0;
 for(int s=4095;s;s=prev[s]){
  if(prev[s])envelope[k++]=dir==1?'m':'n';
  strcpy(envelope+k,p[pick[s]].s);
  k+=strlen(envelope+k);
 }
 hull_cost=k;
}

static void solve(Row x,Row y){
 Row zero={0},one={0};
 for(int k=0;k<12;k++)one.x[k]=1;
 n=1;root=0;best=100;tries=0;hull_cost=96;
 memset(tab,0,sizeof tab);
 lo[1]=1;
 if(add(zero,'0',0,0,1)||add(one,'1',0,0,1)||add(x,'x',0,0,1)||add(y,'y',0,0,1))return;
 for(int c=2;c<=7;c++){
  if(c==7){
   hull(x,y,1);hull(x,y,-1);
   if(hull_cost<96)return;
  }
  lo[c]=n;
  for(int i=lo[c-1];i<lo[c];i++)
   if(add(calc('-',zero,v[i]),'-',1,i,c)||add(calc('a',v[i],zero),'a',i,0,c))return;
  for(int d=1;2*d<c;d++){
   int e=c-1-d;
   for(int i=lo[d];i<lo[d+1];i++)
    for(int j=d==e?i:lo[e];j<lo[e+1];j++)
     for(int o=0;o<6;o++){
      int a=o==5?j:i,b=o==5?i:j;
      char op="+-*mn-"[o];
      if(add(calc(op,v[a],v[b]),op,a,b,c))return;
     }
  }
 }
 index_join();
 if(root)return;
 int end=n;
 for(int i=lo[5];i<end;i++){
  add(calc('-',zero,v[i]),'-',1,i,8);
  add(calc('+',v[i],v[i]),'+',i,i,8);
  add(calc('a',v[i],zero),'a',i,0,8);
 }
 index_join();
 if(root)return;
 for(int i=2;i<lo[4];i++)for(int d=0;d<3;d++){
  Row g=d==0?calc('-',goal,v[i]):d==1?calc('-',v[i],goal):calc('+',goal,v[i]);
  join(g,lo[6],0);
  if(root){
   t[n+2]=(struct Term){d==2?root:i,d==2?i:root,"+--"[d]};
   root=n+2;return;
  }
 }
}
int main(void){
 Row x,y;
 while(1){
  int ok=1;
  for(int i=0;i<12;i++){
   I a,b,c;if(scanf("%lld%lld%lld",&a,&b,&c)!=3)return 0;
   if(a< -32||a>32||b< -32||b>32||c< -(1LL<<60)||c>1LL<<60)ok=0;
   int j=i;while(ok&&j&&((c!=0)>(goal.x[j-1]!=0)||
    ((c!=0)==(goal.x[j-1]!=0)&&llabs(a*b)>llabs(x.x[j-1]*y.x[j-1])))){
    x.x[j]=x.x[j-1];y.x[j]=y.x[j-1];goal.x[j]=goal.x[j-1];j--;
   }
   x.x[j]=a;y.x[j]=b;goal.x[j]=c;
  }
  if(!ok){puts("? 0");continue;}
  solve(x,y);
  if(hull_cost<96)fputs(envelope,stdout);else if(root)emit(root);else putchar('?');
  printf(" %lld\n",tries);
 }
}
