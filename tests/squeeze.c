// Independent Huffman check. Rebuild codes by walking parent links from
// leaves, then compare every output bit and the byte-exact decoded data.
#include "goodboy.h"
#include "text.h"

static U cases;
static U sample(void) {
    static U x = 0xe132a3f7;
    x ^= x << 13; x ^= x >> 17; x ^= x << 5;
    return x;
}

static U take(U *freq, U end) {
    U best = end;
    for (U i = 0; i < end; ++i)
        if (freq[i] && (best == end || freq[i] < freq[best])) best = i;
    return best;
}

static void check(const B *input, U n) {
    U count[512] = {0}, parent[512] = {0}, branch[512] = {0};
    U depth[256] = {0};
    Z code[256] = {0};
    for (U i = 0; i < n; ++i) ++count[input[i]];
    for (U next = 256;; ++next) {
        U a = take(count, next);
        if (a == next) break;
        U weight = count[a];
        count[a] = 0;
        U b = take(count, next);
        if (b == next) break;
        parent[a] = parent[b] = next;
        branch[b] = 1;
        count[next] = weight + count[b];
        count[b] = 0;
    }
    for (U i = 0; i < 256; ++i)
        for (U j = i; parent[j]; j = parent[j])
            code[i] |= (Z)branch[j] << depth[i]++;

    RcHuff block = rc_huff_pack(input, n);
    Z bit = 0;
    for (U i = 0; i < n; ++i) {
        U v = input[i];
        for (U j = depth[v]; j; --j, ++bit) {
            if (bit >= block.bits ||
                ((block.data[bit / 8] >> (7 - (bit % 8))) & 1) != ((code[v] >> (j - 1)) & 1))
                fail("encoded prefix differs");
        }
    }
    if (bit != block.bits) fail("encoded length differs");
    if ((bit & 7) && (block.data[bit / 8] & (255 >> (bit & 7))))
        fail("nonzero padding");

    // No spare sentinel byte is available to the reader. Use unaligned
    // pointers, extra destination capacity and guards after the true output.
    size_t bytes = (bit + 7) / 8;
    B *src = malloc(bytes + 1), *dst = malloc(n + 9);
    if (!src || !dst) fail("test allocation failed");
    memcpy(src + 1, block.data, bytes);
    block.data = src + 1;
    memset(dst, 0xa5, n + 9);
    U output = rc_huff_unpack(block, dst + 1, n + 8);
    if (output != (bit ? n : 0) || (output && memcmp(input, dst + 1, output)))
        fail("decoded data differs");
    if (*dst != 0xa5) fail("wrote before start");
    for (U i = 1 + output; i < n + 9; ++i)
        if (dst[i] != 0xa5) fail("wrote after end");
    free(src);
    free(dst);
    rc_reset();
    ++cases;
}

int main(int argc, char **argv) {
    B input[100000];
    if (argc == 2) {
        // Each mode must exit with the library's failure status, not success.
        for (U i = 0; i < sizeof input; ++i) input[i] = i & 15;
        U n = argv[1][0] == 's' ? 100 : (U)sizeof input;
        RcHuff block = rc_huff_pack(input, n);
        if (strstr(argv[1], "truncate")) --block.bits;
        else if (strstr(argv[1], "extend")) ++block.bits;
        else if (strstr(argv[1], "capacity")) --n;
        else return 3;
        rc_huff_unpack(block, input, n);
        return 0;
    }
    check(NULL, 0);
    for (U n = 1; n <= 40; ++n) {
        for (U i = 0; i < n; ++i) input[i] = sample() % 7;
        check(input, n);
    }
    const U lengths[] = {8, 31, 513, 8191, 8192, 8193, 17117, 50003, 100000};
    const U widths[] = {1, 2, 3, 4, 5, 7, 16, 31, 64, 65, 66, 201, 256};
    for (size_t i = 0; i < sizeof lengths / sizeof *lengths; ++i) {
        for (size_t j = 0; j < sizeof widths / sizeof *widths; ++j) {
            for (U k = 0; k < lengths[i]; ++k)
                input[k] = (B)(255 - sample() % widths[j]);
            check(input, lengths[i]);
            for (U k = 0; k < lengths[i]; ++k)
                if ((sample() & 7) != 0) input[k] = 255;
            check(input, lengths[i]);
        }
    }
    // Fibonacci frequencies force a code longer than the four-code limit.
    U n = 0;
    for (U i = 0, a = 1, b = 1; i < 22; ++i) {
        memset(input + n, i, a);
        n += a;
        U next = a + b;
        a = b;
        b = next;
    }
    check(input, n);
    printf("squeeze: %u independent bitstream checks passed\n", cases);
}
