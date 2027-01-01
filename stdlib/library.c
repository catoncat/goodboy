#include "goodboy.h"
#include <limits.h>
#if defined(__ARM_FEATURE_SHA2)
#include <arm_neon.h>
#endif

Buf buf_capacity(size_t cap) {
    if (cap > UINT32_MAX) fail("buffer capacity overflow");
    return (Buf){alloc(cap),0,(U)cap};
}

B *lcg_bytes(U *state, size_t n, U multiplier, U increment) {
    B *out = alloc(n);
    size_t i = 0;
    U x = *state;
    if (n >= 8) {
        // Eight adjacent lanes. Apply eight generator transitions at once
        // to each lane while writing their high bytes in sequence order.
        U lane[8], mul = 1, addend = 0;
        for (U k = 0; k < 8; ++k) {
            lane[k] = x = x * multiplier + increment;
            mul *= multiplier;
            addend = addend * multiplier + increment;
        }
        while (n-i >= 8) {
            x = lane[7];
            for (U k = 0; k < 8; ++k) {
                out[i+k] = (B)(lane[k] >> 24);
                lane[k] = lane[k]*mul + addend;
            }
            i += 8;
        }
    }
    while (i < n) {
        x = x * multiplier + increment;
        out[i++] = (B)(x >> 24);
    }
    *state = x;
    return out;
}

// Little-endian base 10^8 limbs. Add four source rows at a time. The
// first and last three columns are triangular, the interior reads and
// writes each destination once for four products.
#define BASE 100000000u
static void add_rows(Z *restrict col, const U *a, U n, const U *b, U m) {
    U i=0;
    for (; n-i>=4; i+=4) {
        for (U r=0; r<4; ++r) {
            Z factor=a[i+r];
            for (U j=0; j<3-r; ++j) col[i+r+j]+=factor*b[j];
            for (U j=m-r; j<m; ++j) col[i+r+j]+=factor*b[j];
        }
        for (U j=3; j<m; ++j) {
            col[i+j] += (Z)a[i]   * b[j]   + (Z)a[i+1] * b[j-1]
                      + (Z)a[i+2] * b[j-2] + (Z)a[i+3] * b[j-3];
        }
    }
    for (; i<n; ++i)
        for (U j=0; j<m; ++j) col[i+j]+=(Z)a[i]*b[j];
}

// Multiply balanced blocks by Karatsuba before propagating carries.
// The larger argument has at most 1024 limbs. Rounding half up to four
// limbs permits at most five splits, so every operand of add_rows fits
// in a U, even after all the sums (32 * (BASE-1) < 2^32).
static void convolution(Z *restrict col, const U *a, U n, const U *b, U m) {
    if (n>m) { const U *p=a; a=b; b=p; U t=n; n=m; m=t; }
    U k=((m+7)/8)*4;
    if (n<48 || n<=m*2/3 || n+m<3*k) {
        memset(col,0,(n+m)*sizeof *col);
        add_rows(col,a,n,b,m);
        return;
    }
    // Both halves are nonempty. The shifted cross product needs 3*k
    // slots in col. Subproducts may wrap modulo 2^64, which preserves
    // the final columns since their exact bound is 1024 * (BASE-1)^2.
    U x[k], y[k];
    Z cross[2*k];
    U na=n-k, nb=m-k;
    for (U i=0; i<na; ++i) x[i]=a[i]+a[i+k];
    for (U i=na; i<k; ++i) x[i]=a[i];
    for (U i=0; i<nb; ++i) y[i]=b[i]+b[i+k];
    for (U i=nb; i<k; ++i) y[i]=b[i];
    convolution(col,a,k,b,k);
    convolution(col+2*k,a+k,na,b+k,nb);
    convolution(cross,x,k,y,k);
    for (U i=0; i<na+nb; ++i) cross[i]-=col[i+2*k];
    for (U i=0; i<2*k; ++i) cross[i]-=col[i];
    for (U i=0; i<2*k; ++i) col[i+k]+=cross[i];
}

static U mul_into(U *dest, const U *a, U n, const U *b, U m, Z *col) {
    if (n > m) return mul_into(dest,b,m,a,n,col);
    U count = n+m;
    if (m>1024) memset(col,0,sizeof *col * count);
    for (U start=0; start<n;) {
        U stop = n-start>1024 ? start+1024 : n;
        if (m<=1024) convolution(col,a,n,b,m);
        else add_rows(col+start,a+start,stop-start,b,m);
        Z carry = 0;
        for (U i=0; i<count; ++i) {
            Z v = col[i] + carry;
            carry = v/BASE;
            if (stop==n) dest[i]=(U)(v%BASE);
            else col[i]=v%BASE;
        }
        start=stop;
    }
    while (count>1 && !dest[count-1]) --count;
    return count;
}

static U product_into(U *out, U *scratch, Z *col, const U *f, U n) {
    if (n <= 8) {
        U used = 1;
        out[0] = 1;
        for (U i = 0; i < n; ++i) {
            Z carry = 0;
            for (U j = 0; j < used; ++j) {
                Z v = (Z)out[j] * f[i] + carry;
                out[j] = (U)(v % BASE);
                carry = v / BASE;
            }
            while (carry) {
                out[used++] = (U)(carry % BASE);
                carry /= BASE;
            }
        }
        while (used > 1 && !out[used-1]) --used;
        return used;
    }
    // Each u32 occupies at most two limbs. Alternate between equal-sized
    // buffers as levels of the product tree are reduced.
    U mid = n / 2, offset = mid * 2;
    U na = product_into(scratch, out, col, f, mid);
    U nb = product_into(scratch + offset, out + offset, col, f + mid, n-mid);
    return mul_into(out,scratch,na,scratch+offset,nb,col);
}

Big big_product(const U *factors, U n) {
    if (n > UINT32_MAX/2) fail("too many factors");
    size_t cap = n ? (size_t)n * 2 : 1;
    U *out = alloc(cap * sizeof *out);
    Z *work = malloc(cap * (sizeof(Z)+sizeof(U)));
    if (!work) fail("product allocation failed");
    U used = product_into(out,(U *)(work+cap),work,factors,n);
    free(work);
    return (Big){out,used};
}

Big big_inc(Big a) {
    U *out = alloc(((size_t)a.n+1)*sizeof *out);
    U carry = 1;
    for (U i = 0; i < a.n; ++i) {
        U v = a.d[i] + carry;
        carry = v == BASE;
        out[i] = carry ? 0 : v;
    }
    if (carry) out[a.n++] = 1;
    return (Big){out,a.n};
}

Big big_mul(Big a, Big b) {
    if (a.n > UINT32_MAX-b.n) fail("big integer too large");
    U cap = a.n+b.n;
    U *out = alloc((size_t)cap * sizeof *out);
    Z *col = malloc((size_t)cap*sizeof *col);
    if (!col) fail("multiplication allocation failed");
    U n = mul_into(out,a.d,a.n,b.d,b.n,col);
    free(col);
    return (Big){out,n};
}

char *big_decimal(Big a) {
    // Split each limb into two independent four-digit groups.
    static const char pairs[] =
        "0001020304050607080910111213141516171819"
        "2021222324252627282930313233343536373839"
        "4041424344454647484950515253545556575859"
        "6061626364656667686970717273747576777879"
        "8081828384858687888990919293949596979899";
    char *out = alloc((size_t)a.n*8+1), *p = out;
    for (U i = a.n; i--;) {
        U d=a.d[i], hi=d/10000, lo=d%10000;
        memcpy(p,pairs+2*(hi/100),2);
        memcpy(p+2,pairs+2*(hi%100),2);
        memcpy(p+4,pairs+2*(lo/100),2);
        memcpy(p+6,pairs+2*(lo%100),2);
        p+=8;
    }
    *p=0;
    while (out+1<p && *out=='0') ++out;
    return out;
}

// JSON lexical primitives for compact, known-schema readers. The caller
// consumes punctuation and field names, and chooses each expected value type.
void json_quote(Buf *out, const char *s) {
    static const char hex[] = "0123456789abcdef";
    put(out,'"');
    const char *begin = s;
    for (; *s; ++s) {
        B c = (B)*s;
        if (c >= 32 && c != '\\' && c != '"') continue;
        append(out,begin,(U)(s-begin));
        if (c < 32) {
            add(out,"\\u00");
            put(out,hex[c>>4]); put(out,hex[c&15]);
        } else {
            put(out,'\\'); put(out,*s);
        }
        begin = s+1;
    }
    append(out,begin,(U)(s-begin));
    put(out,'"');
}

static const char *space_json(const char *p) {
    while (*p == ' ' || *p == '\t' || *p == '\n' || *p == '\r') ++p;
    return p;
}

void jexpect(Json *in, const char *literal) {
    const char *p = space_json(in->p);
    size_t n = strlen(literal);
    if (strncmp(p,literal,n)) fail("unexpected JSON token");
    in->p = p+n;
}

bool jtake(Json *in, char punctuation) {
    in->p = space_json(in->p);
    if (!punctuation || *in->p != punctuation) return false;
    ++in->p;
    return true;
}

U juint(Json *in) {
    const char *p = space_json(in->p);
    U value = 0;
    if ((U)(*p-'0') > 9) fail("expected JSON unsigned integer");
    if (*p == '0') { in->p = p+1; return 0; }
    do {
        U digit = (U)(*p++ - '0');
        if (value > (UINT32_MAX-digit)/10) fail("JSON integer overflow");
        value = value*10+digit;
    } while ((U)(*p-'0') <= 9);
    in->p = p;
    return value;
}

bool jbool(Json *in) {
    bool yes = *space_json(in->p) == 't';
    jexpect(in,yes?"true":"false");
    return yes;
}

static U json_hex(const char **ptr) {
    U v = 0;
    for (int i=0; i<4; ++i) {
        U c = (B)*(*ptr)++;
        if (c-'0' <= 9) c -= '0';
        else if ((c|32u)-'a' <= 5) c = (c|32u)-'a'+10;
        else fail("bad JSON unicode escape");
        v = v*16 + c;
    }
    return v;
}

U jstring_len(Json *in) {
    const char *p = space_json(in->p);
    if (*p++ != '"') fail("expected JSON string");
    U n = 0;
    while (*p != '"') {
        B c = (B)*p++;
        if (c < 32) fail("invalid JSON string");
        if (c != '\\') { ++n; continue; }
        if (*p == 'u') {
            ++p;
            U code = json_hex(&p);
            if (code >= 0xd800 && code < 0xdc00) {
                if (p[0] != '\\' || p[1] != 'u') fail("missing low surrogate");
                p += 2;
                U low = json_hex(&p);
                if (low < 0xdc00 || low >= 0xe000) fail("invalid low surrogate");
                n += 4;
            } else if (code >= 0xdc00 && code < 0xe000) fail("unpaired low surrogate");
            else n += 1 + (code >= 128) + (code >= 2048);
        } else {
            if (!*p || !strchr("\"\\/bfnrt",*p)) fail("bad JSON escape");
            ++n;
            ++p;
        }
    }
    in->p = p+1;
    return n;
}

// Construct an unanchored byte DFA from the expression's position sets.
// Syntax: literals, escape, '.', [a-z], [^x], grouping, '|', '?', '*', '+'.
// Each leaf gets a bit. A state's bits say which leaves can consume the
// next byte. Restart at each byte until a non-empty match is found.
typedef struct {
    const B *p;
    unsigned leaves;
    Z mask[256], follow[64];
} ReParser;
typedef struct { Z first, last; bool nullable; } RePart;
struct RegExp {
    B step[255][256];
    B letters[256];
    B (*pair)[256];
};

static void connect(ReParser *r, Z from, Z to) {
    while (from) {
        unsigned i = (unsigned)__builtin_ctzll(from);
        r->follow[i] |= to;
        from &= from-1;
    }
}

static B re_char(ReParser *r) {
    if (*r->p == '\\') ++r->p;
    if (!*r->p) fail("missing literal in regular expression");
    return *r->p++;
}

static RePart re_alt(ReParser *r, U depth);

static RePart re_atom(ReParser *r, U depth) {
    if (*r->p == '(') {
        if (depth > 32) fail("regex nesting limit");
        ++r->p;
        if (r->p[0] == '?' && r->p[1] == ':') r->p += 2;
        RePart g = re_alt(r,depth+1);
        if (*r->p++ != ')') fail("unclosed regex group");
        return g;
    }
    if (r->leaves >= 63) fail("regular expression too long");
    Z bit = (Z)1 << r->leaves++;
    if (*r->p == '[') {
        ++r->p;
        bool invert = *r->p == '^';
        if (invert) ++r->p;
        if (*r->p == ']') fail("empty regex class");
        while (*r->p != ']') {
            U a = re_char(r), b = a;
            if (*r->p == '-' && r->p[1] != ']') {
                ++r->p;
                b = re_char(r);
                if (b < a) fail("invalid regex range");
            }
            for (; a <= b; ++a) r->mask[a] |= bit;
        }
        ++r->p;
        if (invert) for (U i=0; i<256; ++i) r->mask[i] ^= bit;
    } else if (*r->p == '.') {
        ++r->p;
        for (U i=0; i<256; ++i) r->mask[i] |= bit;
    } else {
        if (strchr("+?*",*r->p)) fail("quantifier has no operand");
        r->mask[re_char(r)] |= bit;
    }
    return (RePart){bit,bit,false};
}

static RePart re_seq(ReParser *r, U depth) {
    RePart a = {0,0,true};
    while (*r->p && *r->p != '|' && *r->p != ')') {
        RePart b = re_atom(r,depth);
        B op = *r->p;
        if (op == '*' || op == '+' || op == '?') {
            ++r->p;
            if (op != '?') connect(r,b.last,b.first);
            if (op != '+') b.nullable = true;
        }
        connect(r,a.last,b.first);
        if (a.nullable) a.first |= b.first;
        a.last = b.last | (b.nullable ? a.last : 0);
        a.nullable &= b.nullable;
    }
    return a;
}

static RePart re_alt(ReParser *r, U depth) {
    RePart a = re_seq(r,depth);
    while (*r->p == '|') {
        ++r->p;
        RePart b = re_seq(r,depth);
        a.first |= b.first;
        a.last |= b.last;
        a.nullable |= b.nullable;
    }
    return a;
}

RegExp *re_compile(const char *expression) {
    ReParser r = { .p = (const B *)expression };
    RePart root = re_alt(&r,0);
    if (*r.p || root.nullable) fail("expected a non-empty regular language without empty matches");
    Z end = (Z)1 << r.leaves, set[255] = {root.first};
    connect(&r,root.last,end);
    unsigned count = 1;
    RegExp *dfa = alloc(sizeof *dfa);
    for (unsigned s = 0; s < count; ++s) {
        for (unsigned c = 0; c < 256; ++c) {
            Z next = root.first, bits = set[s]&r.mask[c];
            while (bits) {
                next |= r.follow[__builtin_ctzll(bits)];
                bits &= bits-1;
            }
            if (next & end) { dfa->step[s][c] = 255; continue; }
            unsigned dest = 0;
            while (dest < count && set[dest] != next) ++dest;
            if (dest == count) {
                if (count == 255) fail("too many regex states");
                set[count++] = next;
            }
            dfa->step[s][c] = (B)dest;
        }
    }
    // Bytes with the same position masks always have the same transitions.
    // When their classes fit in a nibble, combine two DFA steps per lookup.
    // Keep 255 and 254 for accepting at the first and second byte respectively.
    if (count < 255) {
        unsigned reps[16], n = 0;
        for (unsigned c = 0; c < 256; ++c) {
            unsigned a = 0;
            while (a < n && r.mask[reps[a]] != r.mask[c]) ++a;
            if (a == 16) return dfa;
            if (a == n) reps[n++] = c;
            dfa->letters[c] = (B)a;
        }
        dfa->pair = alloc(count * sizeof *dfa->pair);
        for (unsigned s = 0; s < count; ++s)
            for (unsigned a = 0; a < n; ++a) {
                B t = dfa->step[s][reps[a]];
                for (unsigned b = 0; b < n; ++b) {
                    B u = t == 255 ? 255 : dfa->step[t][reps[b]];
                    dfa->pair[s][a*16 + b] = t == 255 ? 255 : u == 255 ? 254 : u;
                }
            }
    }
    return dfa;
}

U re_find_end(const RegExp *pattern, const char *str, U n, U start) {
    U state = 0, i = start;
    if (pattern->pair && i < n) {
        for (; n-i >= 2; i += 2) {
            U a = pattern->letters[(B)str[i]], b = pattern->letters[(B)str[i+1]];
            state = pattern->pair[state][a*16+b];
            if (state >= 254) return i+(256-state);
        }
    }
    for (; i < n; ++i) {
        state = pattern->step[state][(B)str[i]];
        if (state == 255) return i+1;
    }
    return 0;
}

// SHA-256, FIPS 180-4. Process a whole block before touching any output,
// so one digest can be fed back to the caller's same buffer.
static const U sha_k[64] = {
    0x428a2f98,0x71374491,0xb5c0fbcf,0xe9b5dba5,0x3956c25b,0x59f111f1,0x923f82a4,0xab1c5ed5,
    0xd807aa98,0x12835b01,0x243185be,0x550c7dc3,0x72be5d74,0x80deb1fe,0x9bdc06a7,0xc19bf174,
    0xe49b69c1,0xefbe4786,0x0fc19dc6,0x240ca1cc,0x2de92c6f,0x4a7484aa,0x5cb0a9dc,0x76f988da,
    0x983e5152,0xa831c66d,0xb00327c8,0xbf597fc7,0xc6e00bf3,0xd5a79147,0x06ca6351,0x14292967,
    0x27b70a85,0x2e1b2138,0x4d2c6dfc,0x53380d13,0x650a7354,0x766a0abb,0x81c2c92e,0x92722c85,
    0xa2bfe8a1,0xa81a664b,0xc24b8b70,0xc76c51a3,0xd192e819,0xd6990624,0xf40e3585,0x106aa070,
    0x19a4c116,0x1e376c08,0x2748774c,0x34b0bcb5,0x391c0cb3,0x4ed8aa4a,0x5b9cca4f,0x682e6ff3,
    0x748f82ee,0x78a5636f,0x84c87814,0x8cc70208,0x90befffa,0xa4506ceb,0xbef9a3f7,0xc67178f2
};

#if defined(__ARM_FEATURE_SHA2) && !defined(__ARM_BIG_ENDIAN)
static void sha_block(U *h, const B *p) {
    uint32x4_t a = vld1q_u32(h), b = vld1q_u32(h+4), old_a = a, old_b = b;
    uint32x4_t w[4];
    for (int i=0; i<4; ++i)
        w[i] = vreinterpretq_u32_u8(vrev32q_u8(vld1q_u8(p+16*i)));
    for (int i=0; i<16; ++i) {
        uint32x4_t s = vaddq_u32(w[i&3],vld1q_u32(sha_k+4*i)), prev = a;
        a = vsha256hq_u32(a,b,s);
        b = vsha256h2q_u32(b,prev,s);
        if (i < 12) {
            uint32x4_t t = vsha256su0q_u32(w[i&3],w[(i+1)&3]);
            w[i&3] = vsha256su1q_u32(t,w[(i+2)&3],w[(i+3)&3]);
        }
    }
    vst1q_u32(h,vaddq_u32(a,old_a));
    vst1q_u32(h+4,vaddq_u32(b,old_b));
}
#else
static U sha_ror(U x, unsigned n) { return x>>n | x<<(32-n); }
static void sha_block(U *s, const B *p) {
    U w[64];
    for (int i=0; i<16; ++i, p+=4) w[i]=(U)p[0]<<24|(U)p[1]<<16|(U)p[2]<<8|p[3];
    for (int i=16; i<64; ++i) {
        U x=w[i-15], y=w[i-2];
        w[i]=w[i-16]+(sha_ror(x,7)^sha_ror(x,18)^(x>>3))
            +w[i-7]+(sha_ror(y,17)^sha_ror(y,19)^(y>>10));
    }
    U a=s[0], b=s[1], c=s[2], d=s[3], e=s[4], f=s[5], g=s[6], h=s[7];
    for (int i=0; i<64; ++i) {
        U t=h+(sha_ror(e,6)^sha_ror(e,11)^sha_ror(e,25))+((e&f)^(~e&g))+sha_k[i]+w[i];
        U u=(sha_ror(a,2)^sha_ror(a,13)^sha_ror(a,22))+((a&b)^(a&c)^(b&c));
        h=g; g=f; f=e; e=d+t; d=c; c=b; b=a; a=t+u;
    }
    s[0]+=a; s[1]+=b; s[2]+=c; s[3]+=d; s[4]+=e; s[5]+=f; s[6]+=g; s[7]+=h;
}
#endif

void sha256(const void *data, size_t n, B out[32]) {
    U state[] = {0x6a09e667,0xbb67ae85,0x3c6ef372,0xa54ff53a,
                 0x510e527f,0x9b05688c,0x1f83d9ab,0x5be0cd19};
    const B *p = data;
    Z bits = (Z)n*8;
    while (n >= 64) { sha_block(state,p); n -= 64; p += 64; }
    B tail[128] = {0};
    if (n) memcpy(tail,p,n);
    tail[n] = 0x80;
    U end = n < 56 ? 64 : 128;
    for (int i=0; i<8; ++i) tail[end-1-i] = (B)(bits >> (8*i));
    sha_block(state,tail);
    if (end == 128) sha_block(state,tail+64);
    for (U i=0; i<32; ++i) out[i]=(B)(state[i/4]>>(24-8*(i%4)));
}
