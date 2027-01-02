/* History is a contingency table: target shape vs successful last join. */
typedef struct {int freq[16][3];} Memory;
static int shape(const int64_t *x,const int64_t *y,const int64_t *z){
 int neg=0,pos=0,big=0,zero=0,match=0;
 for(int i=0;i<12;i++){
   neg+=z[i]<0;pos+=z[i]>0;zero+=z[i]==0;
   big+=llabs(z[i])>2*(llabs(x[i])+llabs(y[i]))+1;
   match+=z[i]==x[i]||z[i]==y[i]||z[i]==0||z[i]==1;
 }
 return (neg&&pos)+2*(big>=2)+4*(zero>=2)+8*(match>=3);
}
static void update(Memory *m,const char *term,int pass,const int64_t *x,const int64_t *y,const int64_t *z){
 if(!pass||strlen(term)<4)return;
 while(*term=='a')term++;
 int op=*term=='*'?1:strchr("mn",*term)?2:0;
 ++m->freq[shape(x,y,z)][op];
}
static int route(const Memory *m,KSearch *e){
 int k=shape(e->terms[0].v,e->terms[1].v,e->goal.v);
 int a=0,b=0,c=0;
 for(int j=0;j<16;j++){
   int d=__builtin_popcount(k^j),w=d==0?6:d==1?1:0;
   a+=w*m->freq[j][0];b+=w*m->freq[j][1];c+=w*m->freq[j][2];
 }
 return a+c>3*b+8 && (!(k&1)||(k&8));
}
typedef struct {int skip,idx[32768],side[2][4096],div[16001],nd;} Join;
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
/* Canonical orientation of a column, shared by a and -a. */
static int locate(KSearch *e,Join *u,const int64_t *v,int add) {
 uint64_t h=0;int flip=0;
 for(int k=0;k<12;k++){
    if(!flip && v[k])flip=v[k]<0?-1:1;
    uint64_t w=(uint64_t)v[k];
    h=(h^(flip<0?0-w:w))*UINT64_C(1099511628211);
 }
 unsigned p=(h^(h>>32))&32767;
 while(u->idx[p]){
   int a=u->idx[p]; const int64_t *q=e->terms[abs(a)-1].v;
   int same=(a<0)==(flip<0),ok=1;
   for(int k=0;k<12;k++)if((uint64_t)v[k]!=(same?(uint64_t)q[k]:0-(uint64_t)q[k])){ok=0;break;}
   if(ok)return same?abs(a):-abs(a);
   p=(p+1)&32767;
 }
 if(add)u->idx[p]=flip<0?-add:add;
 return 0;
}
static void sums(KSearch *e,Join *u,int lo,int hi){
 if(k_stop(e))return;
 for(int i=lo;i<hi;i++)locate(e,u,e->terms[i].v,i+1);
 for(int i=0;i<hi&&!k_stop(e);i++){
   int64_t v[12]; int ok=1; ++e->tries;
   for(int j=0;j<12;j++)v[j]=k_op('-',e->goal.v[j],e->terms[i].v[j],&ok);
   int a=ok?locate(e,u,v,0):0;
   if(a)k_try(e,a<0?"-xy":"+xy",i,abs(a)-1,0);
 }
}
static void meet(KSearch *e,Join *u,int lo,int hi){
 sums(e,u,lo,hi);
 for(int i=lo;i<hi&&!k_stop(e);i++){
   if(!(u->skip&1)){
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

   }
   if(u->skip&2)continue;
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
static void bounds(KSearch *e,Join *u,int lo,int hi){
 for(int i=lo;i<hi&&!k_stop(e);i++){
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
   for(int sub=eq;sub;sub=(sub-1)&eq)if(!h[sub])h[sub]=i+1;
 }
}
static void focus(KSearch *e,Join *u,int one,int two){
 int begin=e->n;
 for(int i=one;i<two&&!k_stop(e);i++){
    const char *s=e->terms[i].expr;
    if(*s=='+'||*s=='-')k_try(e,"ax",i,0,1);
 }
 int end=e->n;
 for(int i=one;i<end&&!k_stop(e);i++){
   const char *s=e->terms[i].expr;
   if(*s=='a'&&strlen(s)<=4){
     k_try(e,"mx1",i,0,1);k_try(e,"nx1",i,0,1);
     k_try(e,"+xy",i,one-1,1);k_try(e,"+xy",i,one-2,1);
   }
 }
 for(int j=0;j<2;j++){
   k_try(e,"nx+1ay",j,1-j,1);k_try(e,"mx-0+1ay",j,1-j,1);
 }
 bounds(e,u,begin,e->n);
 for(int i=end;i<e->n&&!k_stop(e);i++)k_demand(e,i);
}
static void expand(const Memory *m,KSearch *e,Join *u,int one,int two,int tree){
 int n=tree;
 for(int i=one;i<tree&&!k_stop(e);i++)k_try(e,"ax",i,0,1);
 for(int i=one;i<two&&!k_stop(e);i++){
   k_try(e,"*xx",i,0,1);k_try(e,"+xx",i,0,1);
 }
 int end=e->n;
 sums(e,u,n,end);
 if(k_stop(e))return;
 for(int i=one;i<end&&!k_stop(e);i++){
   const char *s=e->terms[i].expr;
   if(s[0]!='a'||strlen(s)>6)continue;
   int t=e->n;
   k_try(e,"-x1",i,0,1);k_try(e,"+x1",i,0,1);
   k_try(e,"mx1",i,0,1);k_try(e,"nx1",i,0,1);
   for(int j=0;j<one&&!k_stop(e);j++){
     if(j>1&&j<one-2)continue;
     k_try(e,"mxy",i,j,1);k_try(e,"nxy",i,j,1);
     k_try(e,"+xy",i,j,1);
   }
   for(int k=t;k<e->n&&!k_stop(e);k++)k_demand(e,k);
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


 for(int i=4;i<one&&!k_stop(e);i++){
  k_try(e,"ax",i,0,1);
  for(int j=0;j<4;j++)pair_ops(e,i,j);
 }
 int two=e->n;
 fold_join(e,one,two);
 meet(e,&u,0,two);
 int focus_first=route(m,e);
 if(focus_first)focus(e,&u,one,two);
 for(int i=4;i<one&&!k_stop(e);i++)for(int j=4;j<=i;j++)pair_ops(e,i,j);
 int tree=e->n;
 u.skip=0;
 meet(e,&u,two,tree);
 if(k_stop(e))return;
 if(!focus_first)focus(e,&u,one,two);
 expand(m,e,&u,one,two,tree);
}
