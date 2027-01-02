// An experience is an operand that was useful in a verified derivation.
enum { CAP=480, WORDS=256 };
typedef struct { char s[KLEN]; int hits; } Piece;
typedef struct { int n; Piece p[CAP]; } Memory;
static int scorep(const Piece *p) {
    int n=(int)strlen(p->s); return 100*p->hits-2*n;
}
static void remember(Memory *m,const char *s,int n) {
    if(n<2||n>=KLEN)return;
    char b[KLEN];memcpy(b,s,n);b[n]=0;
    for(int i=0;i<n;i++)if(b[i]=='x'||b[i]=='y'){
        if(b[i]=='y')for(int j=i;j<n;j++)b[j]=b[j]=='x'?'y':b[j]=='y'?'x':b[j];
        break;
    }
    int i=0;while(i<m->n&&strcmp(b,m->p[i].s))i++;
    if(i==m->n){
        if(i==CAP)return;
        m->n++;strcpy(m->p[i].s,b);
    }
    m->p[i].hits++;
    while(i&&scorep(m->p+i)>scorep(m->p+i-1)){
        Piece r=m->p[i];m->p[i]=m->p[i-1];m->p[--i]=r;
    }
}
static void update(Memory *m,const char *term,int pass,const int64_t *x,const int64_t *y,const int64_t *z) {
    (void)x;(void)y;(void)z;
    if(pass)for(int i=0;term[i];i++)remember(m,term+i,k_span(term+i));
}
typedef struct {
    uint64_t covers[2][12][WORDS];
    int ids[2][16000], count[2];
    int head[1024], next[16001],pivot,nonneg;
} Index;
static void inspect_col(KSearch *e,Index *a,int i) {
    if(k_stop(e))return;
    k_demand(e,i);
    if(k_stop(e))return;
    int eq=0,lt=0,gt=0;
    const int64_t *v=e->terms[i].v,*z=e->goal.v;
    ++e->tries;
    for(int j=0;j<12;j++){
        eq|=(z[j]==v[j])<<j;lt|=v[j]<z[j];gt|=v[j]>z[j];
    }
    if(eq&&!(lt&&gt)&&!k_stop(e)){
        int d=gt,n=a->count[d];
        if(n){
            ++e->tries;
            for(int u=0;u*64<n;u++){
                uint64_t bits=~(uint64_t)0;
                for(int mask=4095^eq;mask&&bits;mask&=mask-1)
                    bits&=a->covers[d][__builtin_ctz(mask)][u];
                if(bits){
                    k_try(e,d?"nxy":"mxy",i,a->ids[d][64*u+__builtin_ctzll(bits)],0);
                    break;
                }
            }
        }
        a->ids[d][n]=i;a->count[d]++;
        for(int mask=eq;mask;mask&=mask-1)
            a->covers[d][__builtin_ctz(mask)][n/64]|=UINT64_C(1)<<(n%64);
    }
    if(k_stop(e))return;
    ++e->tries;
    for(int j=0;j<12;j++)if(v[j]?(v[j]!=-1&&z[j]%v[j]):z[j]!=0)return;
    // Exact factor join. A nonzero target fixes the magnitude of the partner
    // at the pivot. The other eleven rows, zeros included, are checked by k_try.
    if(k_stop(e))return;
    int r=a->pivot;
    uint64_t mag=v[r]<0?0-(uint64_t)v[r]:(uint64_t)v[r];
    if(!mag)return;
    int b=(int)(mag%1024);
    a->next[i+1]=a->head[b];a->head[b]=i+1;
    int64_t q=z[r]/v[r];
    b=(int)((q<0?-q:q)%1024); e->tries++;
    for(int h=a->head[b];h&&!k_stop(e);h=a->next[h]){
        int64_t u=e->terms[h-1].v[r];
        if(u==q)k_try(e,"*xy",i,h-1,0);
        if(a->nonneg&&u==-q)k_try(e,"a*xy",i,h-1,0);
    }
}
static void sync_bank(KSearch *e,Index *a,int *p) {
    while(*p<e->n&&!k_stop(e))inspect_col(e,a,(*p)++);
}
static void pairs(KSearch *e,int i,int lo,int hi) {
    const char *ops[]={"+xy","-xy","-yx","*xy","mxy","nxy"};
    if(lo==0)k_try(e,"ax",i,0,1);
    for(int j=lo;j<=hi&&!k_stop(e);j++)for(int k=0;k<6;k++){
        if((j==2&&k<=3&&k!=2)||(j==3&&k==3)||(j==i&&k!=0&&k!=3))continue;
        k_try(e,ops[k],i,j,1);
    }
}
static void query(const Memory *m,KSearch *e) {
    Index a={0}; int p=0; a.nonneg=1;
    for(int j=0;j<12;j++){
        if(e->goal.v[j]<0)a.nonneg=0;
        if(llabs(e->goal.v[j])>llabs(e->goal.v[a.pivot]))a.pivot=j;
    }
    for(int i=0;i<4;i++){
        KTerm t=e->terms[i];e->tries++;
        int h=k_find(e,&t);if(h<0)e->slots[-1-h]=i+1;
        e->n=i+1;
        if(!memcmp(t.v,e->goal.v,sizeof t.v)){e->solution=t;e->done=1;return;}
    }
    for(int i=0;i<2;i++)k_try(e,"-0x",i,0,1);
    for(int i=0;i<4&&!k_stop(e);i++)pairs(e,i,0,i);
    int base=e->n;

    for(int j=0;j<m->n&&!k_stop(e);j++) {
        const char *s=m->p[j].s;
        if(strlen(s)<=3 || (strlen(s)>9 && m->p[j].hits==1))continue;
        k_try(e,s,0,1,1);k_try(e,s,1,0,1);
    }
    int library=e->n;
    if(a.nonneg)for(int i=base;i<library&&!k_stop(e);i++)k_try(e,"ax",i,0,0);
    sync_bank(e,&a,&p);
    for(int i=4;i<base&&!k_stop(e);i++)pairs(e,i,0,3);
    int simple=e->n;
    if(a.nonneg)for(int i=library;i<simple&&!k_stop(e);i++)k_try(e,"ax",i,0,0);
    sync_bank(e,&a,&p);
    // Compose under a sign-invariant observation.
    if(a.nonneg)for(int i=base;i<library&&i<base+20&&!k_stop(e);i++){
        for(int j=0;j<base&&!k_stop(e);j++){
            k_try(e,"a+xy",i,j,0);k_try(e,"a-xy",i,j,0);
        }
    }
    for(int i=4;i<base&&!k_stop(e);i++)pairs(e,i,4,i);
    // A sign-hidden selector must copy one branch in magnitude on at least
    // half the rows. Only try the two selector orientations at such pivots.
    if(a.nonneg){
        int limit=e->n;
        for(int i=0;i<simple&&!k_stop(e);i++){
            e->tries++; int matches=0;
            for(int j=0;j<12;j++){
                int64_t v=e->terms[i].v[j],z=e->goal.v[j];
                matches+=v==z||v==-z;
            }
            if(matches<6||matches==12)continue;
            for(int j=0;j<limit&&!k_stop(e);j++){
                k_try(e,"anxy",i,j,0); k_try(e,"amxy",i,j,0);
            }
            break;
        }
    }
    sync_bank(e,&a,&p);
    // Transfer operator contexts before expanding larger pairs.
    for(int j=0;j<m->n&&!k_stop(e);j++){
        const char *s=m->p[j].s;
        if(strlen(s)<4||strlen(s)>7)continue;
        for(int i=4;i<base&&!k_stop(e);i++){
            for(int k=0;k<2;k++){k_try(e,s,i,k,1);k_try(e,s,k,i,1);}
        }
        sync_bank(e,&a,&p);
        if(e->tries>11700)break;
    }
    for(int i=library;i<simple&&!k_stop(e);i++){
        pairs(e,i,0,3);
        if(e->n-p>80)sync_bank(e,&a,&p);
    }
    sync_bank(e,&a,&p);
    for(int i=library;i<e->n&&!k_stop(e);i++){
        pairs(e,i,4,base-1);
        sync_bank(e,&a,&p);
    }
}
