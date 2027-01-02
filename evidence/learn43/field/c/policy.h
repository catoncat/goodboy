// A curriculum of verified parts, pooled across interchange of the inputs.
typedef struct {char s[96];int cnt,used;} Part;
typedef struct {int n;Part p[512];} Memory;
static void mirror(char *d,const char *s){
  for(;*s;s++) *d++=*s=='x'?'y':*s=='y'?'x':*s;
  *d=0;
}
static void update(Memory *m,const char *term,int pass,const int64_t *x,const int64_t *y,const int64_t *z){
 (void)x;(void)y;(void)z;
 if(!pass)return;
 for(int i=0;i<m->n;i++)m->p[i].used=0;
 for(const char *s=term;*s;s++){
   int len=k_span(s);if(len<2)continue;
   char t[96]={0},r[96];memcpy(t,s,len);mirror(r,t);
   if(strcmp(r,t)<0)strcpy(t,r);
   int i=0;while(i<m->n&&strcmp(t,m->p[i].s))i++;
   if(i==m->n){if(m->n==512)continue;strcpy(m->p[m->n++].s,t);}
   Part *a=&m->p[i];
   if(!a->used){a->cnt+=s==term?1:3;a->used=1;}
 }
 for(int i=1;i<m->n;i++){
   Part t=m->p[i];int j=i;
   while(j&&m->p[j-1].cnt<t.cnt){m->p[j]=m->p[j-1];j--;}
   m->p[j]=t;
 }
}
static const char *const opset[]={"*xy","+xy","-xy","-yx","mxy","nxy"};
static void pair(KSearch *e,int i,int j){
 for(int op=0;op<6;op++){
   if((i==2 || j==2) && op<=1)continue;
   if(op==0 && (i==3 || j==3))continue;
   if(i==j && op>=2)continue;
   if(op==2&&j==2)continue;
   if(op==3&&i==2)continue;
   k_try(e,opset[op],i,j,1);
 }
}
typedef struct {
 int masks[2][4096],ids[2][4096],cnt[2];
 int row,head[1024],next[16004];
} Match;
static unsigned bucket(int64_t x){return (uint64_t)x*11400714819323198485ull>>54;}
static void closecol(KSearch *e,Match *p,int i){
 if(k_stop(e))return;
 int64_t *v=e->terms[i].v,*z=e->goal.v;
 int eq=0,gt=0,lt=0,div=1;
 ++e->tries;
 for(int j=0;j<12;j++){
    if(v[j]==z[j])eq|=1<<j;
    else if(v[j]>z[j])gt=1;else lt=1;
    if(div && (v[j]?v[j]!=-1&&z[j]%v[j]!=0:z[j]!=0))div=0;
 }
 if(eq && !(gt&&lt)){
  int o=gt;
  if(!p->ids[o][eq]){
   for(int j=0;j<p->cnt[o]&&!k_stop(e);j++){
      e->tries++;
      int mask=p->masks[o][j];
      if((eq|mask)==4095) {k_try(e,o?"nxy":"mxy",i,p->ids[o][mask]-1,0);break;}
   }
   p->ids[o][eq]=i+1;p->masks[o][p->cnt[o]++]=eq;
  }
 }
 int r=p->row;unsigned h=bucket(v[r]);
 p->next[i]=p->head[h];p->head[h]=i+1;
 if(div && v[r] && !k_stop(e)){
   e->tries++;
   int64_t q=z[r]/v[r];
   for(int k=p->head[bucket(q)];k&&!k_stop(e);k=p->next[k-1]){
     e->tries++;
     int64_t *w=e->terms[k-1].v;if(w[r]!=q)continue;
     int j=0;
     for(;j<12;j++)if((__int128)v[j]*w[j]!=z[j])break;
     if(j==12)k_try(e,"*xy",i,k-1,0);
   }
 }
 k_demand(e,i);
}
static void project(const Memory *m,KSearch *e,int *learned,int n,int row,int start){
 // Project absolute-value constraints onto one informative row.
 {
   int head[1024]={0},next[1024],r=row;
   for(int i=0;i<n;i++){
     unsigned h=bucket(e->terms[learned[i]].v[r]);next[i]=head[h];head[h]=i+1;
   }
   for(int ri=0;ri<m->n&&!k_stop(e);ri++){
     e->tries++;
     const char *s=m->p[ri].s;if(m->p[ri].cnt<3)break;
     if(*s!='a'||strlen(s)!=4||s[2]!='x'||s[3]!='y'||!strchr("+-*",s[1]))continue;
     for(int i=start;i<n&&!k_stop(e);i++){
       int64_t v=e->terms[learned[i]].v[r];
       for(int sign=-1;sign<=1&&!k_stop(e);sign+=2){
          int64_t z=sign*e->goal.v[r];int ok=1;
          if(s[1]=='*'&&(!v||z%v)){e->tries++;continue;}
          int64_t q=s[1]=='*'?z/v:s[1]=='+'?k_op('-',z,v,&ok):k_op('-',v,z,&ok);
          e->tries++;
          if(!ok)continue;
          for(int j=head[bucket(q)];j&&!k_stop(e);j=next[j-1]){
            if(j-1>i){e->tries++;continue;}
            k_try(e,s,learned[i],learned[j-1],0);
          }
       }
     }
   }
 }
}
static void envelope(KSearch *e,int i,int *ids,int *cnt){
 if(k_stop(e))return;
 ++e->tries;
 int pos=0,neg=0,lo=1,hi=1;
 for(int j=0;j<12;j++){
    int64_t v=e->terms[i].v[j],z=e->goal.v[j];
    if(v==z)pos|=1<<j;
    if(v==-z)neg|=1<<j;
    if(v < -z)lo=0;
    if(v > z)hi=0;
 }
 if(!(pos|neg)||(!lo&&!hi))return;
 if(*cnt<10 && __builtin_popcount(pos|neg)>=7)ids[(*cnt)++]=i;
 for(int j=0;j<*cnt&&!k_stop(e);j++){
    int k=ids[j];if(i==k)continue;
    int l=lo,h=hi;
    e->tries++;
    for(int t=0;t<12&&(l||h);t++){
      int64_t a=e->terms[i].v[t],b=e->terms[k].v[t],z=e->goal.v[t];
      int64_t mn=a<b?a:b,mx=a>b?a:b;
      l&=mn==z||mn==-z;h&=mx==z||mx==-z;
    }
    if(l||h)k_try(e,l?"anxy":"amxy",i,k,0);
 }
}
static void query(const Memory *m,KSearch *e){
 Match p={0};
 for(int i=1;i<12;i++)if(llabs(e->goal.v[i])>llabs(e->goal.v[p.row]))p.row=i;
 for(int i=0;i<4;i++){
   KTerm t=e->terms[i];++e->tries;int h=k_find(e,&t);
   if(h<0)e->slots[-h-1]=i+1;
   e->n=i+1;
   if(!memcmp(t.v,e->goal.v,sizeof t.v)){e->done=1;e->solution=t;return;}
 }
 for(int i=0;i<4;i++){for(int j=0;j<=i;j++)pair(e,i,j);}
 for(int i=0;i<2;i++)k_try(e,"ax",i,0,1);
 int end=e->n;
 for(int i=4;i<end;i++){
    k_try(e,"ax",i,0,1);
    for(int j=0;j<4;j++)pair(e,i,j);
 }
 int second=e->n;
 // Primitive fragments and verified recurring arguments.
 int learned[128],n=0;
 for(int i=0;i<end;i++)if(i!=2)learned[n++]=i;
 int nonneg=1;for(int j=0;j<12;j++)if(e->goal.v[j]<0)nonneg=0;
 for(int k=0;k<m->n && n<50&&!k_stop(e);k++){
   if(m->p[k].cnt<3)break;
   for(int u=0;u<2&&!k_stop(e);u++){
     char s[96];if(u)mirror(s,m->p[k].s);else strcpy(s,m->p[k].s);
     KTerm t;int ok=1;e->tries++;
     strcpy(t.expr,s);
     for(int j=0;j<12;j++)t.v[j]=k_eval(s,e->terms[0].v[j],e->terms[1].v[j],&ok);
     if(!ok)continue;
     k_insert(e,&t,1);if(k_stop(e))return;
     int index=k_find(e,&t); // deduplication, not a goal lookup
     if(index>=4){int j=0;while(j<n&&learned[j]!=index)j++;if(j==n)learned[n++]=index;}
   }
 }
 // If a positive-part relation has evidence, test it at the largest
 // output (which must lie on its affine branch).
 if(nonneg&&!k_stop(e)){
   for(int k=0;k<m->n&&!k_stop(e);k++){
     const char *s=m->p[k].s;if(m->p[k].cnt<3)break;
     e->tries++;
     if(s[0]!='m'||strlen(s)!=5)continue;
     int offset=s[1]=='0'?2:1;
     if((offset==1&&s[4]!='0')||s[offset]!='+'||
        s[offset+1]!='x'||s[offset+2]!='y')continue;
     int h[1024]={0},next[128],r=p.row;
     for(int i=0;i<n&&!k_stop(e);i++){
       int64_t v=e->terms[learned[i]].v[r];
       int ok=1;int64_t d=k_op('-',e->goal.v[r],v,&ok);
       unsigned b=bucket(v);next[i]=h[b];h[b]=i+1;
       e->tries++;
       if(ok)for(int j=h[bucket(d)];j&&!k_stop(e);j=next[j-1])
         k_try(e,s,learned[i],learned[j-1],0);
     }
     break;
   }
 }
 if(nonneg)project(m,e,learned,n,p.row,0);
 int done=0;
 // Close the most frequent internal nodes before the full agenda.
 unsigned char seen[16004]={0};
 for(int j=0;j<n&&!k_stop(e);j++){
    int i=learned[j];seen[i]=1;closecol(e,&p,i);
 }

 while(done<e->n&&!k_stop(e)){if(!seen[done])closecol(e,&p,done);done++;}
 for(int i=4;i<end&&!k_stop(e);i++){
  for(int j=4;j<=i;j++)pair(e,i,j);
 }
 while(done<e->n&&!k_stop(e))closecol(e,&p,done++);
 if(nonneg&&!k_stop(e)){
    int ids[1024],cnt=0;
    for(int j=0;j<second&&cnt<1024;j++)ids[cnt++]=j;

    int eligible[10],used=0;
    for(int j=0;j<e->n&&!k_stop(e);j++)envelope(e,j,eligible,&used);
    if(e->tries<11500)project(m,e,ids,cnt,p.row,end);
 }
 for(int i=end;i<second&&!k_stop(e);i++){
   k_try(e,"ax",i,0,1);
   for(int j=0;j<4;j++)pair(e,i,j);
   while(done<e->n&&!k_stop(e))closecol(e,&p,done++);
 }
}
