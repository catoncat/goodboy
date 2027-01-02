#include "checked_runtime.h"

GbStr gb_lcg_bytes(U seed, U count, U multiplier, U increment) {
    B *data = lcg_bytes(&seed, count, multiplier, increment);
    return (GbStr){(char *)data, count};
}

GbStr gb_sha256(GbStr data) {
    B *out = alloc(32);
    sha256(data.len ? data.data : "", gb_length(data), out);
    return (GbStr){(char *)out, 32};
}

GbStr gb_b64_encode(GbStr data) {
    Buf out = rc_b64_encode((const B *)data.data, gb_length(data));
    return (GbStr){out.s, out.n};
}

GbStr gb_b64_decode(GbStr text) {
    Buf out = rc_b64_decode(text.data, gb_length(text));
    return (GbStr){out.s, out.n};
}

RcHuff gb_huffman_pack(GbStr data) {
    return rc_huff_pack((const B *)data.data, gb_length(data));
}

static void check_huffman(RcHuff block) {
    if (!block.tree || !block.data) fail("uninitialized Huffman block");
}

GbStr gb_huffman_data(RcHuff block) {
    check_huffman(block);
    Z n = (block.bits + 7) / 8;
    if (n > UINT32_MAX) fail("Huffman bitstream too large");
    return (GbStr){(const char *)block.data, (size_t)n};
}

int64_t gb_huffman_bits(RcHuff block) {
    check_huffman(block);
    return (int64_t)block.bits;
}

GbStr gb_huffman_unpack(RcHuff block, U limit) {
    check_huffman(block);
    // A zero-length code emits nothing. Every other code needs at least one bit.
    U cap = block.bits < limit ? (U)block.bits : limit;
    B *data = alloc(cap);
    U n = rc_huff_unpack(block, data, cap);
    return (GbStr){(char *)data, n};
}

static void check_big(Big x) {
    if (!x.n || !x.d) fail("uninitialized BigNat");
}

Big gb_big_product(GbArray factors) {
    return big_product(factors.data, factors.size);
}

Big gb_big_inc(Big a) {
    check_big(a);
    if (a.n == UINT32_MAX) fail("big integer too large");
    return big_inc(a);
}

Big gb_big_mul(Big a, Big b) {
    check_big(a);
    check_big(b);
    return big_mul(a, b);
}

GbStr gb_big_decimal(Big a) {
    check_big(a);
    if (a.n > UINT32_MAX / 8u) fail("decimal too long");
    const char *text = big_decimal(a);
    return (GbStr){text, strlen(text)};
}

GbStr gb_iso_date(int64_t days) {
    if (days < INT32_MIN || days > INT32_MAX) fail("date out of range");
    char *s = alloc(11);
    rc_iso_date((I)days, s);
    return (GbStr){s, 10};
}

U gb_iso_weekday(int64_t days) {
    // 1970-01-01 was Thursday. Reduce before addition to allow INT64_MAX.
    return (U)((days % 7 + 10) % 7) + 1;
}

int64_t gb_parse_date(GbStr text) {
    if (text.len != 10) fail("bad ISO date");
    return rc_parse_date(gb_as_cstr(text));
}

struct GbCsvState { char *cursor, *end; };

void gb_csv_write(GbBuffer dest, GbArray fields) {
    if (!dest) fail("uninitialized buffer");
    GbStr *values = fields.data;
    const char **row = rc_vector(fields.size, sizeof *row);
    for (U i = 0; i < fields.size; ++i) row[i] = gb_as_cstr(values[i]);
    rc_csv_row(dest, fields.size, row);
}

GbCsvReader gb_csv_reader(GbStr text) {
    GbCsvReader reader = alloc(sizeof *reader);
    // Allow the existing decoder to unescape in place without mutating text.
    reader->cursor = gb_as_cstr(text);
    reader->end = reader->cursor + text.len;
    return reader;
}

GbArray gb_csv_read(GbCsvReader reader, U limit) {
    if (!reader) fail("uninitialized CSV reader");
    if (!*reader->cursor) return (GbArray){NULL, 0};
    // Even a row of commas alone has at most one more field than bytes.
    size_t max_fields = (size_t)(reader->end - reader->cursor) + 1;
    if (max_fields < limit) limit = (U)max_fields;
    char **row = rc_vector(limit, sizeof *row);
    U n = rc_csv_read(&reader->cursor, limit, row);
    GbStr *fields = rc_vector(n, sizeof *fields);
    for (U i = 0; i < n; ++i) fields[i] = (GbStr){row[i], strlen(row[i])};
    return (GbArray){fields, n};
}

struct GbFileState { FILE *file; bool at_end, reading, writing; };

static void close_remaining(void *value) {
    GbFile handle = value;
    if (handle->file) {
        fclose(handle->file);
        handle->file = NULL;
    }
}

static FILE *open_stream(GbFile handle) {
    if (!handle || !handle->file) fail("file is not open");
    return handle->file;
}

GbFile gb_temp_file(void) {
    GbFile handle = alloc(sizeof *handle);
#if defined(__wasi__)
    fail("temporary files unavailable");
#else
    handle->file = tmpfile();
#endif
    if (!handle->file) fail("cannot open temporary file");
    rc_on_release(close_remaining, handle);
    return handle;
}

void gb_file_write(GbFile handle, GbStr data) {
    FILE *f = open_stream(handle);
    if (handle->reading) fail("rewind before writing");
    U n = gb_length(data);
    if (n && fwrite(data.data, 1, n, f) != n) fail("file write failed");
    handle->writing = true;
}

void gb_file_rewind(GbFile handle) {
    if (fseek(open_stream(handle), 0, SEEK_SET)) fail("file rewind failed");
    handle->at_end = handle->reading = handle->writing = false;
}

GbStr gb_file_read_line(GbFile handle) {
    FILE *f = open_stream(handle);
    if (handle->writing) fail("rewind before reading");
    handle->reading = true;
    Buf line = {0};
    int c;
    while ((c = fgetc(f)) != EOF && c != '\n') put(&line, (char)c);
    if (ferror(f)) fail("file read failed");
    handle->at_end = c == EOF && !line.n;
    if (c == '\n' && line.n && line.s[line.n-1] == '\r') --line.n;
    return (GbStr){line.s ? line.s : "", line.n};
}

bool gb_file_eof(GbFile handle) {
    open_stream(handle);
    return handle->at_end;
}

void gb_file_close(GbFile handle) {
    FILE *f = open_stream(handle);
    handle->file = NULL;
    if (fclose(f)) fail("file close failed");
}
