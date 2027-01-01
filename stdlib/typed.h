#ifndef GOODBOY_TYPED_H
#define GOODBOY_TYPED_H
typedef Buf *GbBuffer;

static inline void gb_require(bool ok,const char *error) { if (!ok) fail(error); }
static inline U gb_size(GbStr text) {
    if (text.len>UINT32_MAX) fail("string too long");
    return (U)text.len;
}
static inline U gb_at(GbStr text,U index) {
    if (index>=gb_size(text)) fail("byte index out of bounds");
    return (B)text.data[index];
}
static inline U gb_fuint(double x) {
    if (!(x>=0.0 && x<4294967296.0)) fail("f64 outside u32 range");
    return (U)x;
}
static inline int64_t gb_fint(double x) {
    if (!(x>=-9223372036854775808.0 && x<9223372036854775808.0)) fail("f64 outside int range");
    return (int64_t)x;
}
static inline void gb_append_byte(GbBuffer b,U x) {
    if (!b) fail("invalid buffer");
    if (x>255) fail("invalid byte");
    if ((size_t)b->n+1<b->cap) {
        b->s[b->n++]=(char)x; b->s[b->n]=0;
    } else put(b,(char)x);
}
static inline GbStr gb_contents(GbBuffer b) {
    if (!b) fail("invalid buffer");
    return (GbStr){b->s?b->s:"",b->n};
}
static inline U gb_fnv1a(GbStr s) { return fnv(s.data,gb_size(s)); }
GbStr gb_chr(U x);
GbBuffer gb_buffer(U n);
static inline void gb_append_text(GbBuffer b,GbStr s) {
    if (!b) fail("invalid buffer");
    U n=gb_size(s);
    if (n<b->cap-b->n) {
        // An alias can only be a prefix or slice of bytes already written.
        // In particular, contents(b) ends where the append starts.
        if (n) memcpy(b->s+b->n,s.data,n);
        b->n+=n;
        b->s[b->n]=0;
    } else append(b,s.data,n);
}
void gb_append_number(GbBuffer b,U n);
void gb_panic(GbStr s);
GbStr gb_show_float(F f);
char *gb_as_cstr(GbStr s);
#endif
