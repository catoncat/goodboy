// Learn *which intermediate results to combine*. A policy is a newly
// synthesized program over an operand column x and the observed goal y.
// Its row sum orders the operand agenda, never supplies a return value.
enum { KD_TASKS=96, KD_DECOYS=8, KD_ROUNDS=144, KD_ELITE=10, KD_TAKE=14 };
typedef struct { char term[KLEN]; int64_t goal[KEX],left[KEX],right[KEX],bad[KD_DECOYS][KEX]; } KDTrace;
typedef struct { int loss;char body[KLEN]; } KDPolicy;
static uint32_t kd_seed=300197;
static unsigned kd_draw(unsigned n) {
    kd_seed=kd_seed*1664525u+1013904223u;
    return (unsigned)(((uint64_t)n*kd_seed)>>32);
}
static int64_t kd_score(const char *body,const int64_t *v,const int64_t *goal) {
    int ok=1;int64_t sum=0;
    for(int j=0;j<KEX;j++) {
        int64_t z=k_eval(body,v[j],goal[j],&ok);
        if(!ok || __builtin_add_overflow(sum,z,&sum))return INT64_MAX;
    }
    return sum;
}
static int kd_loss(const char *body,KDTrace *t,int count,char op) {
    int bad=0;
    for(int i=0;i<count;i++)if(t[i].term[0]==op) {
        int64_t l=kd_score(body,t[i].left,t[i].goal),r=kd_score(body,t[i].right,t[i].goal);
        for(int j=0;j<KD_DECOYS;j++) {
            int64_t q=kd_score(body,t[i].bad[j],t[i].goal);
            bad+=(q<l)*2+(q==l)+(q<r)*2+(q==r);
        }
    }
    return 8*bad+(int)strlen(body);
}
static void kd_push(KDPolicy *p,int *n,const char *s,int loss) {
    for(int i=0;i<*n;i++)if(!strcmp(p[i].body,s))return;
    int pos=0;
    while(pos<*n && p[pos].loss<=loss)++pos;
    if(pos>=KD_ELITE)return;
    if(*n<KD_ELITE)(*n)++;
    for(int j=*n-1;j>pos;j--)p[j]=p[j-1];
    p[pos].loss=loss;strcpy(p[pos].body,s);
}
static int kd_dream(void) {
    clock_t begin=clock();
    KDTrace *t=calloc(KD_TASKS,sizeof *t);if(!t)ob_fail("out of memory");
    int n=0;int64_t x[KD_TASKS][KEX],y[KD_TASKS][KEX];
    while(n<KD_TASKS && scanf("%95s",t[n].term)==1) {
        k_valid(t[n].term);
        const char *s=t[n].term;
        for(int j=0;j<KEX;j++) {
            int ok=1;
            if(scanf("%" SCNd64 "%" SCNd64 "%" SCNd64,x[n]+j,y[n]+j,t[n].goal+j)!=3 ||
               k_eval(s,x[n][j],y[n][j],&ok)!=t[n].goal[j] || !ok)
                ob_fail("bad replay trace");
            if(k_arity(*s)==2) {
                char a[KLEN]={0};int k=k_span(s+1);memcpy(a,s+1,k);
                t[n].left[j]=k_eval(a,x[n][j],y[n][j],&ok);
                t[n].right[j]=k_eval(s+1+k,x[n][j],y[n][j],&ok);
            }
        }
        n++;
    }
    // Form counterfactual operands by cutting other solved trees. Retain
    // failures only. An interchangeable column is not a negative example.
    for(int i=0;i<n;i++)if(k_arity(*t[i].term)==2) {
        for(int b=0;b<KD_DECOYS;b++) {
            for(int retry=0;retry<64;retry++) {
                const char *s=t[kd_draw((unsigned)n)].term;
                s+=kd_draw((unsigned)strlen(s));
                char a[KLEN]={0};memcpy(a,s,k_span(s));
                int ok=1,failL=0,failR=0;
                for(int j=0;j<KEX;j++) {
                    int64_t v=k_eval(a,x[i][j],y[i][j],&ok);
                    t[i].bad[b][j]=v;
                    failL|=k_op(t[i].term[0],v,t[i].right[j],&ok)!=t[i].goal[j];
                    failR|=k_op(t[i].term[0],t[i].left[j],v,&ok)!=t[i].goal[j];
                }
                if(ok && failL && failR)break;
                if(retry==63)memcpy(t[i].bad[b],t[i].left,sizeof t[i].left);
            }
        }
    }
    puts("GBP1");
    for(const char *op="*+-mn";*op;op++) {
        int count=0;
        for(int i=0;i<n;i++)count+=*t[i].term==*op;
        if(count<2)continue;
        KDPolicy p[KD_ELITE]={0}; int size=0;
        for(const char *s="xy01";*s;s++) {
            char atom[2]={*s,0}; kd_push(p,&size,atom,kd_loss(atom,t,n,*op));
        }
        int first=p[0].loss;
        for(int r=0;r<KD_ROUNDS;r++) {
            // Mutate a subtree of a successful ranking program or make
            // two independently surviving programs children of a new one.
            const char *a=p[kd_draw(size)].body,*d=p[kd_draw(size)].body;
            char s[KLEN]={0};
            if(r%4==3) {
                int start=kd_draw((unsigned)strlen(a)),end=start+k_span(a+start);
                if(start+strlen(d)+strlen(a+end)>23)continue;
                memcpy(s,a,start);strcat(s,d);strcat(s,a+end);
            } else {
                char op2="+-*mna"[kd_draw(6)];
                if(strlen(a)+strlen(d)>22)continue;
                s[0]=op2;strcpy(s+1,a);if(op2!='a')strcat(s,d);
            }
            if(!strchr(s,'x'))continue;
            kd_push(p,&size,s,kd_loss(s,t,n,*op));
        }
        fprintf(stderr,"rank %c traces=%d primitive=%d learned=%d program=%s\n",*op,count,first,p[0].loss,p[0].body);
        if(p[0].loss<first && strchr(p[0].body,'y'))printf("%c %s\n",*op,p[0].body);
    }
    fprintf(stderr,"traces=%d cpu_us=%lld\n",n,(long long)((clock()-begin)*1000000.0/CLOCKS_PER_SEC));
    free(t);
    return fflush(stdout)!=0;
}
