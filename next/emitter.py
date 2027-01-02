"""Emit a standalone C11 evaluator for a certified branching fold."""

from fractions import Fraction
from math import lcm, prod


def emit(start, bank, rows, output, validate_only=False):
    """Write C to stdout, validating the entire program before emission.

    Up to 64 registers, with 63-bit initial magnitudes and 31-bit
    magnitudes for each row's common divisor and scaled coefficients.
    The executable returns 2 for an unknown token or a word over 4096
    letters, and 3 for inexact division or exhausted digit capacity.
    """
    n = len(bank)
    if n > 64:
        raise ValueError("at most 64 registers supported")
    for token, matrix in rows.items():
        if not (isinstance(token, str) and len(token) == 1
                and token.isascii() and token.isalpha()):
            raise ValueError("expected a single ASCII letter")
        if len(matrix) != n:
            raise ValueError("wrong matrix height")

    initial = []
    for poly in bank:
        value = sum(k * prod(start[x] for x in m) for m, k in poly.items())
        if not isinstance(value, (int, Fraction)) or int(value) != value:
            raise ValueError("expected an exact integer initial value")
        if abs(value) >= 2**63:
            raise ValueError("initial magnitude exceeds 63 bits")
        initial.append(f"{int(value)}LL")

    terms, program, dispatch = [], [], []

    def add_row(row):
        begin, divisor = len(terms), 1
        for col, k in row.items():
            if type(col) is not int or not 0 <= col < n:
                raise ValueError("invalid register index")
            if not isinstance(k, (int, Fraction)):
                raise ValueError("expected an exact rational coefficient")
            divisor = lcm(divisor, k.denominator)
            if divisor >= 2**31:
                raise ValueError("row divisor exceeds 31 bits")
        for col, k in row.items():
            weight = k.numerator * (divisor // k.denominator)
            if abs(weight) >= 2**31:
                raise ValueError("scaled coefficient magnitude exceeds 31 bits")
            if weight:
                terms.append(f"{{{col}, {weight}}}")
        program.append(f"{{{begin}, {len(terms)}, {divisor}}}")

    # Row zero is the readout. Pad an empty bank with one zero register.
    add_row(output)
    for token, matrix in rows.items():
        dispatch.append(f"['{token}'] = {len(program)}")
        for row in matrix or [{}]:
            add_row(row)

    if validate_only:
        return
    print(_HEADER)
    print(f"enum {{ WIDTH = {max(1, n)} }};")
    print("static const int64_t initial[] = {", ", ".join(initial) or "0", "};")
    print("static const int dispatch[256] = {", ", ".join(dispatch) or "0", "};")
    print("static const Row rows[] = {\n    " + ",\n    ".join(program) + "\n};")
    print("static const Term terms[] = {\n    " + ",\n    ".join(terms or ["{0, 0}"]) + "\n};")
    print(_RUNTIME)


_HEADER = r"""#include <limits.h>
#include <stdint.h>
#include <stdio.h>

_Static_assert(CHAR_BIT == 8 && INT_MAX >= 2147483647, "unsupported integer widths");
typedef struct { int begin, end, divisor; } Row;
typedef struct { int col, weight; } Term;
"""

_RUNTIME = r"""
/* Little-endian signed digits, each strictly between -BASE and BASE.
   A row grows the absolute digit sum (weighted by place) by at most
   64 * (2^31 - 1) < 2^37. Carry and exact division never increase it.
   BASE > 2^23, and the last operation is the readout. */
enum { BASE = 10000000, LIMIT = 4096, CAP = 1 + (63 + 37 * (LIMIT + 1)) / 23 };
typedef struct { int n, digit[CAP]; } Big;
static Big banks[2][WIDTH];

static void init(Big *x, int64_t v) {
    x->n = 0;
    while (v) {
        x->digit[x->n++] = (int)(v % BASE);
        v /= BASE;
    }
}

static void trim(Big *x) {
    while (x->n && !x->digit[x->n - 1]) --x->n;
}

static int apply(Big *dst, const Big *src, Row row) {
    /* Each column sum including carry is below 2^37 * BASE < 2^61.
       Clear the scratch digits as they are consumed. */
    static int64_t sum[CAP];
    int n = 0;
    for (int k = row.begin; k < row.end; ++k) {
        Term t = terms[k];
        const Big *x = &src[t.col];
        if (x->n > n) n = x->n;
        for (int i = 0; i < x->n; ++i)
            sum[i] += (int64_t)t.weight * x->digit[i];
    }
    int64_t carry = 0;
    dst->n = 0;
    while (dst->n < n || carry) {
        int i = dst->n;
        if (i == CAP) return 0;
        carry += sum[i];
        sum[i] = 0;
        dst->digit[dst->n++] = (int)(carry % BASE);
        carry /= BASE;
    }
    if (row.divisor != 1) {
        /* Signed remainders have magnitude below the divisor, so each
           quotient digit still has magnitude below BASE. */
        int64_t rem = 0;
        for (int i = dst->n; i-- > 0;) {
            int64_t v = rem * BASE + dst->digit[i];
            dst->digit[i] = (int)(v / row.divisor);
            rem = v % row.divisor;
        }
        if (rem) return 0;
    }
    trim(dst);
    return 1;
}

static void decimal(Big *x) {
    if (!x->n) { puts("0"); return; }
    /* The highest nonzero digit determines the sign. Propagate borrows
       once here to turn the mixed-sign digits into a decimal magnitude. */
    int sign = x->digit[x->n - 1] < 0 ? -1 : 1;
    int borrow = 0;
    for (int i = 0; i < x->n; ++i) {
        int v = sign * x->digit[i] - borrow;
        borrow = v < 0;
        x->digit[i] = borrow ? v + BASE : v;
    }
    trim(x);
    if (sign < 0) putchar('-');
    printf("%d", x->digit[--x->n]);
    while (x->n) printf("%07d", x->digit[--x->n]);
    putchar('\n');
}

int main(int argc, char **argv) {
    for (int a = 1; a < argc; ++a) {
        const unsigned char *word = (const unsigned char *)argv[a];
        int len = 0;
        while (word[len]) {
            if (len == LIMIT || !dispatch[word[len]]) return 2;
            ++len;
        }
        int cur = 0;
        for (int j = 0; j < WIDTH; ++j) init(&banks[cur][j], initial[j]);
        for (int i = 0; i < len; ++i) {
            int first = dispatch[word[i]];
            for (int j = 0; j < WIDTH; ++j)
                if (!apply(&banks[1 - cur][j], banks[cur], rows[first + j])) return 3;
            cur = 1 - cur;
        }
        Big *result = &banks[1 - cur][0];
        if (!apply(result, banks[cur], rows[0])) return 3;
        decimal(result);
    }
    return fflush(stdout) || ferror(stdout) ? 1 : 0;
}
"""
