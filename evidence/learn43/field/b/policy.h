// A dictionary describes useful *values*, not complete search traces.
typedef struct {char s[40]; unsigned short hits,ops;} Fragment;
typedef struct {int n; Fragment f[192]; int nc; Fragment c[192];} Memory;
static void count_context(Memory *m,const char *s,int len){
 // Cut one non-leaf child; bind the remainder to the actual inputs on replay.
 int l=k_span(s+1);
 for(int k=1;k<len;k=k==1?1+l:len){
  int sub=k_span(s+k);
  if(sub<=1||sub<len-10)continue;
  char t[40]={0};
  memcpy(t,s,k); t[k]='@';memcpy(t+k+1,s+k+sub,len-k-sub);
  int j=0;while(j<m->nc&&strcmp(m->c[j].s,t))j++;
  if(j==m->nc){if(j>=192)continue;m->nc++;strcpy(m->c[j].s,t);m->c[j].ops=strlen(t);}
  if(m->c[j].hits<65535)m->c[j].hits++;
 }
}
static int merit(const Fragment *f){return f->hits*16-(int)f->ops;}
static int by_merit(const void *a,const void*b){
 const Fragment *p=a,*q=b;int d=merit(q)-merit(p);
 return d?d:strcmp(p->s,q->s);
}
static void update(Memory *m,const char *term,int pass,const int64_t *x,const int64_t *y,const int64_t *z){
 (void)x;(void)y;(void)z;
 if(!pass)return;
 for(const char *s=term;*s;s++){
  int len=k_span(s),ops=0,var=0;
  if(len>=40)continue;
  for(int i=0;i<len;i++){ops+=!!k_arity(s[i]);var+=s[i]=='x'||s[i]=='y';}
  if(!var||ops<2)continue;
  count_context(m,s,len);
  char key[40]={0};int swap=0;
  for(int i=0;i<len;i++)if(s[i]=='x'||s[i]=='y'){swap=s[i]=='y';break;}
  for(int i=0;i<len;i++)key[i]=swap&&s[i]=='x'?'y':swap&&s[i]=='y'?'x':s[i];
  int j=0;while(j<m->n&&strcmp(key,m->f[j].s))j++;
  if(j==m->n){if(j==192)continue;m->n++;strcpy(m->f[j].s,key);m->f[j].ops=ops;}
  if(m->f[j].hits<65535)m->f[j].hits++;
 }
 qsort(m->f,m->n,sizeof(Fragment),by_merit);
 qsort(m->c,m->nc,sizeof(Fragment),by_merit);
 if(m->nc>160)m->nc=160;
 if(m->n>160)m->n=160;
}
static const char *const bop[]={"+xy","-xy","-yx","*xy","mxy","nxy"};
static void pairup(KSearch *e,int i,int j){
 for(int k=0;k<6&&!k_stop(e);k++){
  if((j==2&&k<4&&k!=2)||(j==3&&k==3)||(i==j&&k!=0&&k!=3))continue;
  k_try(e,bop[k],i,j,1);
 }
}
enum {CAP=4096, WORDS=CAP/64};
typedef struct {
 uint64_t cover[2][12][WORDS];
 unsigned short mask[CAP];
 int positive; unsigned short signed_mask[CAP]; int side[CAP],fac[CAP],nf;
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
 for(int a=start;a<end&&!k_stop(e);a++)k_demand(e,a);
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
 int limit=e->tries+2450;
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
 int hi=0;
 for(;hi<m->n&&m->f[hi].hits>=2&&hi<36;hi++){
  for(int sw=0;sw<2;sw++)k_try(e,m->f[hi].s,sw,!sw,1);
 }
 // Recombine the most common contexts before spending on the full frontier.
 if(m->nc&&m->c[0].hits>=2&&!k_stop(e)){
  for(int r=0;r<hi&&!k_stop(e);r++)for(int sw=0;sw<2;sw++){
   char arg[40];k_join(arg,m->f[r].s,sw?"y":"x",sw?"x":"y");
   const char *pat=m->c[0].s;char body[96]={0};int w=0;
   for(;*pat;pat++){
    if(*pat=='@'){strcpy(body+w,arg);w+=strlen(arg);}
    else body[w++]=*pat;
   }
   k_try(e,body,0,1,1);
  }
 }
 if(k_stop(e))return;
 ix.positive=1;for(int i=0;i<12;i++)if(e->goal.v[i]<0)ix.positive=0;
 int pre=e->n;
 if(pre>one)meet(e,&ix,0);else pre=0;
 if(k_stop(e))return;
 for(int i=4;i<one&&!k_stop(e);i++){
  k_try(e,"ax",i,0,1);
  for(int j=0;j<4;j++)pairup(e,i,j);
 }
 if(k_stop(e))return;
 int two=e->n;
 meet(e,&ix,pre);
 if(k_stop(e))return;
 fold(e,two);
 if(k_stop(e))return;
 int learned[384],nl=0;
 for(int r=hi;r<m->n&&!k_stop(e);r++)for(int sw=0;sw<2&&!k_stop(e);sw++){
  int before=e->n;
  k_try(e,m->f[r].s,sw,!sw,1);
  if(e->n>before)learned[nl++]=before;
 }
 for(int i=4;i<one&&!k_stop(e);i++){
  for(int j=4;j<=i;j++)pairup(e,i,j);
 }
 if(k_stop(e))return;
 int balanced=e->n;
 meet(e,&ix,two);
 if(k_stop(e))return;
 int stop=e->n+(e->budget-e->tries)/6;
 if(stop>CAP)stop=CAP;
 for(int p=0;p<nl&&p<8&&e->n<stop&&!k_stop(e);p++){
  int i=learned[p];k_try(e,"ax",i,0,1);
  for(int j=0;j<4;j++)pairup(e,i,j);
 }
 for(int i=pre?pre:one;i<two&&e->n<stop&&!k_stop(e);i++){
  k_try(e,"ax",i,0,1);
  for(int j=0;j<4;j++)pairup(e,i,j);
 }
 meet(e,&ix,balanced);
}
