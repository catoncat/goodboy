#include <cstdio>
#include <cstdint>
#include <cstring>
#include <string>
#include <algorithm>
using namespace std;
constexpr int D=12, N=170000, H=1<<19;
using U=uint32_t;
struct V {int v[D];};
// Linear over the ring modulo 2^32. Every hit is checked on all 12 rows.
static inline U sig(const V& a){
 U s=0;
 static const U w[]={123456791u,3812712133u,2397010417u,1597334677u,3697271u,37913791u,234196613u,4793713u,41694723u,425708893u,3266489917u,374761393u};
 for(int i=0;i<D;i++)s+=w[i]*U(a.v[i]);
 return s;
}
struct Node{V z; U h; int l,r; char op,size;};
Node t[N];
int ht[H],beg[18],cnt,attempt,ans;
U epoch,mark[H],goalh;
V goal;
int folded;bool positive;
static inline int addr(U h){return (h*2654435769u)>>(32-19);}
static inline int put(const V& v,int size,char op,int l=0,int r=0){
 ++attempt;
 U h=sig(v);
 int i=addr(h);
 while(mark[i]==epoch){
  int j=ht[i];if(t[j].h==h && !memcmp(&t[j].z,&v,sizeof v))return j;
  i=(i+1)&(H-1);
 }
 if(cnt>=N)return 0;
 mark[i]=epoch; ht[i]=cnt;
 t[cnt]={v,h,l,r,op,(char)size};
 if(h==goalh&&!memcmp(&v,&goal,sizeof v)) ans=cnt;
 if(positive&&!folded&&abs(v.v[0])==goal.v[0]){
  int k=1;for(;k<D;k++)if(abs(v.v[k])!=goal.v[k])break;
  if(k==D)folded=cnt;
 }
 return cnt++;
}
string expr(int a){
 if(!t[a].l)return string(1,t[a].op);
 if(t[a].op=='~')return "-0"+expr(t[a].l);
 return string(1,t[a].op)+expr(t[a].l)+(t[a].r?expr(t[a].r):"");
}
template<char op> inline void make(int a,int b,int sz){
 V v;
 for(int k=0;k<D;k++){
  int p=t[a].z.v[k],q=t[b].z.v[k];
  v.v[k]=op=='+'?p+q:op=='-'?p-q:op=='*'?p*q:op=='m'?max(p,q):min(p,q);
 }
 put(v,sz,op,a,b);
}
void gen(int sz){
 beg[sz]=cnt;
 for(int a=beg[sz-1];a<beg[sz];a++){
  V v;for(int k=0;k<D;k++)v.v[k]=abs(t[a].z.v[k]);
#ifndef NONNEG
  for(int k=0;k<D;k++)v.v[k]=-t[a].z.v[k];
  put(v,sz,'~',a);
  for(int k=0;k<D;k++)v.v[k]=abs(v.v[k]);
#endif
  put(v,sz,'a',a);
 }
 for(int s=1;s*2<sz;s++){
  int bsz=sz-1-s;
  for(int a=beg[s];a<beg[s+1];a++)
   for(int b=(s==bsz?a:beg[bsz]);b<beg[bsz+1];b++){
    make<'+'> (a,b,sz);make<'-'> (a,b,sz);make<'-'> (b,a,sz);
    make<'*'> (a,b,sz);make<'m'> (a,b,sz);make<'n'> (a,b,sz);
   }
 }
 beg[sz+1]=cnt;
}
constexpr int M=(1<<D);
int cover[2][M],best,aa,bb;char bop;bool outer;
inline void accept(int a,int b,char op,bool ab=false){
 int cost=t[a].size+1+t[b].size+ab;
 if(cost<best){best=cost;aa=a;bb=b;bop=op;outer=ab;}
}
template<char op> inline void linear(int a,U h){
 ++attempt;
 for(int p=addr(h);mark[p]==epoch;p=(p+1)&(H-1)){
  int b=ht[p];
  if(t[b].h!=h||t[b].size+1+t[a].size>=best)continue;
  int k=0;
  for(;k<D;k++){
   int x=t[a].z.v[k],y=t[b].z.v[k];
   if((op=='+'?x+y:op=='-'?x-y:y-x)!=goal.v[k])break;
  }
  if(k==D){if(op=='r')accept(b,a,'-');else accept(a,b,op);}
 }
}
inline void factor(int a,int cap){
 V q;int free=0;
 for(int k=0;k<D;k++){
  int x=t[a].z.v[k],y=goal.v[k];
  if(!x){if(y)return;free++;q.v[k]=0;}
  else{if(y%x)return;q.v[k]=y/x;}
 }
 if(free==D)return;
 if(!free){
  U h=sig(q);attempt++;
  for(int p=addr(h);mark[p]==epoch;p=(p+1)&(H-1)){
   int b=ht[p];if(t[b].h==h&&!memcmp(&t[b].z,&q,sizeof q))accept(a,b,'*');
  }
 }else if(a<=cap){
  for(int b=1;b<cnt&&t[b].size+t[a].size+1<best;b++){
   ++attempt;
   int k=0;for(;k<D;k++)if(t[a].z.v[k]&&q.v[k]!=t[b].z.v[k])break;
   if(k==D){accept(a,b,'*');break;}
  }
 }
}
// An extremum is exact iff both sides respect its bound and their
// equality masks cover every row. Store the cheapest witness per mask.
void join(){
 memset(cover,0,sizeof cover);
 for(int a=1;a<cnt&&t[a].size+2<best;a++){
  U h=t[a].h;
  linear<'+'>(a,goalh-h);linear<'-'>(a,h-goalh);linear<'r'>(a,goalh+h);
  factor(a,32);
  int less=0,more=0;
  for(int k=0;k<D;k++){
   less|=(t[a].z.v[k]<goal.v[k])<<k;
   more|=(t[a].z.v[k]>goal.v[k])<<k;
  }
  if(less&&more)continue;
  int mask=(M-1)^(less|more);
  if(mask&&!cover[!!more][mask])cover[!!more][mask]=a;
 }
 for(int s=0;s<2;s++){
  auto v=cover[s];
  int all=0;for(int i=1;i<M;i++)if(v[i])all|=i;
  if(all!=M-1)continue;
  for(int i=1;i<M;i++)if(v[i]){
   int j=M-1-i;
   for(int k=i;;k=(k-1)&i){
    ++attempt;
    if(v[j|k])accept(v[i],v[j|k],s?'n':'m');
    if(!k)break;
   }
  }
 }
}
// Keep only coordinates where a factor cannot vanish. On this subspace the
// quotient is unique up to sign for an absolute product. Test the holes last.
void projected_products(){
 static int head[65536],link[N];
 memset(head,0,sizeof head);
 int idx[D],d=0;
 for(int k=0;k<D;k++)if(goal.v[k])idx[d++]=k;
 if(d<3)return;
 auto key=[&](const V& v){
  U h=0;
  for(int i=0;i<d;i++)h=h*1000003u+U(abs(v.v[idx[i]]));
  return h*2654435769u>>16;
 };
 for(int a=cnt-1;a;a--){
  U h=key(t[a].z);link[a]=head[h];head[h]=a;
 }
 int fuel=150000;
 for(int a=1;a<cnt&&2*t[a].size+1<best;a++){
  V q;int i=0;
  for(;i<d;i++){
   int k=idx[i],z=t[a].z.v[k];
   if(!z||goal.v[k]%z)break;
   q.v[k]=goal.v[k]/z;
  }
  if(i!=d)continue;
  ++attempt;
  for(int b=head[key(q)];b&&t[a].size+t[b].size+1<best;b=link[b]){
   if(!--fuel)return;
   ++attempt;
   bool plain=true;int k=0;
   for(;k<D;k++){
    long long p=1LL*t[a].z.v[k]*t[b].z.v[k];
    if(p!=goal.v[k]){
     if(!positive||-p!=goal.v[k])break;
     plain=false;
    }
   }
   if(k==D)accept(a,b,'*',!plain);
  }
 }
}

string result(){
 return string(outer?"a":"")+bop+expr(aa)+(bb?expr(bb):"");
}

#ifndef LIMIT
#define LIMIT 9
#endif
string solve(V x,V y){
 positive=true;folded=0;for(int z:goal.v)if(z<0)positive=false;
 epoch++; cnt=1; ans=attempt=0; goalh=sig(goal);
 V zero={},one;for(int& z:one.v)z=1;
 beg[1]=1;
 put(x,1,'x');put(y,1,'y');put(zero,1,'0');put(one,1,'1');beg[2]=cnt;
 best=100;
 for(int s=2;s<=LIMIT&&cnt<N;s++){
  if(ans)return expr(ans);
  if(s>=best)break;
  gen(s);
  if(ans)return expr(ans);
  if(folded&&s+1<=best)return "a"+expr(folded);
  if(s>=7)join();
 }
 if(best==100)projected_products();
 if(best<100)return result();
 return "?";
}
int main(){
 V x,y;
 for(;;){
  bool valid=true;
  for(int i=0;i<D;i++){
   long long a,b,c;
   if(scanf("%lld%lld%lld",&a,&b,&c)!=3)return 0;
   if(a < -30 || a>30 || b < -30 || b>30 || c < -1000000000 || c>1000000000)valid=false;
   x.v[i]=int(a);y.v[i]=int(b);goal.v[i]=int(c);
  }
  auto res=valid?solve(x,y):string("?");
// For a pure polynomial with strictly positive evidence, prefer a zero
  // floor. For branch expressions leave the learned sign decisions alone.
#ifndef NO_FLOOR
  if(valid&&res!="?"&&res.find_first_of("amn")==string::npos&&*min_element(goal.v,goal.v+D)>0){res="m0"+res;++attempt;}
#endif
  printf("%s %d\n",res.c_str(),valid?attempt:0);
#ifdef STATS
  fprintf(stderr,"%d %d\n",cnt,attempt);
#endif
 }
}
