#ifndef GOODBOY_LIBRARY_H
#define GOODBOY_LIBRARY_H

// Allocate a buffer with an initial byte capacity, including the terminator.
Buf buf_capacity(size_t cap);
// Generate high bytes of the LCG x = x * multiplier + increment, modulo 2^32.
B *lcg_bytes(U *state, size_t n, U multiplier, U increment);

// Unsigned arbitrary-precision decimal arithmetic. The returned digits have
// request lifetime, as do the source and result limbs.
typedef struct { U *d; U n; } Big;
Big big_product(const U *factors, U n);
Big big_inc(Big a);
Big big_mul(Big a, Big b);
char *big_decimal(Big a);

// RFC 6234 SHA-256. Input and output may alias.
void sha256(const void *data, size_t n, B out[32]);

// Byte regular expressions. Non-overlapping, earliest-ending matches.
typedef struct RegExp RegExp;
RegExp *re_compile(const char *expression);
U re_find_end(const RegExp *pattern, const char *str, U n, U start);

// Schema-directed JSON streaming reader. String lengths count UTF-8 bytes.
typedef struct { const char *p; } Json;
void json_quote(Buf *out, const char *s);
void jexpect(Json *in, const char *literal);
bool jtake(Json *in, char punctuation);
U juint(Json *in);
bool jbool(Json *in);
U jstring_len(Json *in);

#endif
