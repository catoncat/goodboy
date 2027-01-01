// Compare every starting offset against the original single-byte transitions.
#include "library.c"

static U reference(const RegExp *p, const char *s, U n, U start) {
    U state = 0;
    for (U i = start; i < n; ++i) {
        state = p->step[state][(B)s[i]];
        if (state == 255) return i + 1;
    }
    return 0;
}

static U count;
static void compare(const RegExp *p, const char *s, U n, U at) {
    U actual = re_find_end(p,s,n,at), expected = reference(p,s,n,at);
    if (actual != expected) {
        fprintf(stderr, "match at %u of %u returned %u, expected %u\n",
                at,n,actual,expected);
        exit(1);
    }
    ++count;
}

int main(void) {
    const char *patterns[] = {
        "x", ".", "[^a-z]+", "([abc]+z|z+x|yy)", "a?b+c*", "(x|xy)z",
        "a.*bc", "[0-9]+([a-z]|[xy])*:", "[a-z]+[0-9]+@[a-z]+\\.(com|org|net)",
        "abcdefghijklmno", "abcdefghijklmnop", "abcdefghijklmnopqrstuvwx"
    };
    U seed = 7139039u;
    for (size_t j = 0; j < sizeof patterns / sizeof *patterns; ++j) {
        const RegExp *p = re_compile(patterns[j]);
        if ((p->pair != NULL) != (j < 10)) return 1;
        compare(p, "", 0, UINT32_MAX);
        for (U a = 0; a < 256; ++a) {
            for (U b = 0; b < 256; ++b) {
                char s[2] = {(char)a, (char)b};
                compare(p,s,2,0);
            }
        }
        const char prefix[] = "xxyz1@abc.com bbbb: abcdefghijklmnopqrstuvwx yyaabc";
        for (U n = 0; n <= 200; ++n) {
            char s[200];
            for (U i = 0; i < n; ++i) {
                seed = seed * 1664525u + 1013904223u;
                s[i] = i < sizeof prefix-1 ? prefix[i] : (char)(seed >> 24);
            }
            for (U at = 0; at <= n+1; ++at) compare(p,s,n,at);
        }
        rc_reset();
    }
    printf("Regex: %u single-byte and paired DFA comparisons passed\n",count);
}
