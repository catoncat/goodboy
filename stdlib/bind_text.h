#ifndef GOODBOY_BIND_TEXT_H
#define GOODBOY_BIND_TEXT_H

// Handles are request-local. A JsonReader shares the cursor across copies.
typedef Json *GbJson;
typedef RegExp *GbRegex;

GbJson gb_json_reader(GbStr text);
void gb_json_quote(GbBuffer out, GbStr value);
void gb_json_expect(GbJson reader, GbStr token);
bool gb_json_take(GbJson reader, U punctuation);
U gb_json_uint(GbJson reader);
bool gb_json_bool(GbJson reader);
U gb_json_string_len(GbJson reader);

GbRegex gb_pattern(GbStr expression);
// The earliest non-empty match ends at the returned offset. Zero means no match.
U gb_match_end(GbRegex regex, GbStr text, U start);
// Find a byte at or after start. No match returns the input length.
U gb_find_byte(GbStr text, U byte, U start);

// Split on ASCII whitespace. Empty fields are omitted.
GbArray gb_fields(GbStr text);

#endif
