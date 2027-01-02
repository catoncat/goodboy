// A vocabulary of verified parts, paired with a bidirectional expression chart.
typedef struct { char s[48]; unsigned short hits,inner,last; } Part;
typedef struct { int n,t; Part p[384]; } Memory;
static int value(const Part *p){return 4*p->hits+2*p->inner;}
static void update(Memory *m,const char *s,int pass,const int64_t *x,const int64_t *y,const int64_t *z){
 (void)x;(void)y;(void)z;
 if(!pass)return;
 m->t++;
 for(int a=0;s[a];a++){
  int len=k_span(s+a);
  if(len<4||len>=48)continue;
  char b[48];memcpy(b,s+a,len);b[len]=0;
  int i=0;
  while(i<m->n&&strcmp(m->p[i].s,b))i++;
  if(i==m->n){
   if(i>=384){
    i=0;for(int j=1;j<m->n;j++)if(value(m->p+j)<value(m->p+i)||(value(m->p+j)==value(m->p+i)&&m->p[j].last<m->p[i].last))i=j;
   }else m->n++;
   m->p[i]=(Part){0};strcpy(m->p[i].s,b);
  }
  Part *p=m->p+i;
  if(p->last!=m->t){p->hits++;p->inner+=a!=0;p->last=m->t;}
 }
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
static void search_chart(const Memory *m,KSearch *e){
 seeds(e);if(e->done)return;
 // Replay both orientations. Verified internal nodes and repeated discoveries go first.
 int d=e->n;
 for(int v=1;v>=0;v--)for(int i=0;i<m->n&&!k_stop(e);i++){
  const Part *p=m->p+i;
  if((value(p)>4)!=v)continue;
  k_try(e,p->s,0,1,1);k_try(e,p->s,1,0,1);
 }
 int early=e->n;
 if(k_stop(e))return;
 Chart c={0};
 for(int j=1;j<KEX;j++)if(llabs(e->goal.v[j])>llabs(e->goal.v[c.r]))c.r=j;

 c.r2=c.r?0:1;
 for(int j=0;j<KEX;j++)if(j!=c.r&&llabs(e->goal.v[j])>llabs(e->goal.v[c.r2]))c.r2=j;
 // Close the small chart first. All later stages extend the same hash tables.
 joins(e,&c,0);if(k_stop(e))return;


 for(int i=4;i<d;i++){
  offer(e,"ax",i,0,1);
  for(int j=0;j<4;j++)pair_ops(e,i,j);
 }
 if(e->done)return;
 int base=e->n;
 int nonneg=1;for(int j=0;j<KEX;j++)if(e->goal.v[j]<0) nonneg=0;
 for(int i=d;i<base&&!k_stop(e);i++)offer(e,"ax",i,0,1);
 int lib=e->n;

 joins(e,&c,early);if(k_stop(e))return;
 for(int i=4;i<d&&!k_stop(e);i++)for(int j=4;j<=i;j++)pair_ops(e,i,j);
 if(nonneg){magnitude(e,&c,0,d);magnitude(e,&c,early,base);}
 for(int i=d;i<early&&!k_stop(e)&&e->tries<8500;i++){

  for(int j=0;j<2;j++)pair_ops(e,i,j);
 }
 int s=e->n;
 if(nonneg)for(int i=lib;i<s&&!k_stop(e);i++)offer(e,"ax",i,0,1);
 s=e->n;
 joins(e,&c,lib);if(k_stop(e))return;
 for(int i=early;i<lib&&!k_stop(e)&&e->tries<12200;i++){
  offer(e,"ax",i,0,1);
  for(int j=0;j<4;j++)pair_ops(e,i,j);
 }
 joins(e,&c,s);
}
// If the product already uses magnitudes and every observed target
// is nonnegative, prefer the sign-invariant extrapolation.
static void query(const Memory *m,KSearch *e){
 search_chart(m,e);
 if(e->done && e->solution.expr[0]=='*' && strchr(e->solution.expr,'a') && e->tries<e->budget){
  for(int j=0;j<KEX;j++)if(e->goal.v[j]<0)return;
  char tmp[KLEN];
  if(k_join(tmp,"ax",e->solution.expr,"")){e->tries++;strcpy(e->solution.expr,tmp);}
 }
}
