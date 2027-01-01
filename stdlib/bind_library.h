#ifndef GOODBOY_BIND_LIBRARY_H
#define GOODBOY_BIND_LIBRARY_H

// Typed bindings. str is a byte range and can contain embedded zeroes.
GbStr gb_lcg_bytes(U seed, U count, U multiplier, U increment);
GbStr gb_sha256(GbStr data);
GbStr gb_b64_encode(GbStr data);
GbStr gb_b64_decode(GbStr text);
RcHuff gb_huffman_pack(GbStr data);
GbStr gb_huffman_data(RcHuff block);
int64_t gb_huffman_bits(RcHuff block);
GbStr gb_huffman_unpack(RcHuff block, U limit);
Big gb_big_product(GbArray factors);
Big gb_big_inc(Big a);
Big gb_big_mul(Big a, Big b);
GbStr gb_big_decimal(Big a);

GbStr gb_iso_date(int64_t days);
U gb_iso_weekday(int64_t days);
int64_t gb_parse_date(GbStr date);
typedef struct GbCsvState *GbCsvReader;
void gb_csv_write(GbBuffer dest, GbArray fields);
GbCsvReader gb_csv_reader(GbStr text);
GbArray gb_csv_read(GbCsvReader reader, U limit);

// A temporary file is closed explicitly or when its allocation region ends.
// Copies of a File share the position, end-of-input flag and closed state.
typedef struct GbFileState *GbFile;
GbFile gb_temp_file(void);
void gb_file_write(GbFile handle, GbStr data);
void gb_file_rewind(GbFile handle);
GbStr gb_file_read_line(GbFile handle);
bool gb_file_eof(GbFile handle);
void gb_file_close(GbFile handle);
#endif
