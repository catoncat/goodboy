#include "goodboy.h"
#include "chores.h"
#include <time.h>

void rc_csv_row(Buf *out, U count, const char *const *fields) {
    for (U i = 0; i < count; ++i) {
        if (i) put(out, ',');
        const char *s = fields[i];
        if (!strpbrk(s, ",\"\r\n")) {
            add(out, s);
            continue;
        }
        put(out, '"');
        for (; *s; ++s) {
            if (*s == '"') put(out, '"');
            put(out, *s);
        }
        put(out, '"');
    }
    add(out, "\r\n");
}

U rc_csv_read(char **cursor, U capacity, char **fields) {
    char *p = *cursor;
    if (!*p) return 0;
    U count = 0;
    for (;;) {
        if (count == capacity) fail("too many CSV fields");
        fields[count++] = p;
        char *dst = p;
        if (*p == '"') {
            ++p;
            for (;;) {
                if (!*p) fail("unterminated CSV string");
                if (*p == '"') {
                    ++p;
                    if (*p != '"') break;
                }
                *dst++ = *p++;
            }
        } else {
            p += strcspn(p, ",\"\r\n");
            dst = p;
        }
        char end = *p;
        if (end) ++p;
        if (end == '\r' && *p == '\n') ++p;
        *dst = 0;
        if (end == ',') continue;
        if (end && end != '\r' && end != '\n') fail("invalid CSV delimiter");
        *cursor = p;
        return count;
    }
}

static const char alphabet64[] =
    "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";

Buf rc_b64_encode(const B *data, U n) {
    Z size = ((Z)n + 2) / 3 * 4;
    if (size >= UINT32_MAX) fail("Base64 string too long");
    Buf out = {0};
    out.cap = (U)size + 1;
    out.s = alloc(out.cap);
    for (U i = 0; i < n;) {
        U len = n - i, bits = (U)data[i++] << 16;
        if (len > 1) bits |= (U)data[i++] << 8;
        if (len > 2) bits |= data[i++];
        out.s[out.n++] = alphabet64[bits >> 18];
        out.s[out.n++] = alphabet64[(bits >> 12) & 63];
        out.s[out.n++] = len > 1 ? alphabet64[(bits >> 6) & 63] : '=';
        out.s[out.n++] = len > 2 ? alphabet64[bits & 63] : '=';
    }
    out.s[out.n] = 0;
    return out;
}

Buf rc_b64_decode(const char *text, U n) {
    if (n % 4) fail("bad Base64 length");
    B map[256];
    memset(map, 255, sizeof map);
    for (U i = 0; i < 64; ++i) map[(B)alphabet64[i]] = (B)i;
    Buf out = {0};
    out.cap = n / 4 * 3 + 1;
    out.s = alloc(out.cap);
    for (U i = 0; i < n; i += 4) {
        U pad = (text[i + 3] == '=') + (text[i + 2] == '=');
        U bits = 0;
        for (U j = 0; j < 4; ++j) {
            B c = (B)text[i + j], k = map[c];
            if (c == '=' && i + 4 == n && j >= 4 - pad) k = 0;
            if (k > 63) fail("bad Base64 digit");
            bits = (bits << 6) | k;
        }
        if ((pad == 2 && (bits & 65535)) || (pad == 1 && (bits & 255)))
            fail("noncanonical Base64 padding");
        out.s[out.n++] = (char)(bits >> 16);
        if (pad < 2) out.s[out.n++] = (char)(bits >> 8);
        if (!pad) out.s[out.n++] = (char)bits;
    }
    out.s[out.n] = 0;
    return out;
}

U rc_iso_date(I days, char *out) {
    time_t stamp = (time_t)days * 86400;
    struct tm *day = gmtime(&stamp);
    if (!day || day->tm_year < -1899 || day->tm_year > 8099 ||
        snprintf(out, 11, "%04d-%02d-%02d", day->tm_year + 1900,
                 day->tm_mon + 1, day->tm_mday) != 10) fail("date out of range");
    return day->tm_wday ? (U)day->tm_wday : 7;
}

static I before_year(I y) {
    --y;
    return 365 * y + y / 4 - y / 100 + y / 400;
}

I rc_parse_date(const char *text) {
    if (strlen(text) != 10 || text[4] != '-' || text[7] != '-') fail("bad ISO date");
    I y = 0, m = 0, d = 0;
    for (U i = 0; i < 10; ++i) {
        if (i == 4 || i == 7) continue;
        I digit = text[i] - '0';
        if (digit < 0 || digit > 9) fail("bad ISO digit");
        I *v = i < 4 ? &y : i < 7 ? &m : &d;
        *v = *v * 10 + digit;
    }
    static const I offsets[] = {0,31,59,90,120,151,181,212,243,273,304,334,365};
    if (!y || m < 1 || m > 12) fail("bad ISO month");
    I leap = (y % 4 == 0) && (y % 100 != 0 || y % 400 == 0);
    if (d < 1 || d > offsets[m] - offsets[m - 1] + (m == 2 && leap))
        fail("bad ISO day");
    return before_year(y) - before_year(1970) + offsets[m - 1] + (m > 2 && leap) + d - 1;
}
