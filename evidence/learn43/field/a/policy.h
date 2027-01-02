/* Retain verified subtrees above primitive cost, below long traces.
   The state is just a dictionary. No row data survives the problem. */
typedef struct { int n; char a[512][8]; } Memory;
static void update(Memory *m,const char *term,int pass,const int64_t *x,const int64_t *y,const int64_t *z) {
    (void)x;(void)y;(void)z;
    if(!pass)return;
    for(const char *p=term;*p;p++){
        int n=k_span(p); if(n<4||n>7)continue;
        char s[8]={0}; memcpy(s,p,n);
        int j=0;while(j<m->n&&strcmp(s,m->a[j]))j++;
        if(j==512)continue;
        if(j==m->n){m->n++;strcpy(m->a[j],s);}
    }
}
typedef struct {int side[2][4096],div[16001],nd;} Join;
static void pair_ops(KSearch *e,int i,int j){
 static const char *const ops[]={"*xy","+xy","-xy","-yx","mxy","nxy"};
 for(int k=0;k<6&&!k_stop(e);k++){
   if(i==j&&k>=2)break;
   if(j==2&&k<=2)continue;
   if(j==3&&k==0)continue;
   k_try(e,ops[k],i,j,1);
 }
}
/* Incremental join indexes. One divisibility test, three residual
   probes, one bound classification and (when applicable) one mask
   lookup. Each expression actually tried is charged by k_try. */
static void meet(KSearch *e,Join *u,int lo,int hi){
 for(int i=lo;i<hi&&!k_stop(e);i++){
   e->tries++;
   int divides=1;
   for(int j=0;j<12;j++){
      int64_t a=e->terms[i].v[j],b=e->goal.v[j];
      if(b&&(!a||b%a)){divides=0;break;}
   }
   if(divides){
     for(int k=0;k<u->nd&&!k_stop(e);k++){
       int b=u->div[k];
       k_try(e,"*xy",i,b,0);
       k_try(e,"a*xy",i,b,0);
     }
     u->div[u->nd++]=i;
   }
   k_demand(e,i);
   if(k_stop(e))return;
   e->tries++;
   int less=0,more=0,eq=0;
   for(int j=0;j<12;j++){
      int64_t a=e->terms[i].v[j],b=e->goal.v[j];
      less|=a<b;more|=a>b;eq|=(a==b)<<j;
   }
   if(!eq||(less&&more))continue;
   int *h=u->side[more];int need=4095^eq;
   if(k_stop(e))return;
   e->tries++;
   if(h[need]){k_try(e,more?"nxy":"mxy",i,h[need]-1,1);continue;}
   /* Index the witness by every subset it can cover. */
   for(int sub=eq;sub;sub=(sub-1)&eq)if(!h[sub])h[sub]=i+1;
 }
}
/* At a single anchor row, a folded sum/difference has at most
   four possible partner values. Validate bucket hits on all rows. */
static void fold_join(KSearch *e,int small,int end){
 if(k_stop(e))return;
 int row=0;
 for(int j=0;j<12;j++){
   if(e->goal.v[j]<0)return;
   if(e->goal.v[j]>e->goal.v[row])row=j;
 }
 int h[4096]={0},next[16001];
 for(int i=end-1;i>=0;i--){
   unsigned key=e->terms[i].v[row]&4095;
   next[i]=h[key];h[key]=i+1;
 }
 for(int i=0;i<small&&!k_stop(e);i++){
   uint64_t a=e->terms[i].v[row],b=e->goal.v[row];
   for(int k=0;k<4&&!k_stop(e);k++){
     unsigned key=(((k&1)?-b:b)+((k&2)?a:-a))&4095;
     ++e->tries;
     for(int p=h[key];p&&!k_stop(e);p=next[p-1])
       k_try(e,k&2?"a-xy":"a+xy",i,p-1,0);
   }
 }
}
static void query(const Memory *m,KSearch *e) {
 Join u={0};
 for(int i=0;i<4;i++){
  KTerm t=e->terms[i];e->tries++;k_insert(e,&t,1);
  if(e->done)return;
  if(e->n<=i)e->terms[e->n++]=t;
 }
 for(int i=0;i<4;i++){
  for(int j=0;j<=i;j++)pair_ops(e,i,j);
 }
 k_try(e,"ax",0,0,1);k_try(e,"ax",1,0,1);
 int one=e->n;

 for(int i=0;i<m->n&&!k_stop(e);i++){
   k_try(e,m->a[i],0,1,1);k_try(e,m->a[i],1,0,1);
 }
 /* Close the short learned basis before the wider generic frontier. */
 int lib=e->n;
 if(lib>one)meet(e,&u,0,lib);
 for(int i=4;i<one&&!k_stop(e);i++){
  k_try(e,"ax",i,0,1);
  for(int j=0;j<4;j++)pair_ops(e,i,j);
 }
 int two=e->n;
 fold_join(e,one,two);
 /* Transport trusted columns by a coordinate shift, then try
    enclosing the resulting column in a folded bound. */
 for(int i=one;i<lib&&!k_stop(e);i++){
   for(int j=0;j<2;j++)k_try(e,"+xy",i,j,1);
 }
 int middle=e->n;
 meet(e,&u,lib>one?lib:0,middle);
 for(int i=two;i<middle&&!k_stop(e);i++){
   for(int j=0;j<2;j++){
     k_try(e,"anxy",i,j,0);k_try(e,"amxy",i,j,0);
   }
 }
 for(int i=4;i<one&&!k_stop(e);i++)for(int j=4;j<=i;j++)pair_ops(e,i,j);
 int tree=e->n;
 for(int i=middle;i<tree&&!k_stop(e);i++)k_try(e,"ax",i,0,1);
 int fixed=e->n;
 meet(e,&u,middle,fixed);


 for(int j=0;j<one&&!k_stop(e);j++)for(int i=one;i<two&&!k_stop(e);i++){
   int n=e->n;pair_ops(e,i,j);k_try(e,"-0+xy",i,j,1);meet(e,&u,n,e->n);
 }
}
