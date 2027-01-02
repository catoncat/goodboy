// An explicit, local library for the experimental inductive frontend.
// All terms are first-order pure expressions. Text on disk is data, never
// executable source. A verified term can donate parameterized fragments.
#include <time.h>
enum { KLEN=96, KMAX=3072, KACTIVE=24, KKEEP=112, KEX=12, KLIMIT=16000, KBOUND=48000 };
typedef struct { char body[KLEN]; int first, last, support, born; } KRule;
typedef struct { int count,epoch,active; KRule rules[KMAX]; } KBook;
enum { K_FIXED,K_CACHE,K_WHOLE,K_OPEN,K_GROW,K_PLAIN };
static int k_mode(const char *m) {
    static const char *const names[]={"fixed","cache","whole","open","grow","plain"};
    for(int i=0;i<6;i++)if(!strcmp(names[i],m))return i;
    ob_fail("unknown learning mode");
}
static int k_arity(char op) {
    if(!op)ob_fail("incomplete expression");
    if(strchr("xy01",op))return 0;
    if(op=='a')return 1;
    if(strchr("+-*mn",op))return 2;
    ob_fail("invalid operation");
}
static int k_span(const char *s) {
    int n=0;
    for(int left=1;left;left+=k_arity(s[n++])-1) {}
    return n;
}
static void k_valid(const char *s) {
    if(strlen(s)>=KLEN || s[k_span(s)])ob_fail("expected one expression");
}
static int64_t k_op(char op,int64_t a,int64_t b,int *ok) {
    int64_t r;
    switch(op) {
        case '+': if(!__builtin_add_overflow(a,b,&r))return r;break;
        case '-': if(!__builtin_sub_overflow(a,b,&r))return r;break;
        case '*': if(!__builtin_mul_overflow(a,b,&r))return r;break;
        case 'm':return a>b?a:b;
        case 'n':return a<b?a:b;
        case 'a':if(a!=INT64_MIN)return a<0?-a:a;break;
    }
    *ok=0;return 0;
}
static int64_t k_eval(const char *s,int64_t x,int64_t y,int *ok) {
    int64_t stack[KLEN];int n=0;
    for(int j=(int)strlen(s)-1;j>=0;j--) {
        char op=s[j];
        int arity=k_arity(op);
        if(!arity)stack[n++]=op=='x'?x:op=='y'?y:op-'0';
        else {
            int64_t a=stack[--n],b=arity==2?stack[--n]:0;
            stack[n++]=k_op(op,a,b,ok);
        }
    }
    return stack[0];
}
static int k_weight(const KRule *r) {
    int ops=0,holes=0;
    for(const char *s=r->body;*s;s++) {
        ops+=k_arity(*s)>0; holes+=*s=='x'||*s=='y';
    }
    return (r->support-1)*(ops+holes-(strchr(r->body,'y')?2:1));
}
static int k_compare(const void *a,const void *b) {
    const KRule *x=a,*y=b;
    int d=k_weight(y)-k_weight(x);
    if(d)return d;
    if(x->last!=y->last)return y->last-x->last;
    return strcmp(x->body,y->body);
}
static void k_select(KBook *b,int mode) {
    if(mode==K_FIXED){b->active=0;return;}
    if(mode==K_WHOLE || mode==K_CACHE){b->active=b->count;return;}
    qsort(b->rules,b->count,sizeof *b->rules,k_compare);
    if(mode!=K_OPEN && b->count>KKEEP)b->count=KKEEP;
    b->active=0;
    for(int j=0;j<b->count && (mode==K_OPEN || j<KACTIVE);j++) {
        if(b->rules[j].support<2)break;
        b->active++;
    }
}
static void k_load(KBook *b,const char *path,int mode) {
    FILE *f=fopen(path,"r");if(!f)ob_fail("expected a library file (empty is valid)");
    if(fgetc(f)!=EOF) {
        rewind(f);
        if(fscanf(f,"GBK1 %d %d",&b->epoch,&b->count)!=2 ||
           b->epoch<0 || b->epoch>1000000 || (unsigned)b->count>KMAX)ob_fail("invalid library");
        for(int i=0;i<b->count;i++) {
            KRule *r=b->rules+i;
            if(fscanf(f,"%d%d%d%d%95s",&r->first,&r->last,&r->support,&r->born,r->body)!=5 ||
               r->first<1 || r->first>r->last || r->last>b->epoch || r->support<1 ||
               r->support>r->last-r->first+1 || r->born<0 || r->born>r->last ||
               (r->support>1 && !r->born))ob_fail("invalid library record");
            k_valid(r->body);
        }
        char c;if(fscanf(f," %c",&c)==1)ob_fail("extra library record");
    }
    if(ferror(f)||fclose(f))ob_fail("library read failure");
    k_select(b,mode);
}
static void k_credit(KBook *b,const char *body) {
    int i=0;while(i<b->count && strcmp(body,b->rules[i].body))++i;
    if(i==b->count) {
        if(i>=KMAX)ob_fail("full library");
        b->count++;
        b->rules[i]=(KRule){.first=b->epoch};
        strcpy(b->rules[i].body,body);
    }
    KRule *r=&b->rules[i];
    if(r->last==b->epoch)return;
    r->last=b->epoch;
    if(++r->support==2)r->born=b->epoch;
}
// Cut at zero, one or two complete, potentially repeated subtrees. Replace
// equal arguments by the same hole, irrespective of their position. Reject
// any cut leaving more than two free inputs. The cut expressions can each
// contain both x and y. Thus the reusable body need never occur literally.
static void k_cut(KBook *b,const char *s,int n,int a,int d) {
    int start[2]={a,d},len[2]={a?k_span(s+a):0,d?k_span(s+d):0};
    int ids[4]={0},argc=0,w=0,ops=0,uses=0;
    char out[KLEN];
    for(int j=0;j<n;) {
        int id=-1,skip=1;
        for(int h=0;h<2;h++)if(len[h] && j+len[h]<=n && !memcmp(s+j,s+start[h],len[h])) {
            id=h;skip=len[h];break;
        }
        if(id<0 && (s[j]=='x'||s[j]=='y'))id=s[j]=='x'?2:3;
        if(id>=0) {
            if(!ids[id])ids[id]=++argc;
            if(argc>2)return;
            out[w++]=ids[id]==1?'x':'y';uses++;
        } else { out[w++]=s[j];ops+=k_arity(s[j])!=0; }
        j+=skip;
    }
    out[w]=0;
    if(!argc || !ops || (ops==1 && argc==uses && w==1+uses))return;
    k_credit(b,out);
}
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
// The only problem-specific data available at proposal time is 12 triples.
// Search memoizes value vectors, not labels or task numbers.
typedef struct { int64_t v[KEX]; char expr[KLEN]; } KTerm;
typedef struct {
    KTerm terms[KBOUND+1],goal,solution;
    int slots[65536],n,tries,budget,mode,done;
} KSearch;
static int k_find(KSearch *e,const KTerm *q) {
    uint64_t h=0;
    for(int i=0;i<KEX;i++)h=(h^(uint64_t)q->v[i])*UINT64_C(1099511628211);
    int p=(int)((h^(h>>32))&65535);
    while(e->slots[p]) {
        int j=e->slots[p]-1;
        if(!memcmp(e->terms[j].v,q->v,sizeof q->v))return j;
        p=(p+1)&65535;
    }
    return -1-p;
}
static int k_join(char *dst,const char *pattern,const char *a,const char *b) {
    size_t w=0;
    for(;*pattern;pattern++) {
        const char *src=*pattern=='x'?a:*pattern=='y'?b:NULL;
        size_t n=src?strlen(src):1;
        if(w+n>=KLEN)return 0;
        if(src)memcpy(dst+w,src,n);else dst[w]=*pattern;
        w+=n;
    }
    dst[w]=0;return 1;
}
static int k_stop(KSearch *e){return e->done || e->tries>=e->budget;}
static void k_insert(KSearch *e,KTerm *t,int retain) {
    if(!memcmp(t->v,e->goal.v,sizeof t->v)) {
        e->solution=*t;e->done=1;return;
    }
    if(!retain)return;
    int p=k_find(e,t);
    if(p>=0)return;
    e->terms[e->n]=*t;e->slots[-1-p]=++e->n;
}
static void k_try(KSearch *e,const char *body,int left,int right,int keep) {
    if(k_stop(e))return;
    e->tries++;
    KTerm *a=e->terms+left,*b=e->terms+right,t;
    if(!k_join(t.expr,body,a->expr,b->expr))return;
    int ok=1;
    for(int j=0;j<KEX;j++) {
        t.v[j]=k_eval(body,a->v[j],b->v[j],&ok);
        if(!ok)return;
    }
    k_insert(e,&t,keep);
}
// Goal-directed join. Ask which observed column could close this expression.
// Each lookup costs an attempt, even on a miss. Multiplication is handled by
// ordinary enumeration because the inverse can be set-valued at zero.
static void k_demand(KSearch *e,int a) {
    for(int op=0;op<3 && !k_stop(e);op++) {
        ++e->tries;
        KTerm t;int ok=1;
        for(int j=0;j<KEX;j++) {
            int64_t u=e->goal.v[j],v=e->terms[a].v[j];
            t.v[j]=op==0?k_op('-',u,v,&ok):op==1?k_op('-',v,u,&ok):k_op('+',v,u,&ok);
        }
        int k=ok?k_find(e,&t):-1;
        if(k>=0)k_try(e,op==0?"+xy":op==1?"-xy":"-yx",a,k,1);
    }
}
// One shared operator agenda for all guidance experiments. A ranked slot
// receives one unary column and the 12 target observations, never labels.
static double guide(char o,const int64_t*x,const int64_t*y){
 int s=0;
 for(int i=0;i<12;i++){
  int64_t a=x[i],b=y[i];
  if(o=='m'?a>b:o=='n'?a<b:o=='*'?(a?a!=-1&&b%a:b!=0):0)return -1;
  s+=a==b;
 }
 return s;
}

static double k_priority(const char *how,const char *policy,char op,const int64_t *x,const int64_t *y) {
    if(policy)return -(double)kd_score(policy,x,y);
    if(!strcmp(how,"fifo"))return 0;
    if(!strcmp(how,"short"))return guide(op,x,y);
    if(!strcmp(how,"cosine")) {
        double p=0,q=0;
        for(int i=0;i<KEX;i++){p+=(double)x[i]*y[i];q+=(double)x[i]*x[i];}
        return q?p*p/q:0;
    }
    if(!strcmp(how,"equal")) {
        int n=0;for(int i=0;i<KEX;i++)n+=x[i]==y[i];return n;
    }
    ob_fail("unknown guide");
}
static void k_agenda(KSearch *e,int end) {
    const char *how=getenv("GOODBOY_GUIDE"),*path=getenv("GOODBOY_POLICY");
    if((!how && !path)||k_stop(e))return;
    char policies[5][KLEN]={{0}};
    const char *ops="*+-mn";
    if(path) {
        FILE *f=fopen(path,"r");char line[128];
        if(!f || !fgets(line,sizeof line,f) || strcmp(line,"GBP1\n"))ob_fail("bad policy");
        while(fgets(line,sizeof line,f)) {
            char code,body[KLEN],tail;
            if(sscanf(line,"%c %95s %c",&code,body,&tail)!=2 || !strchr(ops,code))ob_fail("bad ranking code");
            k_valid(body);strcpy(policies[strchr(ops,code)-ops],body);
        }
        fclose(f);
    }
    double prior[10];
    int dc=how && (!strcmp(how,"dclog") || !strcmp(how,"dcmean"));
    if(dc) {
        const char *p=getenv("GOODBOY_PRIOR");if(!p)ob_fail("expected ten log probabilities");
        for(int j=0;j<10;j++) {
            char *tail;prior[j]=strtod(p,&tail);
            if(tail==p || !(prior[j]<=0 && prior[j]>=-10000))ob_fail("invalid log probability");
            p=tail;
        }
    }
    for(int k=0;k<5 && !k_stop(e);k++) {
        if(path && !policies[k][0])continue;
        double best[KD_TAKE];int idx[KD_TAKE],n=0;
        for(int i=0;i<end && !k_stop(e);i++) {
            e->tries++;
            double score=0;
            if(dc) {
                const char *alphabet="*+-mnaxy01",*s=e->terms[i].expr;
                for(int j=0;s[j];j++)score+=prior[strchr(alphabet,s[j])-alphabet];
                if(!strcmp(how,"dcmean"))score/=(double)strlen(s);
            } else score=k_priority(how,path?policies[k]:NULL,ops[k],e->terms[i].v,e->goal.v);
            int j=n;
            while(j>0 && score>best[j-1]) {
                if(j<KD_TAKE){best[j]=best[j-1];idx[j]=idx[j-1];}
                j--;
            }
            if(j<KD_TAKE){best[j]=score;idx[j]=i;if(n<KD_TAKE)++n;}
        }
        char body[4]={ops[k],'x','y',0};
        for(int i=0;i<n;i++)for(int j=0;j<=(ops[k]=='-'?n-1:i);j++)
            k_try(e,body,idx[i],idx[j],1);
    }
}

static void k_search(KSearch *e,KBook *b) {
    for(int i=0;i<4;i++) {
        KTerm t=e->terms[i];e->tries++;
        // Seed terms must retain their fixed input positions even if two
        // happen to agree on every example.
        int p=k_find(e,&t);
        if(p<0)e->slots[-1-p]=i+1;
        e->n=i+1;
        if(!memcmp(t.v,e->goal.v,sizeof t.v)){e->solution=t;e->done=1;return;}
    }
    int replay=e->mode==K_CACHE;
    for(int i=0;i<b->active && !k_stop(e);i++){
        const char *s=b->rules[i].body;
        k_try(e,s,0,1,!replay);
        if(!replay)k_try(e,s,1,0,1);
    }
    // Cost-one standard operations always get a turn. Seeding the library
    // before the next round permits combinations of two independent rules.
    const char *ops[]={"*xy","+xy","-xy","-yx","mxy","nxy"};
    for(int i=0;i<4;i++) {
        k_try(e,"ax",i,0,1);
        for(int j=0;j<=i;j++)for(int k=0;k<6;k++)k_try(e,ops[k],i,j,1);
    }
    int end=e->n;
    for(int i=4;i<end && !k_stop(e);i++) {
        k_try(e,"ax",i,0,1);
        for(int j=0;j<4;j++)for(int k=0;k<6;k++)k_try(e,ops[k],i,j,1);
    }
    int guided=0;
    if(!replay)for(int i=0;i<b->active && !k_stop(e);i++){
        const char *s=b->rules[i].body;
        if(!strchr(s,'y'))for(int a=4;a<end;a++)k_try(e,s,a,0,1);
    }
    for(int i=4;i<e->n && !k_stop(e);i++) {
        if(!guided && e->tries>=4200) { guided=1;k_agenda(e,e->n); }
        k_try(e,"ax",i,0,1);
        for(int j=0;j<=i && !k_stop(e);j++) {
            int n=e->n;
            for(int k=0;k<6;k++)k_try(e,ops[k],i,j,1);
            if(e->mode!=K_PLAIN)for(int t=n;t<e->n && !k_stop(e);t++)k_demand(e,t);
        }
        // Try both argument orders with new expressions. Limit the number
        // per round to avoid starving the base grammar as the library grows.
        if(!replay)for(int r=0;r<b->active && r<8 && !k_stop(e);r++) {
            
            const char *s=b->rules[r].body;
            if(!strchr(s,'y')) { if(i>=end)k_try(e,s,i,0,1);continue; }
            for(int j=0;j<2;j++) {
                k_try(e,s,i,j,1);k_try(e,s,j,i,1);
            }
        }
    }
}
