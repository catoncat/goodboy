typedef struct { int unused; } Memory;
static void query(const Memory *m,KSearch *e) {
    (void)m;
    KBook b={0};
    k_search(e,&b);
}
static void update(Memory *m,const char *term,int pass,const int64_t *x,const int64_t *y,const int64_t *z) {
    (void)m;(void)term;(void)pass;(void)x;(void)y;(void)z;
}
