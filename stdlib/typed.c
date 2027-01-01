#include "checked_runtime.h"

GbStr gb_chr(U x) {
    if (x>255) fail("invalid byte");
    char *p=alloc(1);
    p[0]=(char)x;
    return (GbStr){p,1};
}
GbBuffer gb_buffer(U n) {
    GbBuffer b=alloc(sizeof *b);
    if (n==UINT32_MAX) fail("buffer overflow");
    b->cap=n+1; b->s=alloc(b->cap);
    return b;
}
void gb_append_number(GbBuffer b,U n) {
    if (!b) fail("invalid buffer");
    number(b,n);
}
char *gb_as_cstr(GbStr s) {
    U n=gb_size(s);
    if (n && memchr(s.data,0,n)) fail("embedded zero byte");
    char *p=alloc((size_t)n+1);
    if (n) memcpy(p,s.data,n);
    p[n]=0;
    return p;
}
void gb_panic(GbStr s) { fail(gb_as_cstr(s)); }
GbStr gb_show_float(F f) {
    char *p=alloc(32);
    int n=snprintf(p,32,"%.17g",f);
    if (n<0 || n>=32) fail("cannot format floating point value");
    return (GbStr){p,(size_t)n};
}
