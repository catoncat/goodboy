#ifndef GOODBOY_OBSERVER_EMIT_H
#define GOODBOY_OBSERVER_EMIT_H

#include <stdio.h>
#include <stdint.h>
#include <inttypes.h>

// Emit exact rational arithmetic in ordinary Goodboy. All live fractions
// are reduced and have positive denominators. Intermediates (including
// partial polynomial sums) must fit in int64 after the indicated reductions.
static const char oe_arithmetic[] =
    "// Arguments: y.num y.den z.num z.den. Read one signed integer per line.\n"
    "// Each reduced factor, product and partial sum must fit in a signed int.\n"
    "// An unrepresentable intermediate stops this run, even if later terms cancel.\n"
    "struct oe_Rat { num: int, den: int }\n\n"
    "fn oe_neg(a: int) -> int {\n"
    "    if a == -9223372036854775808 { panic(\"fraction sign overflow\"); }\n"
    "    return -a;\n"
    "}\n\n"
    "fn oe_sum(a: int, b: int) -> int {\n"
    "    if (b > 0 && a > 9223372036854775807 - b) ||\n"
    "       (b < 0 && a < -9223372036854775808 - b) {\n"
    "        panic(\"fraction addition overflow\");\n"
    "    }\n"
    "    return a + b;\n"
    "}\n\n"
    "fn oe_product(a: int, b: int) -> int {\n"
    "    let low = -9223372036854775808;\n"
    "    let high = 9223372036854775807;\n"
    "    if a > 0 {\n"
    "        if b > high / a || b < low / a { panic(\"fraction product overflow\"); }\n"
    "    } else if a < 0 {\n"
    "        if (b > 0 && a < low / b) || (b < 0 && a < high / b) {\n"
    "            panic(\"fraction product overflow\");\n"
    "        }\n"
    "    }\n"
    "    return a * b;\n"
    "}\n\n"
    "fn oe_gcd(a: int, b: int) -> int {\n"
    "    while b != 0 {\n"
    "        let r = a % b;\n"
    "        a = b;\n"
    "        b = r;\n"
    "    }\n"
    "    if a < 0 { return oe_neg(a); }\n"
    "    return a;\n"
    "}\n\n"
    "fn oe_ratio(n: int, d: int) -> oe_Rat {\n"
    "    if d == 0 { panic(\"zero denominator\"); }\n"
    "    // These also handle gcd(0, INT_MIN) and gcd(INT_MIN, INT_MIN).\n"
    "    if n == 0 { return oe_Rat(0, 1); }\n"
    "    if n == d { return oe_Rat(1, 1); }\n"
    "    let g = oe_gcd(n, d);\n"
    "    n = n / g;\n"
    "    d = d / g;\n"
    "    if d < 0 { return oe_Rat(oe_neg(n), oe_neg(d)); }\n"
    "    return oe_Rat(n, d);\n"
    "}\n\n"
    "fn oe_mul(a: oe_Rat, b: oe_Rat) -> oe_Rat {\n"
    "    let g = oe_gcd(a.num, b.den);\n"
    "    let h = oe_gcd(b.num, a.den);\n"
    "    let n = oe_product(a.num / g, b.num / h);\n"
    "    let d = oe_product(a.den / h, b.den / g);\n"
    "    return oe_Rat(n, d);\n"
    "}\n\n"
    "fn oe_add(a: oe_Rat, b: oe_Rat) -> oe_Rat {\n"
    "    let g = oe_gcd(a.den, b.den);\n"
    "    let left = b.den / g;\n"
    "    let right = a.den / g;\n"
    "    let n = oe_sum(oe_product(a.num, left), oe_product(b.num, right));\n"
    "    // Only a factor of g can still divide the numerator and denominator.\n"
    "    let h = oe_gcd(n, g);\n"
    "    return oe_Rat(n / h, oe_product(a.den / h, left));\n"
    "}\n\n"
    "fn oe_div(a: oe_Rat, b: oe_Rat) -> oe_Rat {\n"
    "    return oe_mul(oe_ratio(a.num, b.num), oe_ratio(b.den, a.den));\n"
    "}\n\n";

static const char oe_main[] =
    "struct oe_State { y: oe_Rat, z: oe_Rat }\n\n"
    "// Scalar arguments let the input loop release temporary strings each step.\n"
    "fn oe_step(yn: int, yd: int, zn: int, zd: int, value: int) -> oe_State {\n"
    "    let y = oe_Rat(yn, yd);\n"
    "    let z = oe_Rat(zn, zd);\n"
    "    let x = oe_Rat(value, 1);\n"
    "    // Both functions see the same old state.\n"
    "    return oe_State(oe_next_y(y, z, x), oe_next_z(y, z, x));\n"
    "}\n\n"
    "fn main() {\n"
    "    if argc() != 4u { panic(\"expected y.num y.den z.num z.den\"); }\n"
    "    var y = oe_ratio(parse(arg(0u)), parse(arg(1u)));\n"
    "    var z = oe_ratio(parse(arg(2u)), parse(arg(3u)));\n"
    "    while true {\n"
    "        let line = read_line();\n"
    "        if eof() { break; }\n"
    "        let next = oe_step(y.num, y.den, z.num, z.den, parse(line));\n"
    "        y.num = next.y.num;\n"
    "        y.den = next.y.den;\n"
    "        z.num = next.z.num;\n"
    "        z.den = next.z.den;\n"
    "        print(show(y.num) + \" \" + show(y.den) + \" \" + show(z.num) + \" \" + show(z.den));\n"
    "    }\n"
    "}\n";

static void oe_polynomial(FILE *dest,const int64_t *c,const char *name) {
    static const char *const oe_basis[]={
        "1","y","z","x","oe_mul(y, y)","oe_mul(y, z)","oe_mul(y, x)",
        "oe_mul(z, z)","oe_mul(z, x)","oe_mul(x, x)"
    };
    int written=0;
    for (int i=0;i<10;++i) {
        if (!c[i]) continue;
        if (written) fprintf(dest,"    %s = oe_add(%s, ",name,name);
        else fprintf(dest,"    var %s = ",name);
        if (!i) fprintf(dest,"oe_Rat(%" PRId64 ", 1)",c[i]);
        else if (c[i]==1) fputs(oe_basis[i],dest);
        else fprintf(dest,"oe_mul(oe_Rat(%" PRId64 ", 1), %s)",c[i],oe_basis[i]);
        fputs(written?");\n":";\n",dest);
        written=1;
    }
    if (!written) fprintf(dest,"    let %s = oe_Rat(0, 1);\n",name);
}

// Rows are next y and next z. Each row contains the numerator followed by
// the denominator, both in oe_basis order. An identically zero denominator
// is invalid before emission. A pole at a particular input fails at runtime.
static int observer_emit(FILE *dest,const int64_t coef[2][20]) {
    if (!dest || !coef) return 1;
    for (int row=0;row<2;++row) {
        int k=10;
        while (k<20 && !coef[row][k]) ++k;
        if (k==20) return 1;
    }
    fputs(oe_arithmetic,dest);
    for (int row=0;row<2;++row) {
        fprintf(dest,"fn oe_next_%c(y: oe_Rat, z: oe_Rat, x: oe_Rat) -> oe_Rat {\n",
                row?'z':'y');
        oe_polynomial(dest,coef[row],"numerator");
        oe_polynomial(dest,coef[row]+10,"denominator");
        fputs("    return oe_div(numerator, denominator);\n}\n\n",dest);
    }
    fputs(oe_main,dest);
    return fflush(dest)!=0 || ferror(dest);
}

#endif
