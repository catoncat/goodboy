#include <cstdio>
#include <cstdint>
#include <cstring>
#include <algorithm>
using namespace std;
using U=uint32_t;
constexpr int D=12,H=1<<18,N=140000;
struct V{int x[D];};
struct E{V v;U h;int a,b;char op,c;};
E e[N];
V y;
int h[H],edge[15],n,tries,win,A,B,full,match[2][4096],list[2][4096],len[2];
char root;
U weight[D],target;
U key(V v){
 U r=0;for(int k=0;k<D;k++)r+=weight[k]*v.x[k];return r;
}
int slot(U s){return s*2654435769u>>14;}
void save(int a,int b,char op,int cost){
 if(cost<win||(cost==win&&!b&&B&&root=='*'))win=cost,A=a,B=b,root=op;
}
void emit(int a){
 if(!a)return;
 if(e[a].op=='~')printf("-0");else putchar(e[a].op);
 emit(e[a].a);emit(e[a].b);
}
void push(V v,int c,char op,int a=0,int b=0){
 tries++;
 // A short solution exists. Stream the last layer for magnitude matches only.
 if(c==9&&win<=13){
  if(!full||abs(v.x[0])!=y.x[0])return;
  int k=1;while(k<D&&abs(v.x[k])==y.x[k])k++;
  if(k==D&&n<N){
   e[n]={v,0,a,b,op,(char)c};
   if(!memcmp(&v,&y,sizeof v))save(n,0,0,c);else save(n,0,'a',c+1);
   ++n;
  }
  return;
 }
 U s=key(v);int i=slot(s);
 while(h[i]){
  auto &z=e[h[i]];
  if(z.h==s&&!memcmp(&v,&z.v,sizeof v))return;
  i=(i+1)&(H-1);
 }
 if(n==N)return;
 e[n]={v,s,a,b,op,(char)c};h[i]=n;
 if(s==target&&!memcmp(&v,&y,sizeof v))save(n,0,0,c);
 if(full&&c+1<=win){
  int k=0;while(k<D&&abs(v.x[k])==y.x[k])k++;
  if(k==D)save(n,0,'a',c+1);
 }
 n++;
}
template<char op> void combine(int a,int b,int c){
 V v;
 for(int k=0;k<D;k++){
  int p=e[a].v.x[k],q=e[b].v.x[k];
  v.x[k]=op=='+'?p+q:op=='-'?p-q:op=='*'?p*q:op=='m'?max(p,q):min(p,q);
 }
 push(v,c,op,a,b);
}
template<char op>void lookup(int a,U wanted){
 tries++;
 for(int i=slot(wanted);h[i];i=(i+1)&(H-1)){
  int b=h[i],c=e[a].c+e[b].c+1;
  if(e[b].h!=wanted||c>=win)continue;
  int k=0;
  for(;k<D;k++){
   int p=e[a].v.x[k],q=e[b].v.x[k];
   if((op=='+'?p+q:op=='-'?p-q:op=='r'?q-p:1LL*p*q)!=y.x[k])break;
  }
  if(k==D){
   if(op=='r')save(b,a,'-',c);else save(a,b,op,c);
   return;
  }
 }
}
void join(int first){
 for(int a=first;a<n&&e[a].c+2<win;a++){
  auto &z=e[a];
  lookup<'+'>(a,target-z.h);lookup<'-'>(a,z.h-target);lookup<'r'>(a,target+z.h);
  U t=0;int k=0;
  for(;k<D;k++){
   int p=z.v.x[k],q=y.x[k];
   if(!q)continue;
   if(!p||q%p)break;
   t+=weight[k]*(q/p);
  }
  if(k==D)lookup<'*'>(a,t);
  int l=0,r=0;
  for(k=0;k<D;k++){
   l|=(z.v.x[k]<y.x[k])<<k;
   r|=(z.v.x[k]>y.x[k])<<k;
  }
  // Missing rows of two valid one-sided bounds must be disjoint.
  int s=!!r,m=l|r;
  if((l&&r)||m==4095||match[s][m])continue;
  match[s][m]=a;
  for(int i=0;i<len[s];i++){
   int j=list[s][i],b=match[s][j],c=z.c+e[b].c+1;
   if(c>=win)break;
   tries++;
   if(!(j&m)){save(a,b,s?'n':'m',c);break;}
  }
  list[s][len[s]++]=m;
 }
}
// A directional slope (a,b) under a ceiling has just one possible
// intercept if it touches any sample: min_i(f_i-a*x_i-b*y_i).
// The dual uses max. Cover all observations at minimum description cost.
#include <string>
#include <numeric>
using namespace std;
string scale(int a,char atom){
 if(a<0)return "-0"+scale(-a,atom);
 if(a==1)return string(1,atom);
 if(!a)return "";
 if(a<4)return "+"+string(1,atom)+scale(a-1,atom);
 if(a&1)return "+"+string(1,atom)+scale(a-1,atom);
 return "*+11"+scale(a/2,atom);
}
string plane(int a,int b,int c){
 string s;
 for(auto u:{make_pair(a,'x'),make_pair(b,'y'),make_pair(c,'1')}){
  if(!u.first)continue;
  if(s.empty())s=scale(u.first,u.second);
  else s=string(u.first>0?"+":"-")+s+scale(abs(u.first),u.second);
 }
 return s.empty()?"0":s;
}
// Necessary but not sufficient for a homogeneous integer linear lattice.
bool homogeneous(V x,V w){
 for(int k=0;k<D;k++){
  int g=gcd(x.x[k],w.x[k]);
  if(!g?y.x[k]!=0:y.x[k]%g!=0)return false;
 }
 return true;
}
struct Facet{int a,b,c,weight;};
string hull(V x,V w,bool cone){
 constexpr int all=4095;
 string answer;int best=100000;
 for(int dir:{1,-1}){
  Facet f[4096]={};int active[4096],count=0,touched=0;
  for(int a=-6;a<=6;a++)for(int b=-6;b<=6;b++){
   tries++;
   int c=1000000001,m=0;
   for(int k=0;k<D;k++){
    int q=dir*y.x[k]-a*x.x[k]-b*w.x[k];
    if(q<c)c=q,m=0;
    if(q==c)m|=1<<k;
   }
   if((cone&&c)||abs(c)>64)continue;
   int cost=16+2*(abs(a)+abs(b))+(c?5+abs(c):0);
   if(!f[m].weight)active[count++]=m;
   if(!f[m].weight||cost<f[m].weight)f[m]={dir*a,dir*b,dir*c,cost};
   touched|=m;
  }
  if(touched!=all)continue;
  int dp[4096],pre[4096],use[4096];
  fill(dp,dp+4096,100000);dp[0]=0;
  for(int i=0;i<all;i++)if(dp[i]<best){
   int bit=(i+1)&~i;
   for(int j=0;j<count;j++){
    int m=active[j];if(!(bit&m))continue;
    tries++;
    int next=i|m,cost=dp[i]+f[m].weight;
    if(cost<dp[next])dp[next]=cost,pre[next]=i,use[next]=m;
   }
  }
  if(dp[all]>=best)continue;
  string s;
  for(int i=all;i;i=pre[i]){
   auto z=f[use[i]];
   auto t=plane(z.a,z.b,z.c);
   s=s.empty()?t:string(dir>0?"m":"n")+s+t;
  }
  if(s.size()<=95)answer=s,best=dp[all];
 }
 return answer;
}

void solve(V x,V w){
 tries=0;win=99;full=1;U r=1;int nz=0;
 bool cone=homogeneous(x,w);
 auto candidate=hull(x,w,cone);
 if(!candidate.empty()){printf("%s %d\n",candidate.c_str(),tries);return;}
 for(int q:y.x){full&=q>=0;nz+=q!=0;}
 // When enough outputs are nonzero, omit zeros from all hash keys.
 // Division now uses the same index as addition. Verify every row.
 for(int k=0;k<D;k++){
  r=r*1664525u+1013904223u;
  weight[k]=y.x[k]||nz<6?r:0;
 }
 target=key(y);
 // Try a homogeneous component bank first. The root may still multiply.
 for(int phase=cone;phase>=0;--phase){
  memset(h,0,sizeof h);memset(match,0,sizeof match);len[0]=len[1]=0;n=1;
  V one;for(int &i:one.x)i=1;
  edge[1]=1;
  push(x,1,'x');push(w,1,'y');push({},1,'0');if(!phase)push(one,1,'1');
  for(int c=2;c<=(phase?11:9)&&c<win;c++){
   if(c==9&&win<=13&&!full)break;
   edge[c]=n;
   for(int a=edge[c-1];a<edge[c];a++){
    V v=e[a].v;
    for(auto &p:v.x)p=-p;
    push(v,c,'~',a);
    for(auto &p:v.x)p=abs(p);
    push(v,c,'a',a);
   }
   for(int i=1,j=c-2;i<=j;i++,j--)
    for(int a=edge[i];a<edge[i+1];a++)
     for(int b=i==j?a:edge[j];b<edge[j+1];b++){
      combine<'+'> (a,b,c);combine<'-'> (a,b,c);combine<'-'> (b,a,c);
      if(!phase)combine<'*'> (a,b,c);
      combine<'m'> (a,b,c);combine<'n'> (a,b,c);
     }
   if(c>=6&&c+2<win)join(c==6?1:edge[c]);
  }
  if(win<99)break;
 }
 if(win==99){
  auto s=cone?hull(x,w,false):string();printf("%s",s.empty()?"?":s.c_str());
 }else{if(root)putchar(root);emit(A);emit(B);}
 printf(" %d\n",tries);
}
int main(){
 V x,w;
 for(;;){
  bool ok=true;
  for(int k=0;k<D;k++){
   long long a,b,c;
   if(scanf("%lld%lld%lld",&a,&b,&c)!=3)return 0;
   if(a< -30||a>30||b< -30||b>30||c>1000000000||c< -1000000000)ok=false;
   x.x[k]=a;w.x[k]=b;y.x[k]=c;
  }
  if(ok)solve(x,w);else puts("? 0");
 }
}
