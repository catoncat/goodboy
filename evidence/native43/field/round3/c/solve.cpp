#include <cstdio>
#include <cstdint>
#include <cstdlib>
#include <cstring>
#include <algorithm>
#include <string>
using namespace std;
using U=uint32_t;
constexpr int N=12, CAP=120000,H=262144,ALL=4095;
struct V{int t[N]; int&operator[](int i){return t[i];}};
struct Node{int l,r,sz;char op;};
static V v[CAP],goal;
static Node nd[CAP];
static U h[CAP];static int tab[H],endat[16],top;
static long long tries;
constexpr long long BUDGET=2100000;
static string ans;static int best,quality;
// Linear sketch permits O(1) residual keys. Equality still uses every point.
U hashv(V a){
    static const U weights[N]={0x1a43983b,0xaa6d2e0d,0x5fb93ed9,0xfce4ab91,
        0x51788fbd,0x839da82b,0x94b7ce35,0x415af28b,0xe249fceb,0x312a0a1b,0x1682ab97,0xca76e4b7};
    U s=0;for(int k=0;k<N;k++)s+=U(a[k])*weights[k];return s;
}
int slot(U t){return int(t*2654435769u>>14);}
bool eq(V a,V b){return !memcmp(&a,&b,sizeof(V));}
string expr(int i){return string(1,nd[i].op)+(nd[i].l?expr(nd[i].l):"")+(nd[i].r?expr(nd[i].r):"");}

void accept(string s){
    int sz=s.size(),q=0;
    for(int i=0;i<(int)s.size();i++){
        if(s[i]=='-'&&s[i+1]=='0'){--sz;q+=1;}
        if(s[i]=='a')q+=i?4:1;
        if(s[i]=='m'||s[i]=='n')q+=2;
    }
    q+=sz*6;
    if(q<quality){best=sz+1;quality=q;ans=s;}
}

void add(V a,int l,int r,int sz,char op){
    ++tries;U t=hashv(a);int p=slot(t);
    while(tab[p]){int i=tab[p];if(h[i]==t&&eq(v[i],a))return;p=(p+1)&(H-1);}
    if(top+1==CAP)return;
    tab[p]=++top;v[top]=a;h[top]=t;nd[top]={l,r,sz,op};
    if(eq(a,goal))accept(expr(top));
}
int lookup(U t,V &a){int p=slot(t);while(tab[p]){int i=tab[p];if(h[i]==t&&eq(v[i],a))return i;p=(p+1)&(H-1);}return 0;}

template<char op> V apply(V a,V b){
    V c;for(int i=0;i<N;i++){int x=a[i],y=b[i];c[i]=op=='+'?x+y:op=='-'?x-y:op=='*'?x*y:op=='m'?max(x,y):op=='n'?min(x,y):abs(x);}return c;}

// Enumerate one cost layer, keeping only the first witness of each vector.
void layer(int s){
    if(s==2&&endat[1]==4){V zero={};for(int i=1;i<=2;i++)add(apply<'-'>(zero,v[i]),3,i,s,'-');}
    for(int i=endat[s-2]+1;i<=endat[s-1];i++)add(apply<'a'>(v[i],v[i]),i,0,s,'a');
    for(int d=1;d*2<s;d++){
        int e=s-1-d;
        for(int i=endat[d-1]+1;i<=endat[d];i++)
        for(int j=max(i,endat[e-1]+1);j<=endat[e];j++){
            V a=v[i],b=v[j];
            add(apply<'+'>(a,b),i,j,s,'+');add(apply<'-'>(a,b),i,j,s,'-');add(apply<'-'>(b,a),j,i,s,'-');
            add(apply<'*'>(a,b),i,j,s,'*');add(apply<'m'>(a,b),i,j,s,'m');add(apply<'n'>(a,b),i,j,s,'n');
        }}
    endat[s]=top;
}
static int buckets[2][4096];
static int first[1024],linkp[CAP];

// Invert arithmetic roots. For max/min, two one-sided witnesses suffice
// exactly when the sets of coordinates they miss are disjoint.
void join(V g,string pre,int limit){
    int pivot=0;for(int k=1;k<N;k++)if(abs(g[k])>abs(g[pivot]))pivot=k;
    memset(first,0,sizeof first);
    for(int i=limit;i;i--){int k=v[i][pivot]&1023;linkp[i]=first[k];first[k]=i;}
    int plen=pre.size();U gh=hashv(g);
    memset(buckets,0,sizeof(buckets));
    for(int i=1;i<=limit && nd[i].sz+2+plen<best;i++){
        V a=v[i],b;
        auto hit=[&](char op,int l,int r){if(r&&l&&nd[l].sz+nd[r].sz+1+plen<best)accept(pre+op+expr(l)+expr(r));};
        ++tries;b=apply<'-'>(g,a);hit('+',i,lookup(gh-h[i],b));
        ++tries;b=apply<'+'>(g,a);hit('-',lookup(gh+h[i],b),i);
        ++tries;b=apply<'-'>(a,g);hit('-',i,lookup(h[i]-gh,b));
        ++tries;
        bool ok=true;int z=0;
        for(int k=0;k<N;k++){if(!a[k]){if(g[k]){ok=false;break;}z++;b[k]=0;}
            else if(g[k]%a[k]){ok=false;break;}else b[k]=g[k]/a[k];}
        if(ok){
            if(!z)hit('*',i,lookup(hashv(b),b));
            else if(z<N&&g[pivot]){for(int j=first[b[pivot]&1023];j&&nd[j].sz+nd[i].sz+1+plen<best;j=linkp[j]){
                    if(++tries>BUDGET)return;int k=0;while(k<N&&(!a[k]||b[k]==v[j][k]))k++;if(k==N){hit('*',i,j);break;}
                }}
        }
        int below=0,above=0;
        for(int k=0;k<N;k++){below|=(a[k]<g[k])<<k;above|=(a[k]>g[k])<<k;}
        if(!below||!above){
            int type=!!above,missing=below|above;
            if(!missing){accept(pre+expr(i));continue;}
            if(missing!=ALL&&!buckets[type][missing])buckets[type][missing]=i;
        }
        if(i<=endat[7]&&nd[i].sz+3+plen<best){
            below=above=0;for(int k=0;k<N;k++){below|=(-a[k]<g[k])<<k;above|=(-a[k]>g[k])<<k;}
            int type=!!above,missing=below|above;
            if((!below||!above)&&missing&&missing!=ALL){
                int j=buckets[type][missing];
                if(!j||nd[abs(j)].sz+(j<0)>nd[i].sz+1)buckets[type][missing]=-i;
            }
        }
    }
    for(int t=0;t<2;t++)for(int m=1;m<ALL;m++)if(int i=buckets[t][m]){
        int rem=ALL^m;
        for(int z=rem;z;z=(z-1)&rem)if(int j=buckets[t][z]){
            ++tries;if(nd[abs(i)].sz+nd[abs(j)].sz+(i<0)+(j<0)+1+plen<best)
            accept(pre+(t?'n':'m')+(i<0?"-0":"")+expr(abs(i))+(j<0?"-0":"")+expr(abs(j)));
        }}
}
// Choose three informative coordinates, then pull the absolute value or
// multiplication back into a small union of exact point constraints.
static int heads[65536],chain[CAP];
int key(int a,int b,int c){return (U(a)*0x78ada3e5u+U(b)*0x3489eb23u+U(c)*0xabc87379u)>>16;}

void folded(V g,string pre,int lim){
    int p[N];for(int k=0;k<N;k++){if(g[k]<0)return;p[k]=k;}
    sort(p,p+N,[&](int a,int b){return g[a]>g[b];});
    int x=p[0],y=p[1],z=p[2],plen=pre.size();
    memset(heads,0,sizeof(heads));
    for(int i=lim;i;i--){
        V a=v[i];int t=key(a[x],a[y],a[z]);chain[i]=heads[t];heads[t]=i;}
    int bits=g[z]?8:g[y]?4:g[x]?2:1;
    for(int i=1;i<=lim&&2*nd[i].sz+2+plen<best;i++){
        V a=v[i];
        for(int op=0;op<3;op++){
            int b[3][2],d=0;
            for(;d<3;d++){
                int k=p[d],q=g[k],r=a[k];
                if(op==2){if(!r||q%r)break;b[d][0]=q/r;b[d][1]=-q/r;}
                else{int r0=op?r:-r;b[d][0]=r0+q;b[d][1]=r0-q;}
            }
            if(d!=3)continue;
            for(int w=0;w<bits;w++){
                if(++tries>BUDGET)return;int t=key(b[0][w&1],b[1][(w>>1)&1],b[2][w>>2]);
                for(int j=heads[t];j&&nd[j].sz+nd[i].sz+2+plen<best;j=chain[j]){
                    if(++tries>BUDGET)return;
                    int k=0;for(;k<N;k++){
                        long long l=a[k],r=v[j][k],u=op==0?l+r:op==1?l-r:l*r;
                        if(llabs(u)!=g[k])break;}
                    if(k==N){accept(pre+'a'+"+-*"[op]+expr(i)+expr(j));break;}
                }
            }
        }
    }
}

// min(A,B) = +/- g. Classify each point relative to both thresholds.
// An interior value forces the other subtree to be exactly -g.
// An exterior value above g requires either boundary; a hit at -g is free.
// max is the dual under sign reversal.
struct Region{int id,low,high,inside,out;};
static Region regions[CAP];
static int ids[N][CAP],counts[N];

void envelope(V g,int lim){
    for(int i=0;i<N;i++)if(g[i]<0)return;
    for(int sign:{1,-1}){
        int count=0;memset(counts,0,sizeof counts);
        for(int i=1;i<=lim&&nd[i].sz+3<best;i++){
            int low=0,high=0,mid=0,out=0;int k=0;
            ++tries;
            for(;k<N;k++){
                int a=sign*v[i][k],b=g[k];if(a< -b)break;
                if(a== -b)low|=1<<k;
                else if(a==b)high|=1<<k;
                else if(a<b)mid|=1<<k;
                else out|=1<<k;
            }
            if(k<N||!(low|high))continue;
            regions[count]={i,low,high,mid,out};
            for(int bits=low|high;bits;bits&=bits-1){
                int u=__builtin_ctz(bits);ids[u][counts[u]++]=count;
            }
            count++;
        }
        for(int i=0;i<count;i++){
            Region a=regions[i];if(2*nd[a.id].sz+2>=best)break;
            int req=a.inside|a.out;if(!req)continue;
            int pivot=__builtin_ctz(req);
            for(int bits=req;bits;bits&=bits-1){int k=__builtin_ctz(bits);if(counts[k]<counts[pivot])pivot=k;}
            for(int j=0;j<counts[pivot];j++){
                Region b=regions[ids[pivot][j]];
                if(nd[b.id].sz+nd[a.id].sz+2>=best)break;
                if(++tries>BUDGET)return;
                if((a.inside&~b.low)||(b.inside&~a.low)||(a.out&b.out))continue;
                accept(string(sign==1?"an":"am")+expr(a.id)+expr(b.id));break;
            }
        }
    }
}


// A maximum of affine functions is determined by supporting planes.
// For fixed slopes the tightest valid intercept is a residual minimum.
// Negating the target gives the dual search for a minimum.
struct Face { int mask,cost; string term; };
string affine(int a,int b,int c){
    string s;
    for(int sign:{1,-1}){
        int w[]={a,b,c};
        for(int i=0;i<3;i++){
            int u=w[i]*sign;
            if(u<=0)continue;
            string term(1,"xy1"[i]);
            for(int j=1;j<u;j++)term="+"+term+"xy1"[i];
            if(s.empty()&&sign>0)s=term;
            else s=string(1,sign>0?'+':'-')+(s.empty()?"0":s)+term;
        }
    }
    return s.empty()?"0":s;
}
static const int INF=1000000;
static int dist[4096],last[4096],prevMask[4096];
// Exact cover of the observations by tight faces. Requiring full rank
// distinguishes an identified plane from a single accidental contact.
void faces(V x,V y,bool strict){
    for(int sign:{1,-1}){
        Face fs[169];int count=0,cover=0;
        for(int a=-6;a<=6;a++)for(int b=-6;b<=6;b++){
            ++tries;
            int c=INT32_MAX,mask=0;
            for(int i=0;i<N;i++){
                int h=sign*goal[i]-a*x[i]-b*y[i];
                if(h<c){c=h;mask=0;}
                if(h==c)mask|=1<<i;
            }
            if(abs(c)>8)continue;
            int p=__builtin_ctz(mask),q=-1;bool full=false;
            for(int bits=mask;bits;bits&=bits-1){
                int k=__builtin_ctz(bits);
                if(x[k]==x[p]&&y[k]==y[p])continue;
                if(q<0)q=k;
                else if((x[q]-x[p])*(y[k]-y[p])!=(y[q]-y[p])*(x[k]-x[p])){full=true;break;}
            }
            if(strict&&!full)continue;
            string s=affine(a*sign,b*sign,c*sign);
            int cost=8+int(s.size())+(full?0:q<0?10:4);
            fs[count++]={mask,cost,s};cover|=mask;
        }
        if(cover!=ALL)continue;
        fill(dist,dist+4096,INF);dist[0]=0;
        for(int m=0;m<ALL;m++)if(dist[m]<INF){
            int need=(m+1)&~m;
            for(int j=0;j<count;j++)if(fs[j].mask&need){
                ++tries;
                int w=m|fs[j].mask,d=dist[m]+fs[j].cost;
                if(d<dist[w]){dist[w]=d;last[w]=j;prevMask[w]=m;}
            }
        }
        string result;int pieces=0;
        for(int m=ALL;m;m=prevMask[m]){
            string part=fs[last[m]].term;
            result=pieces++?string(1,sign>0?'m':'n')+part+result:part;
        }
        if(result.size()>95||pieces>6)continue;
        if(strict||ans=="?"){
            ans=result;best=result.size()+1;quality=best*6;
            return;
        }
    }
}

// Pull a small observed feature out of a difficult expression. At a zero
// factor the quotient is free, so omit that coordinate from the fit.
void residual(V x,V y){
    V saved=goal;
    string old=ans,result;
    int bound=old=="?"?96:best+6;
    for(int i=1;i<=endat[3];i++){
        char op=nd[i].op;
        for(char f:{'*','+','-'}){
            if(f!='*'&&op!='a'&&op!='m'&&op!='n'&&op!='*')continue;
            if(f=='*'&&(op=='1'||op=='0'||op=='-'||op=='a'))continue;
            V a=x,b=y;int valid=0;
            for(int k=0;k<N;k++){
                int val=saved[k],u=v[i][k];
                if(f=='*'){
                    if(!u){if(val){valid=0;break;}continue;}
                    if(val%u){valid=0;break;}
                }
                goal[valid]=f=='*'?val/u:f=='+'?val-u:u-val;
                a[valid]=x[k];b[valid]=y[k];valid++;
            }
            if(valid<5)continue;
            for(int k=valid;k<N;k++){
                a[k]=a[0];b[k]=b[0];goal[k]=goal[0];
            }
            ans="?";faces(a,b,true);
            if(ans=="?"&&old=="?"&&f=='*')faces(a,b,false);
            if(ans=="?")continue;
            string pred=f+expr(i)+ans;
            if(int(pred.size())<bound){
                result=pred;bound=pred.size();
            }
        }
    }
    goal=saved;ans=result.empty()?old:result;
}

void solve(V x,V y){
    tries=0;ans="?";best=96;quality=100000;top=0;memset(tab,0,sizeof(tab));
    V a={};add(x,0,0,1,'x');add(y,0,0,1,'y');add(a,0,0,1,'0');for(int &j:a.t)j=1;add(a,0,0,1,'1');endat[1]=top;
    for(int s=2;s<=6&&best>s;s++)layer(s);
    if(ans=="?"){
        faces(x,y,true);
        if(ans!="?")return;
        for(int s=7;s<=8&&best>s;s++)layer(s);
    }
    if(best>8&&endat[8]==top){
        join(goal,"",top);
        envelope(goal,top);
        folded(goal,"",top);
        if(best>10){
            for(int i=1;i<=endat[2];i++){
                if(nd[i].op=='0')continue;
                join(apply<'-'>(goal,v[i]),"+"+expr(i),endat[6]);
                join(apply<'-'>(v[i],goal),"-"+expr(i),endat[6]);
                if(best>11){
                    V q={};int k=0;
                    for(;k<N;k++){
                        int d=v[i][k];
                        if(!d){if(goal[k])break;}
                        else if(goal[k]%d)break;
                        else q[k]=goal[k]/d;
                    }
                    if(k==N)join(q,"*"+expr(i),endat[7]);
                }
            }
        }
    }
    // Widen only for tasks with no explanation after the cheap passes.
    if(ans=="?"&&tries<1050000){
        layer(9);
        join(goal,"",top);
        envelope(goal,top);
        if(tries<BUDGET)folded(goal,"",top);
    }
    if(ans=="?")faces(x,y,false);
    if(best>=13)residual(x,y);
#ifdef STATS
    static bool first=true;if(first&&top>500){for(int i=1;i<=8;i++)fprintf(stderr,"%d ",endat[i]);fprintf(stderr,"\n");first=false;}
#endif
}

int main(){
    V x,y;
    while(true){
        bool supported=true;
        for(int i=0;i<N;i++){
            long long a,b,c;
            if(scanf("%lld%lld%lld",&a,&b,&c)!=3)return 0;
            if(a< -28||a>28||b< -28||b>28||c< -1500000000||c>1500000000)
            supported=false;
            x[i]=int(a);y[i]=int(b);goal[i]=int(c);
        }
        if(!supported){puts("? 0");continue;}
        solve(x,y);printf("%s %lld\n",ans.c_str(),tries);
    }
}
