#include "plain.h"
#include <time.h>

static const GbStr empty = {"", 0};
static U nargs;
static char **args;
static bool at_end;

void gb_args(int argc, char **argv) {
    nargs = argc > 1 ? (U)(argc - 1) : 0;
    args = nargs ? argv + 1 : NULL;
}

U gb_argc(void) { return nargs; }

// Use process CPU time, so time asleep between trials does not count.
int64_t gb_cpu_us(void) {
#if defined(__wasi__)
    fail("process CPU clock unavailable");
#else
    clock_t ticks=clock();
    if (ticks==(clock_t)-1) fail("process CPU clock unavailable");
    return (int64_t)((__int128)ticks * 1000000 / CLOCKS_PER_SEC);
#endif
}

GbStr gb_arg(U index) {
    if (index >= nargs) fail("argument index out of bounds");
    const char *arg = args[index];
    size_t n = strlen(arg);
    if (n > UINT32_MAX) fail("argument too long");
    return (GbStr){arg, n};
}

U gb_length(GbStr s) {
    if (s.len > UINT32_MAX) fail("string too long");
    return (U)s.len;
}

U gb_byte(GbStr s, U index) {
    if (index >= gb_length(s)) fail("byte index out of bounds");
    return (unsigned char)s.data[index];
}

GbStr gb_slice(GbStr s, U start, U end) {
    if (start > end || end > gb_length(s)) fail("slice out of bounds");
    if (start == end) return empty;
    return (GbStr){s.data + start, end - start};
}

GbStr gb_concat(GbStr a, GbStr b) {
    U m = gb_length(a), n = gb_length(b);
    if (n > UINT32_MAX - m) fail("string too long");
    if (!m) return b;
    if (!n) return a;
    char *data = alloc(m + n);
    memcpy(data, a.data, m);
    memcpy(data + m, b.data, n);
    return (GbStr){data, m + n};
}

bool gb_equal(GbStr a, GbStr b) {
    return gb_length(a) == gb_length(b) && (!a.len || !memcmp(a.data, b.data, a.len));
}

// Accumulate the magnitude unsigned so the negative endpoint is representable.
int64_t gb_parse(GbStr s) {
    U n = gb_length(s);
    bool negative = n && s.data[0] == '-';
    U i = negative || (n && s.data[0] == '+');
    if (i == n) fail("expected a decimal integer");
    Z magnitude = 0, limit = (Z)INT64_MAX + negative;
    for (; i < n; ++i) {
        U digit = (U)(s.data[i] - '0');
        if (digit > 9) fail("expected a decimal integer");
        if (magnitude > (limit - digit) / 10) fail("integer out of range");
        magnitude = magnitude * 10 + digit;
    }
    if (magnitude > INT64_MAX) return INT64_MIN;
    return negative ? -(int64_t)magnitude : (int64_t)magnitude;
}

GbStr gb_show(int64_t n) {
    char *s = alloc(21);
    int count = snprintf(s, 21, "%lld", (long long)n);
    if (count < 0 || count >= 21) fail("integer formatting failed");
    return (GbStr){s, (size_t)count};
}

bool gb_eof(void) { return at_end; }

GbStr gb_read_line(void) {
    // Keep only the final bytes in the arena. A long line's scratch space
    // can be released as soon as the returned view has its own storage.
    char local[512], *line = local;
    size_t n = 0, cap = sizeof local;
    if (fflush(stdout)) fail("write failed");
    int c;
    while ((c = fgetc(stdin)) != EOF && c != '\n') {
        if (n == cap) {
            if (cap == UINT32_MAX) fail("line too long");
            cap = cap > UINT32_MAX / 2 ? UINT32_MAX : cap * 2;
            bool on_stack = line == local;
            char *next = realloc(on_stack ? NULL : line, cap);
            if (!next) fail("line allocation failed");
            if (on_stack) memcpy(next, local, n);
            line = next;
        }
        line[n++] = (char)c;
    }
    if (ferror(stdin)) fail("read failed");
    at_end = c == EOF && n == 0;
    if (c == '\n' && n && line[n - 1] == '\r') --n;
    if (!n) return empty;
    char *data = alloc(n);
    memcpy(data, line, n);
    if (line != local) free(line);
    return (GbStr){data, n};
}

void gb_write(GbStr s) {
    U n = gb_length(s);
    if (n && fwrite(s.data, 1, n, stdout) != n) fail("write failed");
}

void gb_print(GbStr s) {
    gb_write(s);
    if (putchar('\n') == EOF || fflush(stdout)) fail("write failed");
}
