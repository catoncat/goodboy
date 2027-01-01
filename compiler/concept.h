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
static int k_absorb(int mode,const char *db,const char *expr) {
    if(mode!=K_WHOLE && mode!=K_OPEN && mode!=K_GROW)ob_fail("expected whole, open or grow");
    k_valid(expr);
    // Do not incorporate any candidate before checking its full certificate.
    for(int i=0;i<128;i++) {
        int64_t x,y,z;int ok=1;
        if(scanf("%" SCNd64 "%" SCNd64 "%" SCNd64,&x,&y,&z)!=3 ||
           k_eval(expr,x,y,&ok)!=z || !ok)ob_fail("counterexample or incomplete certificate");
    }
    KBook b={0};k_load(&b,db,mode); b.epoch++;
    if(mode==K_WHOLE)k_credit(&b,expr);
    else for(const char *s=expr;*s;s++) {
        int n=k_span(s);
        if(n<3 || n>23)continue;
        k_cut(&b,s,n,0,0);
        for(int a=1;a<n;a++) {
            k_cut(&b,s,n,a,0);
            for(int d=a+k_span(s+a);d<n;d++)k_cut(&b,s,n,a,d);
        }
    }
    k_select(&b,mode);
    printf("GBK1 %d %d\n",b.epoch,b.count);
    for(int i=0;i<b.count;i++) {
        KRule *r=&b.rules[i];
        printf("%d %d %d %d %s\n",r->first,r->last,r->support,r->born,r->body);
    }
    return fflush(stdout)!=0;
}
