#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <algorithm>
using namespace std;
using I=long long;
constexpr int N=26000,H=65536,D=12;
struct V{int x[D];int&operator[](int k){return x[k];}};
struct Term{V v;char s[10];int len,next;};
Term a[N];int h[H],e[10],n,tries,best;char ans[96];
int key(int x,int y,int z){return ((x*1009u+y)*1009u+z)*2654435769u>>16;}
// Full-vector equality is necessary for deduplication only.
int slots[H];
int slot(V &v){
 unsigned x=0;for(int u:v.x)x=x*101+u;
 int k=x*2654435769u>>16;
 while(slots[k]&&memcmp(&v,&a[slots[k]].v,sizeof v))k=(k+1)&65535;
 return k;
}
void save(const char* pre,char op,int i,int j){
 int l=strlen(pre)+1+a[i].len+a[j].len;
 if(l<best){best=l;snprintf(ans,sizeof ans,"%s%c%s%s",pre,op,a[i].s,a[j].s);}
}
V t;
void add(V v,char op,int i=0,int j=0){
 ++tries;
 int s=slot(v);if(slots[s])return;
 // Retain all collisions in the short inverse index.
 int k=key(v[0],v[1],v[2]);
 if(n==N-1)return;
 slots[s]=n+1;Term &b=a[++n];b.v=v;b.len=1+a[i].len+a[j].len;
 b.s[0]=op;memcpy(b.s+1,a[i].s,a[i].len);
 memcpy(b.s+1+a[i].len,a[j].s,a[j].len+1);
 b.next=h[k];h[k]=n;
 if(!memcmp(&v,&t,sizeof v)){
  save("",op,i,j);
  // Drop an unobserved positive arm of max(abs(u),v).
  if(op=='m')for(int p:{i,j})if(a[p].s[0]=='a'){
   int r=i+j-p,k=1;
   while(k<p&&strcmp(a[k].s,a[p].s+1))k++;
   if(k==p)continue;
   ++tries;int d=0;
   while(d<D&&max(-a[k].v[d],a[r].v[d])==t[d])++d;
   if(d==D)snprintf(ans,sizeof ans,"m-0%s%s",a[k].s,a[r].s);
  }
 }
}
void grow(int l){
 V v;
 for(int i=e[l-2]+1;i<=e[l-1];i++){
  for(int k=0;k<D;k++)v[k]=abs(a[i].v[k]);
  add(v,'a',i);
 }
 for(int s=1;2*s<l;s++)for(int i=e[s-1]+1;i<=e[s];i++)
 for(int j=max(i,e[l-2-s]+1);j<=e[l-1-s];j++){
  V &x=a[i].v,&y=a[j].v;
  #define F(o,p,q,r) for(int k=0;k<D;k++)v[k]=(r);add(v,o,p,q);
  F('+',i,j,x[k]+y[k]) F('-',i,j,x[k]-y[k]) F('-',j,i,y[k]-x[k])
  F('*',i,j,x[k]*y[k]) F('m',i,j,max(x[k],y[k])) F('n',i,j,min(x[k],y[k]))
  #undef F
 }
 e[l]=n;
}
struct Edge{int i,hit,neg,low;};
Edge edges[2][N];
// Identical contact patterns have identical possible partners.
// Keep the cheapest representative. A collision only evicts a cache entry.
unsigned long long lastContact[8192];
constexpr int budget=1200000;
// Every inverse image of the root is tested only at three pivots.
// Bounds use bit sets for coordinates where an operand can win.
void join(V z,const char* pre,bool fold,int lim){
 int count[2]={},extra=1+strlen(pre);
 if(fold)for(int u:z.x)if(u<0)return;
 memset(lastContact,0,sizeof lastContact);
 for(int i=1;i<=n&&tries<budget;i++){
  if(i>lim&&extra>2)break;
  int c=extra+a[i].len;if(c+1>=best)break;
  V &x=a[i].v;
  for(int f:{1,-1}){
   int hit=0,neg=0,low=0,k=0;
   for(;k<D;k++){
    int u=f*x[k],v=fold?z[k]:f*z[k];
    if(u>v)break;
    hit|=(u==v)<<k;
    if(fold){neg|=(u==-v)<<k;low|=(u<=-v)<<k;}
   }
   if(k<D||!(hit|neg))continue;
   int m=f<0;
   unsigned long long code=(((I(hit)<<12|neg)<<12|low)<<1)|m;
   auto &prev=lastContact[(code*11400714819323198485ull)>>51];
   if(prev==code)continue;
   prev=code;
   for(int r=0;r<count[m];r++){
    auto b=edges[m][r];if(c+a[b.i].len>=best)break;
    tries++;
    if((hit|b.hit|((neg|b.neg)&low&b.low))==4095){
     save(pre,m?'n':'m',i,b.i);break;
    }
   }
   edges[m][count[m]++]={i,hit,neg,low};
  }
  if(i>lim||c+a[i].len>=best)continue;
  for(int op=0;op<4;op++){
   if(fold&&op==2)continue;
   for(int mask=0;mask<(fold?8:1);mask++){
    int d[3],k=0;
    for(;k<3;k++){
     int v=(mask>>k&1)?-z[k]:z[k],u=x[k];
     if(op==3&&(!u||v%u))break;
     d[k]=op==0?v-u:op==1?u-v:op==2?v+u:v/u;
    }
    if(k!=3)continue;
    ++tries;
    for(int j=h[key(d[0],d[1],d[2])];j;j=a[j].next){
     if(j<i)break;
     if(c+a[j].len>=best)continue;
     ++tries;
     for(k=0;k<D;k++){
      I u=x[k],v=a[j].v[k],w=op==0?u+v:op==1?u-v:op==2?v-u:u*v;
      if((fold?llabs(w):w)!=z[k])break;
     }
     if(k==D)save(pre,"+--*"[op],op==2?j:i,op==2?i:j);
    }
   }
  }
 }
}
// A plane with given slopes can only be tight at the extremal residual.
// Cover the sample set with exposed faces, preferring repeated contacts.
struct Face{int bits,cost;char text[96];};
int plane(char* s,int u,int v,int w){
 int n=0;
 for(int sign:{1,-1})for(int j=0;j<3;j++){
  int c=(j==0?u:j==1?v:w)*sign;

  while(c-->0){
   if(!n&&sign<0)s[n++]='0';
   if(n){memmove(s+1,s,n);s[0]=sign>0?'+':'-';n++;}
   s[n++]="xy1"[j];
  }
 }
 if(!n)s[n++]='0';
 s[n]=0;return n;
}
bool surface(V &x,V &y){
 constexpr int F=(1<<D)-1;
 int record=1000000;char result[96];
 for(int f:{1,-1}){
  Face faces[300];int count=0;
  int ids[F+1]={};
  for(int u=-7;u<=7;u++)for(int v=-7;v<=7;v++){
   ++tries;int c=2000000000,m=0;
   for(int k=0;k<D;k++){
    int d=f*(t[k]-u*x[k]-v*y[k]);
    if(d<c){m=0;c=d;}
    if(d==c)m|=1<<k;
   }
   if(abs(c)>8)continue;
   char s[96];int l=plane(s,u,v,f*c);
   int price=48+4*l-3*__builtin_popcount(m)+(__builtin_popcount(m)==1?64:0);
   if(!ids[m])ids[m]=++count;
   else if(faces[ids[m]].cost<=price)continue;
   Face &p=faces[ids[m]];p.bits=m;p.cost=price;strcpy(p.text,s);
  }
  int dp[F+1],last[F+1],parent[F+1];
  fill(dp,dp+F+1,1000000);dp[0]=0;
  for(int m=0;m<F;m++)if(dp[m]<record){
   int need=(m+1)&~m;
   for(int j=1;j<=count;j++)if(faces[j].bits&need){
    ++tries;int r=m|faces[j].bits,d=dp[m]+faces[j].cost;
    if(d<dp[r]){dp[r]=d;last[r]=j;parent[r]=m;}
   }
  }
  if(dp[F]>=record)continue;
  char s[96]={};int len=0;
  for(int m=F;m;m=parent[m]){
   auto p=faces[last[m]].text;int l=strlen(p);
   if(len+l+1>95){len=0;break;}
   if(len){memmove(s+1,s,len);++len;s[0]=f>0?'m':'n';}
   memcpy(s+len,p,l+1);len+=l;
  }
  if(len){record=dp[F];strcpy(result,s);}
 }
 if(record==1000000)return false;
 strcpy(ans,result);best=strlen(ans);return true;
}

int main(){
 V x,y,o,zero={};for(int &u:o.x)u=1;
 while(true){
  bool ok=true;
  for(int i=0;i<D;i++){
   I u,v,w;if(scanf("%lld%lld%lld",&u,&v,&w)!=3)return 0;
   if(u< -64||u>64||v< -64||v>64||w< -1000000000||w>1000000000)ok=false;
   x[i]=u;y[i]=v;t[i]=w;
  }
  if(!ok){puts("? 0");continue;}
  for(int i=0;i<3;i++)for(int j=i+1;j<D;j++)if(abs(t[j])>abs(t[i])){
   swap(t[i],t[j]);swap(x[i],x[j]);swap(y[i],y[j]);
  }
  memset(slots,0,sizeof slots);memset(h,0,sizeof h);n=tries=0;best=96;strcpy(ans,"?");
  add(x,'x');add(y,'y');add(zero,'0');add(o,'1');e[1]=n;
  for(int l=2;l<=8&&l<best;l++){
   grow(l);if(l<6||best<=l)continue;
   join(t,"a",true,min(n,e[6]*4));join(t,"",false,n);
   if(l==7&&best>10&&surface(x,y))break;
   if(best<=l+2||tries>=budget)break;
  }
  if(best==96&&tries<budget){
   for(int i=1;i<=e[2]&&tries<budget;i++)for(int f=0;f<2;f++){
    if(!f&&a[i].s[0]=='0')continue;
    V z;char pre[8];snprintf(pre,sizeof pre,"%c%s",f?'-':'+',a[i].s);
    for(int k=0;k<D;k++)z[k]=f?a[i].v[k]-t[k]:t[k]-a[i].v[k];
    join(z,pre,false,e[6]);
   }
  }
  printf("%s %d\n",ans,tries);
 }
}
