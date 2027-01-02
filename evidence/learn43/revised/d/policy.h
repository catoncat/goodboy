// Learn a distribution on input coordinates from observed responses only.
// Fourth powers of Pearson correlations reward concentrated evidence.
enum { WORDS=256 };
typedef struct { int count, merit[32]; } Memory;
// Generic one-step coordinates in either variable order. Indexing is by
// operation and argument roles, independent of the solution text.
static int atom(const char *s) {
    if(!s[1])return 0;
    if(*s=='a')return 1;
    char x=s[1],y=s[2];
    int f=(x=='0'||y=='0')?0:(x=='1'||y=='1')?1:x==y?2:3;
    const char *ops="+-*mn";return 2+4*(int)(strchr(ops,*s)-ops)+f;
}
static void update(Memory *m,const char *term,int pass,const int64_t *x,const int64_t *y,const int64_t *z) {
    (void)term;(void)pass;
    // Compare centered alignments, treating either response sign alike.
    int best[32]={0};
    for(int a=0;a<2;a++)for(int b=0;b<2;b++)for(int k=0;k<6;k++){
        char s[]={"axy"};s[0]="a+-*mn"[k];s[1]="xy"[a];s[2]="xy01"[b];
        if(!k&&b)continue;
        double p=0,q=0,r=0,u=0,v=0;
        for(int j=0;j<12;j++){
            int ok=1;double f=k_op(*s,a?y[j]:x[j],b?y[j]:x[j],&ok),g=z[j];
            p+=f*g;q+=f*f;r+=g*g;u+=f;v+=g;
        }
        p=12*p-u*v;q=12*q-u*u;r=12*r-v*v;
        if(q<=0||r<=0)continue;
        int w=(int)(100*p*p/(q*r)+0.5),id=atom(s);
        if(w>best[id])best[id]=w;
    }
    m->count++;
    for(int i=0;i<32;i++)m->merit[i]+=best[i]*best[i];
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

    int order[96],n=0,priority[96];
    for(int i=4;i<base&&!k_stop(e);i++){
        int id=atom(e->terms[i].expr);e->tries++;
        int score=m->merit[id];
        int j=n++;while(j>0&&priority[j-1]<score){
            order[j]=order[j-1];priority[j]=priority[j-1];j--;
        }
        order[j]=i;priority[j]=score;
    }
    for(int i=4;i<base&&!k_stop(e);i++)pairs(e,i,0,3);
    int simple=e->n;
    if(a.nonneg)for(int i=base;i<simple&&!k_stop(e);i++)k_try(e,"ax",i,0,0);
    sync_bank(e,&a,&p);
    // Select a frontier of coordinates. Build deeper operands before
    // expanding the low-priority tail.
    int cut=n<14?n:14;
    for(int i=0;i<cut&&!k_stop(e);i++){
        for(int j=0;j<=i&&!k_stop(e);j++)pairs(e,order[i],order[j],order[j]);
    }
    int end=e->n;
    for(int i=base;i<end&&!k_stop(e);i++){
        k_try(e,"ax",i,0,1);
        k_try(e,"*xx",i,0,1);
        if(i<simple) {
            k_try(e,"a+x1",i,0,1);k_try(e,"a-x1",i,0,1);
        }
    }
    for(int j=0;j<n&&!k_stop(e);j++){
        int i=order[j];
        for(int r=0;r<2;r++){
            k_try(e,"*xa+y1",i,r,1);k_try(e,"*xa-y1",i,r,1);
        }
    }
    // Learned coordinates can license a second nonlinear transformation.
    for(int j=0;j<n&&!k_stop(e);j++){
        int i=order[j]; if(priority[j]<=500*m->count)continue;
        for(int k=0;k<n&&priority[k]>500*m->count;k++){
            int r=order[k];
            if(k>j)continue;
            k_try(e,"a++xy1",i,r,1);k_try(e,"a+-xy1",i,r,1);
            k_try(e,"a-+xy1",i,r,1);k_try(e,"a+-yx1",i,r,1);
        }
    }
    for(int i=0;i<simple&&!k_stop(e);i++)k_demand(e,i);
    int ext=e->n;
    for(int i=cut;i<n&&!k_stop(e);i++){
        for(int j=0;j<=i&&!k_stop(e);j++)pairs(e,order[i],order[j],order[j]);
    }
    for(int i=end;i<ext&&!k_stop(e);i++){
        if(e->terms[i].expr[0]=='a'&&strlen(e->terms[i].expr)<=7) {
            k_demand(e,i);
        }
    }
    for(int i=simple;i<end&&!k_stop(e);i++)if(e->terms[i].expr[0]=='m'||e->terms[i].expr[0]=='n')k_demand(e,i);
    for(int i=ext;i<e->n&&!k_stop(e);i++)inspect_col(e,&a,i);
    for(int i=simple;i<ext&&!k_stop(e);i++)inspect_col(e,&a,i);
}
