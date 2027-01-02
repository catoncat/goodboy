// Learn a histogram of relations to the goal, never save code or columns.
typedef struct {int hist[8][16],total;} Memory;
static int band(int64_t z){return z<=0?0:z<3?1:z<6?2:z<12?3:z<24?4:z<48?5:z<96?6:7;}
static void feature(int *h,const char *s,const int64_t *v,const int64_t *g){
 double dot=0,den=0,gg=0;int pos=0,neg=0,hit=0,fac=0;
 int64_t high=0,peak=0;
 for(int j=0;j<12;j++){
  int64_t a=v[j],b=g[j],u=llabs(a),t=llabs(b);
  pos+=a>0;neg+=a<0;hit+=u==t;
  fac+=u?t%u==0:t==0;
  if(u>high)high=u;if(t>peak)peak=t;
  dot+=(double)a*b;den+=(double)a*a;gg+=(double)b*b;
 }
 h[0]=pos==0?0:neg==0?1:pos+neg<9?2:3;
 h[1]=hit>3?4:hit;h[2]=fac/3;
 h[3]=7+band(high)-band(peak);
 h[4]=den*gg>0?(int)(10*dot*dot/(den*gg)):0;
 h[5]=((!!strchr(s,'x')+!!strchr(s,'y'))*4)+(!!strchr(s,'0'))+2*(!!strchr(s,'1'));
 h[6]=strchr(s,'*')?1:0;
 h[7]=strchr(s,'a')?1:strchr(s,'m')||strchr(s,'n')?2:0;
}
static void update(Memory *m,const char *term,int pass,const int64_t *x,const int64_t *y,const int64_t *z){
 if(!pass)return;
 for(const char *s=term+1;*s;s++){
  int n=k_span(s);if(n<3)continue;
  char t[96]={0};memcpy(t,s,n);int64_t v[12];int ok=1;
  for(int j=0;j<12;j++)v[j]=k_eval(t,x[j],y[j],&ok);
  if(!ok)continue;
  int h[8];feature(h,t,v,z);m->total++;
  for(int j=0;j<8;j++)m->hist[j][h[j]]++;
 }
}
static int agenda(const Memory *m,KSearch *e,int one,int two,int *order){
 int bg[8][16]={{0}},feat[512][8],cnt=0;double best[80];
 if(two>512)two=512;
 for(int i=one;i<two&&!k_stop(e);i++){
  e->tries++;feature(feat[i],e->terms[i].expr,e->terms[i].v,e->goal.v);
  for(int j=0;j<8;j++)bg[j][feat[i][j]]++;
 }
 for(int i=one;i<two&&!k_stop(e);i++){
  e->tries++;double score=1;
  for(int j=0;j<8;j++){
   int b=feat[i][j];
   score*=1+(double)m->hist[j][b]/(5+bg[j][b]);
  }
  int k=cnt;
  while(k&&best[k-1]<score){if(k<80){best[k]=best[k-1];order[k]=order[k-1];}--k;}
  if(k<80){best[k]=score;order[k]=i;if(cnt<80)cnt++;}
 }
 return cnt;
}
// Solve a small integer span. Each basis evaluation, reduction of one
// column, coefficient test and final reconstructed candidate is charged.
static void span_search(KSearch *e){
 static const char *const b[]={"x","y","1","mxy","*xy","*xax","*yay","*xay","*yax","*xx","*yy"};
 double a[12][12];int ok=1;
 if(k_stop(e)||e->budget-e->tries<200)return;
 for(int c=0;c<11;c++){
  e->tries++;
  for(int j=0;j<12;j++)a[j][c]=k_eval(b[c],e->terms[0].v[j],e->terms[1].v[j],&ok);
 }
 for(int j=0;j<12;j++)a[j][11]=e->goal.v[j];
 int rank=0,pivot[11];
 for(int c=0;c<11;c++){
  int h=rank;
  for(int i=rank;i<12;i++)if(__builtin_fabs(a[i][c])>__builtin_fabs(a[h][c]))h=i;
  if(__builtin_fabs(a[h][c])<1e-7)continue;
  for(int j=c;j<12;j++){double t=a[h][j];a[h][j]=a[rank][j];a[rank][j]=t;}
  double f=a[rank][c];
  for(int j=c;j<12;j++)a[rank][j]/=f;
  e->tries+=12-c;
  for(int i=0;i<12;i++)if(i!=rank){
   double t=a[i][c];
   for(int j=c;j<12;j++)a[i][j]-=t*a[rank][j];
  }
  pivot[rank++]=c;
 }
 for(int i=rank;i<12;i++)if(__builtin_fabs(a[i][11])>1e-5)return;
 char ans[96]="0",tmp[96];int cost=0;
 for(int i=0;i<rank;i++){
  e->tries++;
  double d=a[i][11];if(!(d>=-6&&d<=6))return;
  int k=(int)(d+(d>0?.5:-.5));if(__builtin_fabs(d-k)>1e-5)return;
  cost+=abs(k);if(cost>10)return;
  for(int j=0;j<abs(k);j++){
   if(!k_join(tmp,k>0?"+xy":"-xy",ans,b[pivot[i]]))return;
   strcpy(ans,tmp);
  }
 }
 k_try(e,ans,0,1,0);
}
static const char *const bop[]={"+xy","-xy","-yx","*xy","mxy","nxy"};
static void pairup(KSearch *e,int i,int j){
 for(int k=0;k<6&&!k_stop(e);k++){
  if((j==2&&k<4&&k!=2)||(j==3&&k==3)||(i==j&&k!=0&&k!=3))continue;
  k_try(e,bop[k],i,j,1);
 }
}
enum {CAP=8192, WORDS=CAP/64};
typedef struct {
 uint64_t cover[2][12][WORDS];
 unsigned short mask[CAP];
 int demand; int positive; unsigned short signed_mask[CAP]; int side[CAP],fac[CAP],nf;
} Index;
// One profile per new vector. For max, both arguments are <= goal
// and their equality masks cover all rows. Min uses the dual index.
// A bitset intersection is a partner query. Recheck hits via k_try.
static void meet(KSearch *e,Index *ix,int start){
 int end=e->n;
 if(end>CAP)end=CAP;
 for(int a=start;a<end&&!k_stop(e);a++){
  e->tries++;
  int gt=0,lt=0,am=0,mask=0,div=1,interesting=0;
  for(int j=0;j<12;j++){
   int64_t u=e->terms[a].v[j],v=e->goal.v[j];
   am|=(u==v||u==-v)<<j;
   gt|=u>v;lt|=u<v;mask|=(u==v)<<j;
   if(div&&(u==0?v!=0:v%u!=0))div=0;
   interesting|=u>1||u< -1;
  }
  ix->signed_mask[a]=am;
  if(div&&interesting)ix->fac[ix->nf++]=a;
  if(!mask||gt+lt!=1)continue;
  ix->side[a]=gt;ix->mask[a]=mask;
  for(int j=0;j<12;j++)if(mask>>j&1)ix->cover[gt][j][a/64]|=UINT64_C(1)<<(a%64);
 }
 for(int a=0;a<ix->nf&&!k_stop(e);a++)for(int b=0;b<=a&&!k_stop(e);b++){
  int i=ix->fac[a],j=ix->fac[b];if(i<start)continue;
  if(ix->positive)k_try(e,"a*xy",i,j,0);
  k_try(e,"*xy",i,j,0);
 }
 int best=96,left=0,right=0;
 for(int a=0;a<end&&!k_stop(e);a++){
  int mask=ix->mask[a],side=ix->side[a];
  if(!mask)continue;
  e->tries++;
  for(int w=0;w<=(a>>6);w++){
   uint64_t bits=~UINT64_C(0);
   for(int j=0;j<12&&bits;j++)if(!(mask>>j&1))bits&=ix->cover[side][j][w];
   if(bits){int b=64*w+__builtin_ctzll(bits);
    if(!k_stop(e)){
     e->tries++;
     int size=1+strlen(e->terms[a].expr)+strlen(e->terms[b].expr);
     if(size<best){best=size;left=a;right=b;}
    }
    break;}
  }
 }
 if(best<96)k_try(e,ix->side[left]?"nxy":"mxy",left,right,0);
 for(int a=0;a<end&&a<ix->demand&&!k_stop(e);a++){
   if(start>0&&a>350&&strlen(e->terms[a].expr)>7)continue;
   k_demand(e,a);
 }
 if(ix->positive&&!k_stop(e)){
  for(int b=0;b<2&&!k_stop(e);b++){
   int mask=ix->signed_mask[b];
   if(__builtin_popcount(mask)<4)continue;
   for(int a=start;a<end&&!k_stop(e);a++){
    e->tries++;
    if((ix->signed_mask[a]|mask)==4095){
     k_try(e,"anxy",a,b,0);k_try(e,"amxy",a,b,0);
    }
   }
  }
 }
}
// Both cold and warm searches can invert an outer absolute value.
// Two projection rows give four possible sign pairs. Verify every collision.
static unsigned project(int64_t x,int64_t y){
 uint64_t h=(uint64_t)x*11995408973635179863ULL+(uint64_t)y*10150724397891781847ULL;
 return h>>52;
}
static void fold(KSearch *e,int n){
 int head[4096]={0},next[CAP];
 int p=0,q=1;
 const int64_t *g=e->goal.v;
 for(int l=0;l<12;l++){
  if(g[l]<0)return;
  if(g[l]>g[p])p=l;
 }
 q=p?0:1;
 for(int l=0;l<12;l++)if(l!=p&&g[l]>g[q])q=l;
 int limit=e->tries+1350;
 if(n>CAP)n=CAP;
 for(int a=0;a<n&&!k_stop(e)&&e->tries<limit;a++){
  int64_t x=e->terms[a].v[p],y=e->terms[a].v[q];
  e->tries++;
  unsigned h=project(x,y);next[a]=head[h];head[h]=a+1;
  for(int t=0;t<8&&!k_stop(e);t++){
   int64_t u=(t&1)?g[p]:-g[p],v=(t&2)?g[q]:-g[q];
   int64_t b,c;
   if(__builtin_sub_overflow(u,x,&b)||__builtin_sub_overflow(v,y,&c))continue;
   if(t&4){if(b==INT64_MIN||c==INT64_MIN)continue;b=-b;c=-c;}
   e->tries++;
   for(int i=head[project(b,c)];i&&!k_stop(e);i=next[i-1])
    k_try(e,t&4?"a-xy":"a+xy",a,i-1,0);
  }
 }
}
static void query(const Memory *m,KSearch *e){
 Index ix={0};
 for(int i=0;i<4;i++){
  e->tries++;int p=k_find(e,e->terms+i);
  if(p<0)e->slots[-1-p]=i+1;
  e->n=i+1;
  if(!memcmp(e->terms[i].v,e->goal.v,sizeof e->goal.v)){e->solution=e->terms[i];e->done=1;return;}
 }
 for(int i=0;i<4;i++){
  k_try(e,"ax",i,0,1);
  for(int j=0;j<=i;j++)pairup(e,i,j);
 }
 int one=e->n;
 ix.positive=1;for(int i=0;i<12;i++)if(e->goal.v[i]<0)ix.positive=0;
 for(int i=4;i<one&&!k_stop(e);i++){
  k_try(e,"ax",i,0,1);
  for(int j=0;j<4;j++)pairup(e,i,j);
 }
 if(k_stop(e))return;
 int two=e->n;ix.demand=two;
 meet(e,&ix,0);
 if(k_stop(e))return;
 span_search(e);
 fold(e,two);
 if(k_stop(e))return;
 int order[CAP];int cnt=agenda(m,e,one,two,order);
 for(int i=4;i<one&&!k_stop(e);i++)k_try(e,"*xx",i,0,1);
 for(int i=4;i<one&&!k_stop(e);i++){
  for(int j=4;j<=i;j++){
   if(strpbrk(e->terms[i].expr,"01")&&strpbrk(e->terms[j].expr,"01")){
    k_try(e,"*xy",i,j,1);k_try(e,"mxy",i,j,1);k_try(e,"nxy",i,j,1);continue;}
   pairup(e,i,j);
  }
 }
 int broad=e->n;
 for(int i=one;i<two&&!k_stop(e);i++){
  k_try(e,"ax",i,0,1);k_try(e,"*xx",i,0,1);
 }
 for(int i=one;i<two&&!k_stop(e);i++){
  k_try(e,"-0x",i,0,1);k_try(e,"-x1",i,0,1);
  if(strchr(e->terms[i].expr,'a'))for(int j=0;j<2;j++){
   k_try(e,"mxy",i,j,1);k_try(e,"nxy",i,j,1);
  }
 }
 int prior[160],n=0;
 for(int r=0;r<cnt&&n<78;r++){
  int i=order[r];
  int fresh=(r%2==0);for(int k=0;k<n;k++)if(prior[k]==i)fresh=0;
  if(fresh)prior[n++]=i;
  i=one+r;fresh=1;for(int k=0;k<n;k++)if(prior[k]==i)fresh=0;
  if(fresh)prior[n++]=i;
 }
 for(int r=0;r<n&&!k_stop(e)&&e->tries<8970;r++){
  int i=prior[r];
  for(int j=0;j<one;j++){
   if(j>1&&strpbrk(e->terms[j].expr,"01")&&e->terms[i].expr[0]!='+')continue;
   if(j>1&&strpbrk(e->terms[j].expr,"mn"))continue;
   for(int k=0;k<6;k++){
    if(k==3&&j>=4)continue;
    if(k<3&&j>=4&&r>9&&e->terms[j].expr[0]!='a'&&e->terms[i].expr[0]!='*')continue;
    k_try(e,bop[k],i,j,1);
   }
  }
 }
 ix.demand=broad;
 meet(e,&ix,two);
 if(k_stop(e))return;
 for(int r=0;r<cnt&&!k_stop(e);r++){
  int i=order[r];
  for(int j=0;j<one&&!k_stop(e);j++){
   int n=e->n;
   for(int k=0;k<6;k++)k_try(e,bop[k],i,j,1);
   for(int a=n;a<e->n&&!k_stop(e);a++)k_demand(e,a);
  }
 }
}
