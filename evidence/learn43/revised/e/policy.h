// Each lesson votes for a direction of variation, never for an expression.
// Paired coordinates have a shared vote to respect x/y exchange.
enum { NF=7 };
static const char *const directions[NF][2]={
 {"mx0","my0"},{"mxy",0},{"m+xy0",0},{"*xax","*yay"},
 {"*xay","*yax"},{"a*xy",0},{"m*xx*yy",0}};
typedef struct { unsigned short vote[NF],total; } Memory;
static double dot(const double *x,const double *y){
 double t=0;for(int j=0;j<12;j++)t+=x[j]*y[j];return t;
}
static void remove_span(double *z,double q[][12],int n){
 for(int i=0;i<n;i++){
  double d=dot(q[i],q[i]);if(d<1e-9)continue;
  double w=dot(z,q[i])/d;for(int j=0;j<12;j++)z[j]-=w*q[i][j];
 }
}
static void update(Memory *m,const char *term,int pass,const int64_t *x,const int64_t *y,const int64_t *z){
 (void)term;(void)pass;
 double q[6][12],res[12];
 for(int j=0;j<12;j++){
  q[0][j]=1;q[1][j]=x[j];q[2][j]=y[j];q[3][j]=x[j]*x[j];
  q[4][j]=x[j]*y[j];q[5][j]=y[j]*y[j];res[j]=z[j];
 }
 for(int i=0;i<6;i++)remove_span(q[i],q,i);
 remove_span(res,q,6);double d=dot(res,res);
 if(d<1e-8)return;
 int best=-1;double high=.35;
 for(int f=0;f<NF;f++)for(int h=0;h<2&&directions[f][h];h++){
  int ok=1;double v[12];for(int j=0;j<12;j++)v[j]=k_eval(directions[f][h],x[j],y[j],&ok);
  remove_span(v,q,6);double a=dot(v,v);if(a<1e-9)continue;
  double b=dot(v,res);double gain=b*b/(a*d);
  if(gain>high){high=gain;best=f;}
 }
 if(best>=0)m->vote[best]++;
 if(++m->total==128){for(int i=0;i<NF;i++)m->vote[i]/=2;m->total/=2;}
}
static int elect(const Memory *m,const char **sym){
 int n=6,used=0;
 while(n<10){
  int best=-1,high=2;
  for(int i=0;i<NF;i++)if(!(used>>i&1)&&m->vote[i]>high){
   high=m->vote[i];best=i;
  }
  if(best<0)break;
  used|=1<<best;
  if(directions[best][1]&&n==9)continue;
  sym[n++]=directions[best][0];if(directions[best][1])sym[n++]=directions[best][1];
 }
 return n;
}
// Primitive evaluation avoids parsing short prefix programs on every row.
// A semantic duplicate consumes a try but needs no rendered string.
static void offer(KSearch *e,const char *body,int l,int r,int keep){
 if(k_stop(e))return;
 ++e->tries;
 const KTerm *a=e->terms+l,*b=e->terms+r;
 KTerm t;int ok=1;
 for(int j=0;j<KEX;j++){
  int64_t x=a->v[j],y=b->v[j];
  if(body[0]=='a'&&body[1]!='x'){
   t.v[j]=k_op('a',k_op(body[1],x,y,&ok),0,&ok);
  }else if(body[0]=='a')t.v[j]=k_op('a',x,0,&ok);
  else if(body[1]=='y')t.v[j]=k_op(body[0],y,x,&ok);
  else t.v[j]=k_op(body[0],x,body[2]=='x'?x:y,&ok);
  if(!ok)return;
 }
 int win=!memcmp(t.v,e->goal.v,sizeof t.v);
 if(!win&&!keep)return;
 int slot=win?0:k_find(e,&t);
 if(!win&&slot>=0)return;
 if(!k_join(t.expr,body,a->expr,b->expr))return;
 if(win){e->solution=t;e->done=1;}
 else{e->terms[e->n]=t;e->slots[-1-slot]=++e->n;}
}
static const char *const basic[]={"*xy","+xy","-xy","-yx","mxy","nxy"};
static void pair_ops(KSearch *e,int a,int b){
 if(a==b){offer(e,"*xx",a,0,1);offer(e,"+xx",a,0,1);return;}
 for(int k=0;k<6;k++)offer(e,basic[k],a,b,1);
}
static void seeds(KSearch *e){
 for(int i=0;i<4;i++){
  e->tries++;int h=k_find(e,e->terms+i);
  if(h<0)e->slots[-1-h]=i+1;
  e->n++;
  if(!memcmp(e->terms[i].v,e->goal.v,sizeof e->goal.v)){e->done=1;e->solution=e->terms[i];return;}
 }
 for(int i=0;i<4;i++){
  if(i<2)offer(e,"ax",i,0,1);
  for(int j=0;j<=i;j++)pair_ops(e,i,j);
 }
}
// A mask marks rows where a half already explains the output.
// Keep the first representative of each mask. A complementary cover is
// sufficient because opposite-side violations have been excluded.
typedef struct { int head[8192],next[16004],r,r2,dual[8192],prev[16004]; int mask[2][4096],idx[2][4096],cnt[2]; unsigned char used[2][4096]; } Chart;
static unsigned bucket(int64_t v){return ((uint64_t)v*UINT64_C(11400714819323198485))>>51;}
static void joins(KSearch *e,Chart *c,int start){
 int end=e->n;
 for(int i=start;i<end&&!k_stop(e);i++){
  e->tries++;
  unsigned h=bucket(e->terms[i].v[c->r]);c->next[i]=c->head[h];c->head[h]=i+1;
  h^=bucket(e->terms[i].v[c->r2]*UINT64_C(73));c->prev[i]=c->dual[h];c->dual[h]=i+1;
  int lo=0,hi=0,eq=0;
  for(int j=0;j<KEX;j++){
   int64_t a=e->terms[i].v[j],g=e->goal.v[j];
   lo|=a<g;hi|=a>g;eq|=(a==g)<<j;
  }
  if(eq&&(!lo||!hi)&&!c->used[hi][eq]){
   int d=hi;c->used[d][eq]=1;
   for(int j=0;j<c->cnt[d]&&!k_stop(e);j++){
    e->tries++;
    if((eq|c->mask[d][j])==4095)offer(e,d?"nxy":"mxy",i,c->idx[d][j],1);
   }
   int n=c->cnt[d]++;
   c->idx[d][n]=i;c->mask[d][n]=eq;
  }
 }
 for(int i=start;i<end&&!k_stop(e);i++){
  k_demand(e,i);
  if(k_stop(e))break;
  e->tries++;
  KTerm q;int zero=0,ok=1;
  for(int j=0;j<KEX;j++){
   int64_t a=e->terms[i].v[j],g=e->goal.v[j];
   if(!a){if(g){ok=0;break;}zero|=1<<j;continue;}
   if(g%a){ok=0;break;}q.v[j]=g/a;
  }
  if(!ok)continue;
  if(!zero){
   int k=k_find(e,&q);
   if(k>=0)offer(e,"*xy",i,k,1);
  }else{
   for(int ptr=c->head[bucket(q.v[c->r])];ptr&&!k_stop(e);ptr=c->next[ptr-1]){
    int k=ptr-1;
    e->tries++;
    int j=0;for(;j<KEX;j++)if(!(zero>>j&1)&&e->terms[k].v[j]!=q.v[j])break;
    if(j==KEX)offer(e,"*xy",i,k,1);
   }
  }
 }
}
// Two coordinates index partners under four possible sign pairs. Confirm all
// signs simultaneously by evaluating one actual expression per hit.
static void magnitude(KSearch *e,Chart *c,int start,int end){
 int r=c->r;
 for(int i=start;i<end&&!k_stop(e);i++){
  for(int form=0;form<8&&!k_stop(e);form++){
   e->tries++;
   int ok=1;int64_t g=e->goal.v[r],a=e->terms[i].v[r];
   int64_t b=k_op('-',form&1?-g:g,a,&ok);
   if(form&2)b=k_op('-',0,b,&ok);
   int64_t g2=e->goal.v[c->r2],a2=e->terms[i].v[c->r2];
   int64_t b2=k_op('-',form&4?-g2:g2,a2,&ok);
   if(form&2)b2=k_op('-',0,b2,&ok);
   if(!ok)continue;
   unsigned h=bucket(b)^bucket(b2*UINT64_C(73));
   for(int ptr=c->dual[h];ptr&&!k_stop(e);ptr=c->prev[ptr-1]){
    int k=ptr-1;
    if(k>i)continue;
    offer(e,form&2?"a-xy":"a+xy",i,k,0);
   }
  }
 }
}
// Integer linear elimination modulo a prime. Every proposed identity is
// re-evaluated in the original int64 domain. Columns 0..r-1 of a code
// carry basis coefficients, the rest are the quotient coordinates.
enum { P=1000003, CAP=2400 };
typedef struct { int a[12]; } Code;
typedef struct {Code row[12],goal,z[CAP];int r,head[4096],next[CAP];const char *sym[10];} Space;
static int mod(int64_t t){int v=t%P;return v<0?v+P:v;}
static int inv(int x){
 int z=1;for(int n=P-2;n;n/=2){if(n&1)z=mod((int64_t)z*x);x=mod((int64_t)x*x);}return z;
}
static Code project(Space *s,const int64_t *x){
 Code c;
 for(int j=0;j<12;j++){int64_t t=0;for(int k=0;k<12;k++)t+=(int64_t)s->row[j].a[k]*x[k];c.a[j]=mod(t);}
 return c;
}
static int setup(Space *s,KSearch *e,const char **sym,int n){
 for(int i=0;i<12;i++)s->row[i].a[i]=1;
 for(int i=0;i<n&&!k_stop(e);i++){
  e->tries++;
  int64_t vals[12];int ok=1;
  for(int j=0;j<12;j++)vals[j]=k_eval(sym[i],e->terms[0].v[j],e->terms[1].v[j],&ok);
  if(k_stop(e))return 0;
  e->tries++;
  Code c=project(s,vals);int r=s->r,p=r;
  while(p<12&&!c.a[p])p++;
  if(p==12)continue;
  s->sym[s->r++]=sym[i];
  Code tmp=s->row[r];s->row[r]=s->row[p];s->row[p]=tmp;
  int z=inv(c.a[p]);c.a[p]=c.a[r];
  for(int j=0;j<12;j++)s->row[r].a[j]=mod((int64_t)s->row[r].a[j]*z);
  for(int j=0;j<12;j++)if(j!=r&&c.a[j])
   for(int k=0;k<12;k++)s->row[j].a[k]=mod(s->row[j].a[k]-(int64_t)c.a[j]*s->row[r].a[k]);
 }
 if(k_stop(e))return 0;
 ++e->tries;s->goal=project(s,e->goal.v);return 1;
}
static int key(Space *s,Code c){
 unsigned h=0;for(int i=s->r;i<12;i++)h=(h^c.a[i])*16777619u;return (h^(h>>16))&4095;
}
static void lift(Space *s,KSearch *e,Code t,int i,int sign,int j){
 if(k_stop(e))return;
 e->tries++;
 char out[96]="0",buf[96];int size=0;
 for(int k=0;k<s->r;k++){
  int v=mod(t.a[k]-sign*s->z[j].a[k]);if(v>P/2)v-=P;
  if((size+=abs(v))>14)return;
  for(int l=0;l<abs(v);l++){
   if(!k_join(buf,v<0?"-xy":"+xy",out,s->sym[k]))return;
   strcpy(out,buf);
  }
 }
 if(size>0){
  int complexity=0;
  const char *parts[2]={e->terms[i].expr,e->terms[j].expr};
  for(int u=0;u<2;u++)for(const char *b=parts[u];*b;b++)complexity+=(*b=='a'||*b=='n'||*b=='m');
  if(complexity>=3&&size>=6)return;
 }
 if(i!=2){
  if(!k_join(buf,"+xy",out,e->terms[i].expr))return;
  strcpy(out,buf);
 }
 if(j!=2){
  if(!k_join(buf,sign==1?"+xy":"-xy",out,e->terms[j].expr))return;
  strcpy(out,buf);
 }
 if(k_stop(e))return;
 e->tries++;int ok=1;
 for(int k=0;k<12;k++)if(k_eval(out,e->terms[0].v[k],e->terms[1].v[k],&ok)!=e->goal.v[k]||!ok)return;
 strcpy(e->solution.expr,out);e->done=1;
}
static void quotient(Space *s,KSearch *e,int start,int end){
 if(end>CAP)end=CAP;
 for(int i=start;i<end&&!k_stop(e);i++){
  e->tries++;s->z[i]=project(s,e->terms[i].v);int h=key(s,s->z[i]);
  s->next[i]=s->head[h];s->head[h]=i+1;
 }
 for(int u=start;u<end&&!k_stop(e);u++){
  int i=u==2?0:u==0?2:u;
  Code t;for(int k=0;k<12;k++)t.a[k]=mod(s->goal.a[k]-s->z[i].a[k]);
  for(int sign=1;sign>=-1&&!k_stop(e);sign-=2){
   ++e->tries;Code want=t;
   if(sign<0)for(int k=s->r;k<12;k++)want.a[k]=mod(-want.a[k]);
   int seen=0;
   for(int p=s->head[key(s,want)];p&&!k_stop(e)&&seen<3;p=s->next[p-1]){
    int j=p-1;
    if(memcmp(want.a+s->r,s->z[j].a+s->r,(12-s->r)*sizeof(int)))continue;
    seen++;lift(s,e,t,i,sign,j);
   }
  }
 }
}
static void query(const Memory *m,KSearch *e){
 seeds(e);if(e->done)return;
 int d=e->n;
 Chart c={0};
 for(int j=1;j<KEX;j++)if(llabs(e->goal.v[j])>llabs(e->goal.v[c.r]))c.r=j;
 c.r2=c.r?0:1;
 for(int j=0;j<KEX;j++)if(j!=c.r&&llabs(e->goal.v[j])>llabs(e->goal.v[c.r2]))c.r2=j;
 joins(e,&c,0);if(k_stop(e))return;
 for(int i=4;i<d;i++){
  offer(e,"ax",i,0,1);
  for(int j=0;j<4;j++)pair_ops(e,i,j);
 }
 if(e->done)return;
 int base=e->n;
 int nonneg=1;for(int j=0;j<KEX;j++)if(e->goal.v[j]<0) nonneg=0;
 for(int i=d;i<base&&!k_stop(e);i++)offer(e,"ax",i,0,1);
 int mid=e->n;
 joins(e,&c,d);if(k_stop(e))return;

 Space s={0};
 const char *sym[10]={"1","x","y","*xx","*xy","*yy"};
 int rank=elect(m,sym);
 if(!setup(&s,e,sym,rank))return;
 quotient(&s,e,0,mid);if(k_stop(e))return;
 for(int i=4;i<d&&!k_stop(e);i++)for(int j=4;j<=i;j++)pair_ops(e,i,j);
 int last=e->n;
 joins(e,&c,mid);if(k_stop(e))return;
 quotient(&s,e,mid,last);if(k_stop(e))return;
 if(nonneg)magnitude(e,&c,0,base);
 if(k_stop(e))return;
 for(int i=d;i<base&&!k_stop(e)&&e->tries<13500;i++){
  for(int j=0;j<2;j++)pair_ops(e,i,j);
  if(e->n-last>=120){quotient(&s,e,last,e->n);last=e->n;}
 }
 quotient(&s,e,last,e->n);
}
