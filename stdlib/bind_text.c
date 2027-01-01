#include "checked_runtime.h"

GbJson gb_json_reader(GbStr text) {
    GbJson reader = alloc(sizeof *reader);
    reader->p = gb_as_cstr(text);
    return reader;
}

static Json *reader_checked(GbJson reader) {
    if (!reader) fail("empty JSON reader");
    return reader;
}

void gb_json_quote(GbBuffer out, GbStr value) {
    if (!out) fail("empty buffer");
    // A str may be a substring or include NUL. Quote by length, with no
    // allocation for a temporary C string at each call.
    static const char hex[] = "0123456789abcdef";
    U n = gb_length(value), start = 0;
    put(out, '"');
    for (U i = 0; i < n; ++i) {
        B c = (B)value.data[i];
        if (c >= 32 && c != '\\' && c != '"') continue;
        if (i > start) append(out, value.data + start, i - start);
        if (c < 32) {
            add(out, "\\u00");
            put(out, hex[c >> 4]);
            put(out, hex[c & 15]);
        } else {
            put(out, '\\');
            put(out, c);
        }
        start = i + 1;
    }
    if (start < n) append(out, value.data + start, n - start);
    put(out, '"');
}

void gb_json_expect(GbJson reader, GbStr token) {
    // The reader owns a NUL-terminated copy. Bounded strncmp stops at
    // the terminator even when a required token is longer than the tail.
    const char *p = reader_checked(reader)->p;
    while (*p == ' ' || *p == '\n' || *p == '\r' || *p == '\t') ++p;
    if (token.len && (memchr(token.data, 0, token.len) || strncmp(p, token.data, token.len)))
        fail("unexpected JSON token");
    reader->p = p + token.len;
}

bool gb_json_take(GbJson reader, U punctuation) {
    if (!punctuation || punctuation > 127) fail("non-ASCII JSON punctuation");
    return jtake(reader_checked(reader), (char)punctuation);
}
U gb_json_uint(GbJson reader) { return juint(reader_checked(reader)); }
bool gb_json_bool(GbJson reader) { return jbool(reader_checked(reader)); }
U gb_json_string_len(GbJson reader) { return jstring_len(reader_checked(reader)); }

GbRegex gb_pattern(GbStr expression) { return re_compile(gb_as_cstr(expression)); }
U gb_match_end(GbRegex regex, GbStr text, U start) {
    if (!regex) fail("empty regex handle");
    if (start > text.len) fail("match start out of bounds");
    return re_find_end(regex, text.data, gb_length(text), start);
}

U gb_find_byte(GbStr text, U byte, U start) {
    if (byte > 255) fail("byte out of range");
    U n = gb_length(text);
    if (start > n) fail("search start out of bounds");
    if (start == n) return n;
    const char *found = memchr(text.data + start, (int)byte, n - start);
    return found ? (U)(found - text.data) : n;
}

static bool ascii_space(B c) { return c == 32 || (c >= 9 && c <= 13); }

GbArray gb_fields(GbStr text) {
    U n = gb_length(text), count = 0;
    bool in_word = false;
    for (U i = 0; i < n; ++i) {
        bool letter = !ascii_space((B)text.data[i]);
        count += letter && !in_word;
        in_word = letter;
    }
    GbStr *items = rc_vector(count, sizeof *items);
    for (U i = 0, j = 0; i < n;) {
        while (i < n && ascii_space((B)text.data[i])) ++i;
        U start = i;
        while (i < n && !ascii_space((B)text.data[i])) ++i;
        if (start < i) items[j++] = (GbStr){text.data + start, i - start};
    }
    return (GbArray){items, count};
}
