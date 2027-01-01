#include "checked_runtime.h"

GbJson gb_json_reader(GbStr text) {
    GbJson reader = alloc(sizeof *reader);
    reader->cursor.p = gb_as_cstr(text);
    reader->end = reader->cursor.p + text.len;
    return reader;
}

void gb_json_quote(GbBuffer out, GbStr value) {
    if (!out) fail("empty buffer");
    // A str may be a substring or include NUL. Quote by length, with no
    // allocation for a temporary C string at each call.
    static const char hex[] = "0123456789abcdef";
    U n = gb_length(value), start = 0;
    for (U i = 0; i < n; ++i) {
        B c = (B)value.data[i];
        if (c >= 32 && c != '\\' && c != '"') continue;
        // Delay the opening quote until the first escape is known.
        if (!start) gb_append_byte(out, '"');
        if (i > start) gb_append_text(out, (GbStr){value.data + start, i - start});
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
    if (!start) {
        // Unescaped text fits in one write with both quotes and the terminator.
        U room = out->cap - out->n;
        if (room > n && room - n > 2) {
            char *p = out->s + out->n;
            *p++ = '"';
            if (n) memcpy(p, value.data, n);
            p[n] = '"';
            p[n + 1] = 0;
            out->n += n + 2;
            return;
        }
        gb_append_byte(out, '"');
    }
    if (start < n) gb_append_text(out, (GbStr){value.data + start, n - start});
    gb_append_byte(out, '"');
}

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
