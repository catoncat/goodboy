// Evidence for the kind of operation that can close a task. No expressions stored.
typedef struct { int n[8][3]; } Memory;
static int profile(const int64_t*x,const int64_t*y,const int64_t*z){
 int same=0,neg=0,pos=0;double a=0,b=0;
 for(int i=0;i<12;i++){
   a+=x[i]*x[i]+y[i]*y[i];b+=(double)z[i]*z[i];
   same+=z[i]==x[i]||z[i]==y[i]||z[i]==0;
   neg|=z[i]<0;pos|=z[i]>0;
 }
 return (neg&&pos)+2*(b>5*a)+4*(same>=3);
}
static void update(Memory*m,const char*s,int pass,const int64_t*x,const int64_t*y,const int64_t*z){
 if(!pass||strlen(s)<5)return;
 int p=profile(x,y,z);
 m->n[p][*s=='*'?1:strchr("mn",*s)?2:0]++;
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
 for(int i=end;i<second&&!k_stop(e);i++)if(e->terms[i].expr[0]=='a')
    for(int k=1;k<6;k++)k_try(e,opset[k],i,3,1);


 int done=0;
 for(;done<second&&!k_stop(e);done++){closecol(e,&p,done);k_demand(e,done);}
 for(int i=4;i<end&&!k_stop(e);i++)for(int j=4;j<=i;j++)pair(e,i,j);


 const int *a=m->n[profile(e->terms[0].v,e->terms[1].v,e->goal.v)];
 int total=a[0]+a[1]+a[2];
 int mode=total>=4 && a[0]*2>=total;
 int third=e->n;
 while(done<third&&!k_stop(e)){closecol(e,&p,done);k_demand(e,done++);}
 if(mode)for(int i=end;i<second&&!k_stop(e);i++)for(int j=0;j<2;j++)k_try(e,"*xy",i,j,1);
 if(mode)while(done<e->n&&!k_stop(e)){k_demand(e,done++);}
 for(int i=end;i<third&&!k_stop(e);i++)k_try(e,"ax",i,0,1);

 if(!mode)
 for(int i=end;i<second&&!k_stop(e);i++)for(int j=0;j<2;j++)k_try(e,"*xy",i,j,1);
 
 while(done<e->n&&!k_stop(e)){
    if(!mode)closecol(e,&p,done);
    k_demand(e,done);
    done++;
 }
 for(int i=end;i<second&&!k_stop(e);i++){
   for(int j=0;j<2;j++)for(int k=1;k<6;k++)k_try(e,opset[k],i,j,1);
   while(done<e->n&&!k_stop(e)){
      if(!mode)closecol(e,&p,done);
      k_demand(e,done);
      done++;
   }
 }
}
