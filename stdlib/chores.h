#ifndef GOODBOY_CHORES_H
#define GOODBOY_CHORES_H

// CSV output uses CRLF. Reading unquotes fields in place and returns their count.
void rc_csv_row(Buf *out, U count, const char *const *fields);
U rc_csv_read(char **cursor, U capacity, char **fields);
Buf rc_b64_encode(const B *data, U n);
Buf rc_b64_decode(const char *text, U n);
// Write YYYY-MM-DD and return the ISO weekday. The epoch is 1970-01-01 UTC.
U rc_iso_date(I days, char *out);
I rc_parse_date(const char *text);

#endif
