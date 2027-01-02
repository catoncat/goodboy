#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <cstdint>
#include <algorithm>
using namespace std;
using I=long long;
constexpr int D=12,M=45000,H=131072;
#ifndef DEPTH
#define DEPTH 7
#endif
struct V{int a[D]; int&operator[](int i){return a[i];}};
struct Node{V v; int l,r,c;char op;};
Node b[M];int n,ends[20],tab[H],trials;
constexpr int BUDGET=1300000;
int seenMask[2][4096];
int hashv(V &a){unsigned h=0;for(int x:a.a)h=h*101+(unsigned)x;return (h*2654435769u)>>(32-17);}
int slot(V &v){int h=hashv(v);while(tab[h]&&memcmp(&v,&b[tab[h]].v,sizeof v))h=(h+1)&(H-1);return h;}

void insert(V v,int c,char op,int l=0,int r=0){
    ++trials;int h=slot(v);if(tab[h]||n==M-1)return;
    b[++n]={v,l,r,c,op};tab[h]=n;
}

// Canonical representatives of evaluation vectors in increasing syntax size.
void build(int c){
    for(int i=ends[c-2]+1;i<=ends[c-1];i++){
        V v;for(int k=0;k<D;k++)v[k]=abs(b[i].v[k]);insert(v,c,'a',i);}
    for(int s=1;s*2<c;s++)for(int i=ends[s-1]+1;i<=ends[s];i++)
    for(int j=max(i,ends[c-s-2]+1);j<=ends[c-s-1];j++){
        V &x=b[i].v,&y=b[j].v,v;
#define F(op,ex) for(int k=0;k<D;k++)v[k]=(ex);insert(v,c,op,i,j);
        F('+',x[k]+y[k]) F('-',x[k]-y[k])
        for(int k=0;k<D;k++)v[k]=y[k]-x[k];
        insert(v,c,'-',j,i);
        F('*',x[k]*y[k]) F('m',max(x[k],y[k])) F('n',min(x[k],y[k]))
#undef F
    }ends[c]=n;
}
char answer[100];int best;
char* emit(char *p,int i){if(!i)return p; *p++=b[i].op;return emit(emit(p,b[i].l),b[i].r);}

void take(int l,int r,char op,const char*pre){
    int cost=b[l].c+(r?1+b[r].c:0)+(int)strlen(pre);
    if(cost>=best)return;
    best=cost;strcpy(answer,pre);char*p=answer+strlen(pre);if(r)*p++=op;
    *emit(emit(p,l),r)=0;
}
struct Entry{int i,m;};
Entry q[2][M];int links[M],divhead[1024];

// Invert sums, join factors by a nonzero pivot, and pair one-sided
// envelopes whose strict slack masks are disjoint.
void match(V &t,const char*pre,int limit){
    if(trials>=BUDGET)return;
    memset(seenMask,0,sizeof seenMask);
    int ii=tab[slot(t)];if(ii){take(ii,0,0,pre);return;}
    int extra=strlen(pre),count[2]={},anchor=0;
    for(int k=1;k<D;k++)if(abs(t[k])>abs(t[anchor]))anchor=k;
    memset(divhead,0,sizeof divhead);
    for(int i=1;i<=n;i++){
        int d=b[i].v[anchor];if(!d||t[anchor]%d)continue;
        int h=(unsigned)d&1023;links[i]=divhead[h];divhead[h]=i;
    }
    for(int i=1;i<=limit&&trials<BUDGET;i++){
        int c=b[i].c+1+extra;if(c+1>=best)break;
        V &x=b[i].v,v;
        int lo=0,hi=0;
        for(int k=0;k<D;k++){lo|=(x[k]<t[k])<<k;hi|=(x[k]>t[k])<<k;}
        for(int u=0;u<2;u++){
            int m=u?hi:lo;
            if((u?lo:hi)||m==4095||seenMask[u][m])continue;
            seenMask[u][m]=i;
            for(int a=0;a<count[u];a++){auto z=q[u][a];if(b[z.i].c+c>=best)break;trials++;
                if(!(z.m&m)){take(i,z.i,u?'n':'m',pre);break;}
            }
            q[u][count[u]++]={i,m};
        }
        int d=x[anchor];
        if(d&&t[anchor]%d==0){
            for(int j=divhead[(t[anchor]/d)&1023];j&&trials<BUDGET;j=links[j]){
                if(c+b[j].c>=best)continue;
                trials++;int k=0;for(;k<D;k++)if((I)x[k]*b[j].v[k]!=t[k])break;
                if(k==D)take(i,j,'*',pre);
            }
        }
        for(int f=0;f<3;f++){
            for(int k=0;k<D;k++)v[k]=f==0?t[k]-x[k]:f==1?x[k]-t[k]:t[k]+x[k];
            ++trials;int j=tab[slot(v)];if(j)take(f==2?j:i,f==2?i:j,f?'-':'+',pre);
        }
    }
}

// Project the unknown sign vector onto three informative observations.
// Reconstruct only sign choices whose full residual exists in the bank.
int head[16384],nextId[M];
int key(int a,int b0,int c){return ((a*1009u+b0)*1009u+c)*2654435769u>>18;}
struct Cover{int i,pos,neg,low;};
Cover covers[2][M];

void magnitude(V &t,int limit){
    int p[3]={0,1,2};
    for(int k=0;k<D;k++)if(t[k]<0)return;
    int ord[D];for(int k=0;k<D;k++)ord[k]=k;
    for(int a=0;a<3;a++){
        for(int k=a+1;k<D;k++)if(t[ord[k]]>t[ord[a]])swap(ord[k],ord[a]);
        p[a]=ord[a];
    }
    memset(head,0,sizeof head);
    for(int i=1;i<=limit;i++){
        V &v=b[i].v;int h=key(v[p[0]],v[p[1]],v[p[2]]);
        nextId[i]=head[h];head[h]=i;
    }
    int count[2]={};
    // |A*B| = t. Index divisors of the strongest observation.
    memset(divhead,0,sizeof divhead);
    for(int i=1;i<=limit;i++){
        int d=abs(b[i].v[p[0]]);if(!d||t[p[0]]%d)continue;
        int h=d&1023;links[i]=divhead[h];divhead[h]=i;
    }
    for(int i=1;i<=limit&&trials<BUDGET;i++){
        V &x=b[i].v;int c=b[i].c+2;if(c+1>=best)break;
        int factor=abs(x[p[0]]);
        if(factor&&t[p[0]]%factor==0){
            for(int j=divhead[(t[p[0]]/factor)&1023];j&&trials<BUDGET;j=links[j]){
                if(j<i||b[j].c+c>=best)continue;
                ++trials;int k=0;
                for(;k<D;k++)if(llabs((I)x[k]*b[j].v[k])!=t[k])break;
                if(k==D)take(i,j,'*',"a");
            }
        }
        for(int f=0;f<2;f++){
            int pos=0,neg=0,low=0;bool valid=true;
            for(int k=0;k<D;k++){
                int a=f?-x[k]:x[k];if(a>t[k]){valid=false;break;}
                pos|=(a==t[k])<<k;neg|=(a==-t[k])<<k;low|=(a<=-t[k])<<k;
            }
            if(valid&&(pos|neg)){
                // Positive equality wins immediately. Negative equality also needs both sides below -t.
                for(int a=0;a<count[f];a++){
                    auto z=covers[f][a];if(b[z.i].c+c>=best)break;
                    ++trials;if((pos|z.pos|((neg|z.neg)&low&z.low))==4095){take(i,z.i,f?'n':'m',"a");break;}
                }
                covers[f][count[f]++]={i,pos,neg,low};
            }
        }
        for(int f=0;f<2;f++)for(int s=0;s<8;s++){
            int d[3];for(int k=0;k<3;k++){int u=p[k];d[k]=((s>>k&1)?-t[u]:t[u])+(f?x[u]:-x[u]);}
            ++trials;
            for(int j=head[key(d[0],d[1],d[2])];j&&trials<BUDGET;j=nextId[j]){
                if(b[j].c+c>=best||j<i)continue;
                ++trials;V &y=b[j].v;int k=0;
                for(;k<D;k++)if(abs(f?x[k]-y[k]:x[k]+y[k])!=t[k])break;
                if(k==D)take(i,j,f?'-':'+',"a");
            }
        }
    }
}

// A sign which never wins in an envelope is poorly supported.
// Prefer an affine branch when only one side is witnessed.
void orient(int i,V &t){
    if(b[i].op!='m'&&b[i].op!='n')return;
    for(int j:{b[i].l,b[i].r}){
        if(b[j].op!='a')continue;
        int a=b[j].l,h=b[i].l+b[i].r-j;
        bool ok=true;
        for(int k=0;k<D;k++){
            int u=-b[a].v[k],v=b[h].v[k];
            if((b[i].op=='m'?max(u,v):min(u,v))!=t[k])ok=false;
        }
        ++trials;
        if(ok){
            answer[0]=b[i].op;answer[1]='-';answer[2]='0';
            *emit(emit(answer+3,a),h)=0;
            return;
        }
    }
}

int main(){
    V x,y,z={},o,t;
    for(int &a:o.a)a=1;
    while(1){
        bool valid=true;
        for(int k=0;k<D;k++){I a,b0,c;if(scanf("%lld%lld%lld",&a,&b0,&c)!=3)return 0;
            if(a < -64||a>64||b0 < -64||b0>64||c < -1000000000||c>1000000000)valid=false;
            x[k]=(int)a;y[k]=(int)b0;t[k]=(int)c;}
        if(!valid){puts("? 0");continue;}
        n=trials=0;best=96;strcpy(answer,"?");memset(tab,0,sizeof tab);
        insert(x,1,'x');insert(y,1,'y');insert(z,1,'0');insert(o,1,'1');ends[1]=n;
        for(int s=2;s<=DEPTH;s++){
            build(s);int i=tab[slot(t)];if(i){take(i,0,0,"");orient(i,t);break;}
        }
        if(best==96){
            magnitude(t,n); match(t,"",n);
            // Expand the library only on problems without a short witness.
            if(best>DEPTH+2 && trials<450000 && DEPTH==7){
                build(8);
                match(t,"",n);
                if(best>10&&trials<600000)magnitude(t,n);
            }
            if(best>DEPTH+2&&trials<BUDGET){
                for(int i=1;i<=ends[2];i++)for(int f=0;f<2;f++){
                    V v;for(int k=0;k<D;k++)v[k]=f==0?t[k]-b[i].v[k]:b[i].v[k]-t[k];
                    char pre[10]={};pre[0]=f?'-':'+';*emit(pre+1,i)=0;
                    if(i==3&&f==0)continue;
                    match(v,pre,ends[5]);
                }
            }
        }
#ifdef LOG
        fprintf(stderr,"%d %d %d %d\n",ends[5],ends[6],n,trials);
#endif
        printf("%s %d\n",answer,trials);
    }
}
