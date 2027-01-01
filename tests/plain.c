#include "plain.h"

#define STR(s) ((GbStr){s, sizeof(s) - 1})

static void check(bool ok) {
    if (!ok) {
        fputs("plain runtime test failed\n", stderr);
        exit(1);
    }
}

static void self_test(void) {
    GbStr zero = {0}, a = STR("A\0B"), b = STR("\xff!");
    check(gb_equal(zero, STR("")));
    check(gb_equal(gb_slice(zero, 0, 0), zero));
    check(gb_equal(gb_concat(zero, a), a));
    check(gb_equal(gb_concat(b, zero), b));
    GbStr c = gb_concat(a, b);
    check(gb_length(c) == 5 && gb_byte(c, 3) == 255);
    check(gb_equal(gb_slice(c, 0, 5), STR("A\0B\xff!")));
    check(gb_equal(gb_slice(c, 1, 4), STR("\0B\xff")));
    check(gb_equal(gb_slice(c, 5, 5), zero));
    check(!gb_equal(a, STR("A\0C")) && !gb_equal(a, STR("A")));
    check(gb_parse(gb_slice(STR("x-101y"), 1, 5)) == -101);
    check(gb_parse(STR("-0")) == 0 && gb_parse(STR("+007")) == 7);
    const int64_t values[] = {INT64_MIN, INT64_MIN + 1, -1, 0, 1, INT64_MAX - 1, INT64_MAX};
    for (size_t i = 0; i < sizeof values / sizeof *values; ++i)
        check(gb_parse(gb_show(values[i])) == values[i]);
    check(gb_equal(gb_show(INT64_MIN), STR("-9223372036854775808")));
    check(gb_equal(gb_show(INT64_MAX), STR("9223372036854775807")));
    char *args[] = {"program", "two words", "", NULL};
    gb_args(3, args);
    check(gb_argc() == 2 && gb_equal(gb_arg(0), STR("two words")));
    check(gb_equal(gb_arg(1), zero));
    gb_args(0, NULL);
    check(!gb_argc() && !gb_eof());
}

int main(int argc, char **argv) {
    gb_args(argc, argv);
    if (argc == 1) {
        self_test();
        return 0;
    }
    GbStr mode = gb_arg(0);
    if (gb_equal(mode, STR("lines"))) {
        for (;;) {
            GbStr line = gb_read_line();
            if (gb_eof()) {
                check(!gb_length(line) && !gb_length(gb_read_line()) && gb_eof());
                break;
            }
            gb_write(gb_show(gb_length(line)));
            gb_write(STR(" "));
            gb_print(line);
        }
    } else if (gb_equal(mode, STR("parse"))) {
        gb_print(gb_show(gb_parse(gb_arg(1))));
    } else if (gb_equal(mode, STR("nul"))) {
        gb_parse(STR("1\0"));
    } else if (gb_equal(mode, STR("byte"))) {
        gb_byte(STR("x"), 1);
    } else if (gb_equal(mode, STR("slice"))) {
        gb_slice(STR("x"), 0, 2);
    } else if (gb_equal(mode, STR("reversed"))) {
        gb_slice(STR("x"), 1, 0);
    } else if (gb_equal(mode, STR("concat"))) {
        gb_concat((GbStr){"", UINT32_MAX}, STR("x"));
#if SIZE_MAX > UINT32_MAX
    } else if (gb_equal(mode, STR("length"))) {
        gb_length((GbStr){"", (size_t)UINT32_MAX + 1});
#endif
    } else return 3;
    return 0;
}
