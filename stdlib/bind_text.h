#ifndef GOODBOY_BIND_TEXT_H
#define GOODBOY_BIND_TEXT_H

// Handles are request-local. A JsonReader shares the cursor across copies.
typedef struct { Json cursor; const char *end; } *GbJson;
typedef RegExp *GbRegex;

GbJson gb_json_reader(GbStr text);
void gb_json_quote(GbBuffer out, GbStr value);
// The reader owns a zero-free copy, so comparing within its explicit
// end also rejects embedded NULs in an expected token. Fixed-size tokens
// lower to ordinary machine loads without allocating temporary strings.
static inline void gb_json_expect(GbJson reader, GbStr token) {
    if (!reader) fail("empty JSON reader");
    const char *p = reader->cursor.p;
    while (*p == ' ' || *p == '\n' || *p == '\r' || *p == '\t') ++p;
    if ((size_t)(reader->end - p) < token.len ||
        (token.len && memcmp(p, token.data, token.len))) fail("unexpected JSON token");
    reader->cursor.p = p + token.len;
}
static inline Json *gb_checked_json(GbJson reader) {
    if (!reader) fail("empty JSON reader");
    return &reader->cursor;
}
static inline bool gb_json_take(GbJson reader, U punctuation) {
    if (!punctuation || punctuation > 127) fail("non-ASCII JSON punctuation");
    return jtake(gb_checked_json(reader), (char)punctuation);
}
static inline U gb_json_uint(GbJson reader) { return juint(gb_checked_json(reader)); }
static inline bool gb_json_bool(GbJson reader) { return jbool(gb_checked_json(reader)); }
static inline U gb_json_string_len(GbJson reader) { return jstring_len(gb_checked_json(reader)); }

GbRegex gb_pattern(GbStr expression);
// The earliest non-empty match ends at the returned offset. Zero means no match.
U gb_match_end(GbRegex regex, GbStr text, U start);
// Find a byte at or after start. No match returns the input length.
U gb_find_byte(GbStr text, U byte, U start);

// Split on ASCII whitespace. Empty fields are omitted.
GbArray gb_fields(GbStr text);

// A scanner holds an immutable byte view. Copies share its cursor.
// Both next functions skip ASCII whitespace and return 257 at end of input.
// next_symbol consumes one byte, including a digit or NUL. next_token
// consumes a maximal run of decimal digits as 256, otherwise one byte.
// token_value keeps the most recent decimal value modulo 2^32 (initially 0).
// offset counts consumed bytes, including whitespace.
typedef struct GbScanState { const B *begin, *at, *end; U value; } *GbScanner;

static inline GbScanner gb_scanner(GbStr text) {
    GbScanner c = alloc(sizeof *c);
    const B *p = text.len ? (const B *)text.data : (const B *)"";
    *c = (struct GbScanState){p, p, p + gb_size(text), 0};
    return c;
}

static inline U gb_scan_offset(GbScanner c) {
    if (!c) fail("empty scanner");
    return (U)(c->at - c->begin);
}

static inline U gb_token_value(GbScanner c) {
    if (!c) fail("empty scanner");
    return c->value;
}

static inline const B *gb_skip_spaces(const B *p, const B *end) {
    while (p < end && (*p == ' ' || (U)(*p - 9u) < 5u)) ++p;
    return p;
}

static inline U gb_next_symbol(GbScanner c) {
    if (!c) fail("empty scanner");
    const B *p = gb_skip_spaces(c->at, c->end);
    if (p == c->end) { c->at = p; return 257; }
    c->at = p + 1;
    return *p;
}

static inline U gb_next_token(GbScanner c) {
    if (!c) fail("empty scanner");
    const B *p = gb_skip_spaces(c->at, c->end);
    if (p == c->end) { c->at = p; return 257; }
    U v = *p - 48u;
    if (v > 9) { c->at = p + 1; return *p; }
    // Test four lanes with one bounded, unaligned load. Any non-digit
    // sets a high bit in at least one subtraction, on either endian.
    if (c->end - p >= 4) {
        U word;
        memcpy(&word, p, 4);
        if (!(((word - 0x30303030u) | (0x39393939u - word)) & 0x80808080u)) {
            v = (v * 10 + p[1] - 48u) * 100 + (p[2] - 48u) * 10 + p[3] - 48u;
            p += 4;
        } else ++p;
    } else ++p;
    while (p < c->end && *p - 48u < 10u) v = v * 10 + *p++ - 48u;
    c->value = v;
    c->at = p;
    return 256;
}

#endif
