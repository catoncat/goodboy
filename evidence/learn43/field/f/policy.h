// Verified dictionary. Priority is support per character, computed on update only.
typedef struct {char s[32];int hits;} Entry;
typedef struct {int count;Entry r[560];} Memory;
static int rank(const void *a,const void*b){
    const Entry *x=a,*y=b;
    int d=y->hits*(int)strlen(x->s)-x->hits*(int)strlen(y->s);
    return d?d:strcmp(x->s,y->s);
}
static void update(Memory *m,const char *term,int pass,const int64_t *x,const int64_t *y,const int64_t *z){
    (void)x;(void)y;(void)z;
    if(!pass)return;
    for(int i=0;term[i];i++){
        int n=k_span(term+i);if(n<4||n>23)continue;
        char s[32]={0};memcpy(s,term+i,n);
        if(!strchr(s,'x')&&!strchr(s,'y'))continue;
        char *first=strpbrk(s,"xy");if(*first=='y')for(int h=0;h<n;h++)if(s[h]=='x'||s[h]=='y')s[h]^='x'^'y';
        int j=0;while(j<m->count&&strcmp(m->r[j].s,s))j++;
        if(j==m->count){if(j>=560)continue;strcpy(m->r[j].s,s);m->count++;}
        m->r[j].hits+=i?2:3;
    }
    qsort(m->r,m->count,sizeof(Entry),rank);
}
static const char *const ops6[]={"*xy","+xy","-xy","-yx","mxy","nxy"};
static void pair6(KSearch *e,int i,int j){
    for(int k=0;k<6&&!k_stop(e);++k){
        if((i==j&&(k>1)) || ((i==2||j==2)&&k<2) || ((i==3||j==3)&&k==0))continue;
        k_try(e,ops6[k],i,j,1);
    }
}
// Score each operand once. For min/max, a bit indexes a feasible partner.
// Intersect the bitsets for every row not already explained by this operand.
static void joins(KSearch *e,int end){
    int idx[2][64],cnt[2]={0},fac[64],nf=0;
    uint64_t conflicts[2][12]={{0}},present[2]={0};
    for(int i=0;i<end&&!k_stop(e);i++){
        e->tries++;
        int lt=0,gt=0,div=1,zero=0;
        KTerm want;
        for(int r=0;r<12;r++){
            int64_t u=e->terms[i].v[r],z=e->goal.v[r];
            if(u<z)lt|=1<<r;if(u>z)gt|=1<<r;
            if(!u){if(z)div=0;zero=1;}
            else if(z%u)div=0;else want.v[r]=z/u;
        }
        if(div&&!zero&&!k_stop(e)){
            e->tries++;int p=k_find(e,&want);if(p>=0)k_try(e,"*xy",i,p,0);
        }
        if(div && i!=2 && i!=3 && nf<40){
            if(zero)for(int j=0;j<nf&&!k_stop(e);j++)k_try(e,"*xy",i,fac[j],0);
            fac[nf++]=i;
        }
        for(int k=0;k<2&&!k_stop(e);k++){
            if((k?lt:gt)||(lt|gt)==4095)continue;
            int mask=lt|gt;
            e->tries++;
            uint64_t avail=present[k];
            for(int j=mask;j;j&=j-1)avail &= ~conflicts[k][__builtin_ctz(j)];
            if(avail)k_try(e,k?"nxy":"mxy",i,idx[k][__builtin_ctzll(avail)],0);
            if(cnt[k]<64){
                uint64_t bit=UINT64_C(1)<<cnt[k];present[k]|=bit;
                for(int j=mask;j;j&=j-1)conflicts[k][__builtin_ctz(j)]|=bit;
                idx[k][cnt[k]++]=i;
            }
        }
        k_demand(e,i);
    }
}
// Check an absolute-valued composite in one counted pass, rejecting at the
// first conflicting example. No separate score or intermediate column.
static void magnitude(KSearch *e,char op,int i,int j){
    if(k_stop(e))return;
    e->tries++;
    KTerm *a=e->terms+i,*b=e->terms+j;
    int ok=1;
    for(int r=0;r<12;r++){
        int64_t v=k_op(op,a->v[r],b->v[r],&ok);
        if(k_op('a',v,0,&ok)!=e->goal.v[r]||!ok)return;
    }
    char form[]={'a',op,'x','y',0};
    if(k_join(e->solution.expr,form,a->expr,b->expr))e->done=1;
}
static void query(const Memory *m,KSearch *e){
    for(int i=0;i<4;i++){
        KTerm t=e->terms[i];e->tries++;
        int p=k_find(e,&t);if(p<0)e->slots[-1-p]=i+1;e->n=i+1;
        if(!memcmp(t.v,e->goal.v,sizeof t.v)){e->solution=t;e->done=1;return;}
    }
    for(int i=0;i<2;i++)k_try(e,"-0x",i,0,1);
    for(int i=0;i<4;i++){
        if(i<2)k_try(e,"ax",i,0,1);
        for(int j=0;j<=i;j++)pair6(e,i,j);
    }
    // Inject the trusted vocabulary in both orientations before widening.
    int one=e->n;
    for(int i=0;i<m->count&&!k_stop(e)&&i<64;i++){
        k_try(e,m->r[i].s,0,1,1);k_try(e,m->r[i].s,1,0,1);
    }
    int promoted=e->n;
    int nonneg=1;
    for(int r=0;r<12;r++)if(e->goal.v[r]<0)nonneg=0;
    if(nonneg){
        for(int i=4;i<promoted&&!k_stop(e);i++)k_try(e,"ax",i,0,1);
        for(int i=promoted;i<e->n&&!k_stop(e);i++) k_try(e,"+x1",i,0,0);
        for(int i=one;i<promoted&&!k_stop(e)&&i<one+16;i++){
            for(int j=0;j<one&&!k_stop(e);j++){
                if(j==2)continue;
                magnitude(e,'*',i,j);
                magnitude(e,'+',i,j);
                magnitude(e,'-',i,j);
            }
        }
    }
    joins(e,promoted);
    for(int i=4;i<one&&!k_stop(e);i++){
        k_try(e,"ax",i,0,1);
        for(int j=0;j<4;j++)pair6(e,i,j);
    }
    int two=e->n;
    if(nonneg){
        for(int i=promoted;i<two&&!k_stop(e);i++){
            for(int j=4;j<one&&j<14&&!k_stop(e);j++){
                magnitude(e,'-',i,j);
            }
        }
    }
    for(int i=4;i<one&&!k_stop(e);i++)for(int j=4;j<=i;j++)pair6(e,i,j);
    int base=e->n;
    for(int i=one;i<two&&!k_stop(e);i++)k_try(e,"ax",i,0,1);
    if(nonneg){
        for(int r=0;r<2&&!k_stop(e);r++){
            int matches=0; e->tries++;
            for(int j=0;j<12;j++)matches+=llabs(e->terms[r].v[j])==e->goal.v[j];
            if(matches>=4)for(int t=two;t<base&&!k_stop(e);t++){
                magnitude(e,'m',t,r);magnitude(e,'n',t,r);
            }
        }
    }
    joins(e,e->n);
    for(int i=0;i<2&&!k_stop(e);i++){
        int old=e->n;
        k_try(e,"-0ax",i,0,1);
        if(e->n>old)for(int j=0;j<2;j++)pair6(e,old,j);
    }
    for(int i=one;i<two&&!k_stop(e)&&e->tries<10700;i++){
        for(int j=0;j<4;j++)pair6(e,i,j);
    }
    for(int i=two;i<base&&!k_stop(e);i++)k_try(e,"ax",i,0,1);
    joins(e,e->n);
    for(int i=one;i<two&&!k_stop(e);i++)
        for(int j=4;j<one&&!k_stop(e);j++){
            int before=e->n;pair6(e,i,j);
            for(int p=before;p<e->n&&!k_stop(e);p++)k_demand(e,p);
        }
}
