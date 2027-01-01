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
#include "concept_queue.h"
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
static int k_cmd(int argc,char **argv) {
    int list=!strcmp(argv[1],"--vocabulary");
    if(argc!=(list?4:5))ob_fail("expected mode, library and optional output or expression");
    clock_t start=clock();
    int mode=k_mode(argv[2]);
    if(!strcmp(argv[1],"--absorb"))return k_absorb(mode,argv[3],argv[4]);
    KBook b={0};k_load(&b,argv[3],mode);
    const char *drop=getenv("GOODBOY_OMIT");
    if(drop)for(int i=0;i<b.active;i++)if(!strcmp(drop,b.rules[i].body)) {
        memmove(b.rules+i,b.rules+i+1,(size_t)(b.active-i-1)*sizeof *b.rules);
        b.active--;break;
    }
    if(list){k_emit(stdout,&b,NULL);return fflush(stdout)!=0;}
    KSearch *e=calloc(1,sizeof *e);if(!e)ob_fail("out of memory");
    e->mode=mode;e->budget=KLIMIT;
    const char *budget=getenv("GOODBOY_BUDGET");
    if(budget) {
        char *tail;long limit=strtol(budget,&tail,10);
        if(*tail || limit<4 || limit>KBOUND)ob_fail("invalid budget");
        e->budget=(int)limit;
    }
    for(int j=0;j<4;j++)e->terms[j].expr[0]="xy01"[j];
    for(int i=0;i<KEX;i++) {
        if(scanf("%" SCNd64 "%" SCNd64 "%" SCNd64,e->terms[0].v+i,e->terms[1].v+i,e->goal.v+i)!=3)
            ob_fail("expected twelve (input, input, observation) triples");
        e->terms[3].v[i]=1;
    }
    k_search(e,&b);
    if(e->done) {
        FILE *f=fopen(argv[4],"wx");if(!f)ob_fail("expected fresh output file");
        if(mode==K_CACHE)b.active=0;
        k_emit(f,&b,e->solution.expr);
        if(ferror(f)||fclose(f))ob_fail("program write failed");
    }
    printf("%s %d %d %lld %d\n",e->done?e->solution.expr:"?",e->tries,e->n,
           (long long)((clock()-start)*1000000.0/CLOCKS_PER_SEC),mode==K_CACHE?b.count:b.active);
    free(e);
    return fflush(stdout)!=0;
}
