#ifndef GOODBOY_PLAIN_H
#define GOODBOY_PLAIN_H

#include "goodboy.h"

// Immutable byte view. Embedded zeroes are data. A trailing zero is optional.
typedef struct { const char *data; size_t len; } GbStr;

// Pass main's arguments unchanged. Goodboy argument 0 follows the executable.
void gb_args(int argc, char **argv);
U gb_argc(void);
int64_t gb_cpu_us(void);
GbStr gb_arg(U index);

// Only a read that finds no line sets eof, even for an unterminated last line.
GbStr gb_read_line(void);
bool gb_eof(void);
void gb_write(GbStr s);
void gb_print(GbStr s);

U gb_length(GbStr s);
U gb_byte(GbStr s, U index);
GbStr gb_slice(GbStr text, U start, U end);
GbStr gb_concat(GbStr a, GbStr b);
bool gb_equal(GbStr a, GbStr b);
int64_t gb_parse(GbStr s);
GbStr gb_show(int64_t n);

#endif
