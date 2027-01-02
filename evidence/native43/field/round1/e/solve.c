#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
typedef long long V __attribute__((vector_size(16)));
typedef union { V q[6]; long long x[12]; } Vec;
typedef struct { char op,cost; int l,r; } Node;
enum { CAP=100000, H=262144 };
static Vec v[CAP], goal;
static Node node[CAP];
static int ht[H], n, start[20],sol;
static long long trials;
static inline Vec apply(char op,Vec a,Vec b) {
 Vec c;
 for(int t=0;t<6;t++){
  V x=a.q[t],y=b.q[t],z;
  switch(op) {
   case '+':z=x+y;break;
   case '-':z=x-y;break;
   case '*':z=x*y;break;
   case 'm':z=x^((x^y)&(x<y));break;
   case 'n':z=x^((x^y)&(x>y));break;
   default:z=(x^(x>>63))-(x>>63);
  }
  c.q[t]=z;
 }
 return c;
}
static inline unsigned hash(Vec a){
 typedef unsigned U __attribute__((vector_size(16)));
 U s={0};for(int i=0;i<6;i++)s=s*917+(U)a.q[i];
 unsigned h=((unsigned)s[0]*211+s[1])*2503+s[2]; h=h*991+s[3];
 return h*2654435761u>>(32-18);
}
static inline int add(Vec a,char op,int l,int r,int cost) {
 trials++;
 unsigned h=hash(a);
 while(ht[h]){
  if(!memcmp(&v[ht[h]],&a,sizeof(Vec)))return 0;
  h=(h+1)&(H-1);
 }
 if(n>=CAP-3)return 0;
 int k=ht[h]=n++; v[k]=a; node[k]=(Node){op,cost,l,r};
 if(!memcmp(&a,&goal,sizeof(Vec))){sol=k;return cost<=5;}
 return 0;
}
static void emit(int k){
 Node s=node[k]; putchar(s.op);
 if(s.l)emit(s.l);
 if(s.r)emit(s.r);
}
static const char ops[]="+-*mn-";

static int best, answer, indexhead[32768],linkv[CAP], pos[3];
static int fee[CAP];
static int costof(char op,int l,int r){
 int c=fee[l]+fee[r]+10;
 if(op=='-'&&node[l].op=='0')c-=12;
 if(op=='a')c+=2;
 if(op=='+'&&node[r].op=='+'&&(node[r].l==l||node[r].r==l))c-=4;
 if(op=='*'&&l==r)c-=6;
 if(op=='+'&&l==r)c-=4;
 return c;
}
static void hit(char op,int l,int r,int wrap){
 int score=costof(op,l,r)+10*wrap;
 if(score>=best)return;
 best=score;
 node[n]=(Node){op,0,l,r};node[n+1]=(Node){'a',0,n,0};
 answer=n+wrap;
}
static unsigned key(int a,int b,int c){
 return ((unsigned)a*1000003u+(unsigned)b*1009u+(unsigned)c)*2654435761u>>17;
}
static void lookup(Vec g,int i,long long a,long long b,long long c,char op,int wrap){
 trials++;
 for(int j=indexhead[key(a,b,c)];j;j=linkv[j]){
  int l=op=='r'?j:i,r=op=='r'?i:j;
  if(fee[j]+fee[i]+10*wrap>best+4)continue;
  char f=op=='r'?'-':op;
  Vec w=apply(f,v[l],v[r]);
  if(wrap)w=apply('a',w,w);
  if(!memcmp(&w,&g,sizeof(Vec)))hit(f,l,r,wrap);
 }
}
// For abs(min(A,B)), neither may cross below -g. At each point a
// touch at -g suffices, or one must touch +g and the other be >= +g.
// Negating both branches gives the max case. A witness covers >=6 rows.
static void folded(Vec g,int flip){
 typedef struct {int lo,hi,above,id;} Edge;
 static Edge edges[CAP];
 int len=0;
 for(int i=1;i<n;i++){
  if(fee[i]+30>=best)continue;
  int a=0,b=0,c=0,k;trials++;
  for(k=0;k<12;k++){
   long long x=flip?-v[i].x[k]:v[i].x[k],y=g.x[k];
   if(x< -y)break;
   a|=(x== -y)<<k;b|=(x==y)<<k;c|=(x>=y)<<k;
  }
  if(k==12&&(a|b))edges[len++]=(Edge){a,b,c,i};
 }
 int budget=350000;
 for(int i=0;i<len;i++){
  Edge x=edges[i];
  if(__builtin_popcount(x.lo|x.hi)<6||fee[x.id]+30>=best)continue;
  for(int j=0;j<len;j++){
   Edge y=edges[j];
   if(!--budget)return;
   trials++;
   if((x.lo|y.lo|(x.hi&y.above)|(y.hi&x.above))==4095)
    hit(flip?'m':'n',x.id,y.id,1);
  }
 }
}
static void join(Vec g,int lim,int allowabs){
 int p=pos[0],q=pos[1],r=pos[2];
 int allpos=allowabs;for(int k=0;k<12;k++)allpos&=g.x[k]>=0;
 for(int i=1;i<lim;i++){
  if(fee[i]>best-10)continue;
  long long x=v[i].x[p],y=v[i].x[q],z=v[i].x[r];
  for(int mask=0;mask<(allpos?8:1);mask++){
   long long a=(mask&1)?-g.x[p]:g.x[p], b=(mask&2)?-g.x[q]:g.x[q], c=(mask&4)?-g.x[r]:g.x[r];
   if(!mask){
    lookup(g,i,a-x,b-y,c-z,'+',0);
    lookup(g,i,x-a,y-b,z-c,'-',0);
    lookup(g,i,a+x,b+y,c+z,'r',0);
    if(x&&y&&z&&a%x==0&&b%y==0&&c%z==0)lookup(g,i,a/x,b/y,c/z,'*',0);
   }
   if(allpos){
    lookup(g,i,a-x,b-y,c-z,'+',1);
    lookup(g,i,x-a,y-b,z-c,'-',1);
    if(x&&y&&z&&a%x==0&&b%y==0&&c%z==0)lookup(g,i,a/x,b/y,c/z,'*',1);
   }
  }
 }
 if(allpos){folded(g,0);folded(g,1);}
 // Branches must lie entirely to one side and jointly touch every point.
 for(int side=0;side<2;side++){
  int rep[4096]={0},used[4096],m=0;
  for(int i=1;i<n;i++){
   int mask=0,k=0;trials++;
   for(;k<12;k++){
    long long a=v[i].x[k],b=g.x[k]; if(side?a<b:a>b)break;
    mask|=(a==b)<<k;
   }
   if(k<12||!mask)continue;
   if(!rep[mask])used[m++]=mask;
   if(!rep[mask]||fee[i]<fee[rep[mask]])rep[mask]=i;
  }
  for(int i=0;i<m;i++)for(int j=i;j<m;j++)
   if((used[i]|used[j])==4095)hit(side?'n':'m',rep[used[i]],rep[used[j]],0);
 }
}
static int finish(void){
 best=1000;answer=0;
 memset(indexhead,0,sizeof(indexhead));
 for(int k=0;k<3;k++){
  int top=-1;
  for(int t=0;t<12;t++){
   int good=(goal.x[t]!=0)*500+llabs(v[1].x[t])+llabs(v[2].x[t]);
   for(int j=0;j<k;j++){
    int h=pos[j];
    if(t==h)good-=5000;
    if(v[1].x[t]==v[1].x[h]||v[2].x[t]==v[2].x[h])good-=40;
    if((v[1].x[t]<0)!=(v[1].x[h]<0))good+=15;
    if((v[2].x[t]<0)!=(v[2].x[h]<0))good+=15;
   }
   if(good>top)top=good,pos[k]=t;
  }
 }
 for(int i=n-1;i>0;i--){
  unsigned h=key(v[i].x[pos[0]],v[i].x[pos[1]],v[i].x[pos[2]]);
  linkv[i]=indexhead[h];indexhead[h]=i;
 }
 for(int i=1;i<n;i++)fee[i]=costof(node[i].op,node[i].l,node[i].r);
 if(sol)answer=sol,best=fee[sol];
 join(goal,n,1);
 // On failure only, pull a small outer context off the observations.
 // Search the residuals with the same index, bounding the inner left side.
 if(!answer){
  for(int i=1;i<start[4];i++){
   if(node[i].op=='0')continue;
   for(int f=0;f<4;f++){
    Vec g;
    if(f==0)g=apply('-',goal,v[i]);
    if(f==1)g=apply('-',v[i],goal);
    if(f==2)g=apply('+',goal,v[i]);
    if(f==3){
     int k;
     for(k=0;k<12;k++){
      long long a=v[i].x[k];
      if(!a||goal.x[k]%a)break;
      g.x[k]=goal.x[k]/a;
     }
     if(k!=12)continue;
    }
    join(g,start[5],0);
    if(answer){
     int l=f==2?answer:i,r=f==2?i:answer;
     node[n+2]=(Node){"+--*"[f],0,l,r};return n+2;
    }
   }
   if(i>=6)break;
  }
 }
 return answer;
}
static int solve(Vec x,Vec y){
 n=1;trials=sol=0; memset(ht,0,sizeof(ht));
 start[1]=1;
 Vec z={0},one={0};for(int i=0;i<12;i++)one.x[i]=1;
 if(add(x,'x',0,0,1)||add(y,'y',0,0,1)||add(z,'0',0,0,1)||add(one,'1',0,0,1))return sol;
 for(int c=2;c<=7;c++){
  start[c]=n;
  for(int i=start[c-1];i<start[c];i++)
   if(add(apply('a',v[i],z),'a',i,0,c))return sol;
  for(int d=1;d*2<c;d++){
   int e=c-1-d;
   for(int i=start[d];i<start[d+1];i++)
    for(int j=d==e?i:start[e];j<start[e+1];j++){
     for(int o=0;o<6;o++){
      int l=o==5?j:i,r=o==5?i:j;
      if(add(apply(ops[o],v[l],v[r]),ops[o],l,r,c))return sol;
     }
    }
  }
 }
 start[8]=n;
 int zero=0;
 for(int i=1;i<start[2];i++)if(!memcmp(&v[i],&z,sizeof(z)))zero=i;
 for(int i=start[6];i<start[8];i++){
  add(apply('-',z,v[i]),'-',zero,i,9);
  add(apply('a',v[i],z),'a',i,0,8);
  add(apply('+',v[i],v[i]),'+',i,i,9);
 }
 for(int i=start[3];i<start[6];i++)add(apply('*',v[i],v[i]),'*',i,i,9);
 return finish();
}
int main(void){
 Vec x,y; int tasks=0;
 while(1){
  for(int i=0;i<12;i++)if(scanf("%lld%lld%lld",&x.x[i],&y.x[i],&goal.x[i])!=3)goto done;
  int safe=1;
  for(int i=0;i<12;i++)if(x.x[i]<-32||x.x[i]>32||y.x[i]<-32||y.x[i]>32||goal.x[i]<-(1LL<<60)||goal.x[i]>(1LL<<60))safe=0;
  trials=0;
  int k=safe?solve(x,y):0;
  if(k)emit(k);else putchar('?');
  printf(" %lld\n",trials);tasks++;
 }
done:
#ifdef STATS
 fprintf(stderr,"%d tasks %.3f ms each\n",tasks,clock()*1000./CLOCKS_PER_SEC/tasks);
#endif
 return 0;
}
