// Reproduce the native curriculum logic within the same one-bit interface.
#ifndef LEGACY
#define LEGACY K_GROW
#endif
typedef struct { int epoch,count; KRule rules[400]; } Memory;
static void restore(KBook *b,const Memory *m) {
    b->epoch=m->epoch;b->count=m->count;
    memcpy(b->rules,m->rules,sizeof m->rules);
}
static void query(const Memory *m,KSearch *e) {
    KBook b={0};restore(&b,m);k_select(&b,LEGACY);e->mode=LEGACY;
    k_search(e,&b);
}
static void update(Memory *m,const char *term,int pass,const int64_t *x,const int64_t *y,const int64_t *z) {
    (void)x;(void)y;(void)z;
    if(!pass)return;
    KBook b={0};restore(&b,m);++b.epoch;
    if(LEGACY==K_WHOLE||LEGACY==K_CACHE)k_credit(&b,term);
    else for(const char *s=term;*s;s++) {
        int n=k_span(s);
        if(n<3||n>23)continue;
        k_cut(&b,s,n,0,0);
        for(int a=1;a<n;a++){
            k_cut(&b,s,n,a,0);
            for(int d=a+k_span(s+a);d<n;d++)k_cut(&b,s,n,a,d);
        }
    }
    k_select(&b,LEGACY);
    if(b.count>400)ob_fail("legacy snapshot limit");
    m->epoch=b.epoch;m->count=b.count;
    memcpy(m->rules,b.rules,sizeof m->rules);
}
