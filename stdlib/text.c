#include "goodboy.h"
#include "text.h"

enum { MAX_CODE_BITS = 56, BYTE_STATES = 64 };

struct RcHuffTree {
    Z encoded_bits;
    U root;
    uint16_t child[255][2];
    // Each 16-bit half holds (bits consumed, symbol). The top half is
    // optional and describes the second complete code in the same byte.
    U fast[256];
};

typedef struct { Z bits; U len; } HuffCode;

static void make_codes(RcHuffTree *tree, HuffCode *codes, U at, Z bits, U depth) {
    if (at >= 256) {
        make_codes(tree, codes, tree->child[at-256][0], bits << 1, depth + 1);
        make_codes(tree, codes, tree->child[at-256][1], bits << 1 | 1, depth + 1);
    } else {
        // With U frequencies, a code fits in a 64-bit accumulator with 7 bits pending.
        if (depth > MAX_CODE_BITS) fail("Huffman code too long");
        codes[at].bits = bits;
        codes[at].len = depth;
        if (depth <= 8) {
            U width = 1u << (8 - depth);
            for (U i = 0; i < width; i++) tree->fast[bits * width + i] = depth << 8 | at;
        }
    }
}

// A small active set of (weight, id) tuples, packed in numerical order.
static Z take_lightest(Z *active, U *n) {
    U best = 0;
    for (U i = 1; i < *n; i++) if (active[i] < active[best]) best = i;
    Z result = active[best];
    active[best] = active[--*n];
    return result;
}

RcHuff rc_huff_pack(const B *src, U n) {
    if (!src && n) fail("missing Huffman input");
    RcHuffTree *tree = alloc(sizeof *tree);
    U freq[256] = {0}, len = 0, id = 256;
    Z active[256], total = 0;
    // Independent counters avoid a serial dependency on frequent symbols.
    U extra[3][256] = {{0}};
    U tail = 0;
    for (; n - tail >= 4; tail += 4) {
        ++freq[src[tail]];
        ++extra[0][src[tail + 1]];
        ++extra[1][src[tail + 2]];
        ++extra[2][src[tail + 3]];
    }
    for (; tail < n; ++tail) ++freq[src[tail]];
    for (U i = 0; i < 256; ++i) freq[i] += extra[0][i] + extra[1][i] + extra[2][i];
    for (U i = 0; i < 256; i++) if (freq[i]) active[len++] = (Z)freq[i] << 32 | i;
    while (len > 1) {
        Z a = take_lightest(active, &len);
        Z b = take_lightest(active, &len);
        Z sum = (a >> 32) + (b >> 32);
        tree->child[id-256][0] = (uint16_t)a;
        tree->child[id-256][1] = (uint16_t)b;
        total += sum;
        active[len++] = sum << 32 | id++;
    }
    tree->root = len ? (U)active[0] : 0;
    tree->encoded_bits = total;
    HuffCode code[256];
    make_codes(tree, code, tree->root, 0, 0);
    for (U prefix = 0; prefix < 256; prefix++) {
        U first = tree->fast[prefix];
        U second = tree->fast[(prefix << (first >> 8)) & 255] & 65535;
        U length = (first >> 8) + (second >> 8);
        if (first && second && length <= 8)
            tree->fast[prefix] = first | (second & 255) << 16 | length << 24;
    }
    // The grouped writer may store across the last incomplete byte.
    B *data = alloc((total + 7) / 8 + 8);
    Z hold = 0, pos = 0;
    U held = 0, maxlen = 0;
    for (U j = 0; j < 256; ++j)
        if (freq[j] && code[j].len > maxlen) maxlen = code[j].len;
    U i = 0;
    if (n >= 16 && maxlen && maxlen <= 14) {
        // Up to 4 * 14 bits plus the pending 7 fit in the 64-bit word.
        for (; n - i >= 4; i += 4) {
            HuffCode a = code[src[i]], b = code[src[i + 1]];
            HuffCode c = code[src[i + 2]], d = code[src[i + 3]];
            Z ab = (a.bits << b.len) | b.bits, cd = (c.bits << d.len) | d.bits;
            U len = a.len + b.len + c.len + d.len;
            hold = (hold << len) | (ab << (c.len + d.len)) | cd;
            held += len;
            Z word = hold << (64 - held);
#if __BYTE_ORDER__ == __ORDER_LITTLE_ENDIAN__
            word = __builtin_bswap64(word);
#endif
            memcpy(data + pos, &word, sizeof word);
            pos += held >> 3;
            held &= 7;
        }
    }
    for (; i < n; i++) {
        HuffCode c = code[src[i]];
        hold = hold << c.len | c.bits;
        held += c.len;
        while (held >= 8) {
            held -= 8;
            data[pos++] = (B)(hold >> held);
        }
    }
    if (held) data[pos] = (B)(hold << (8 - held));
    RcHuff result = {tree, data, total};
    return result;
}

// A transducer state is the unfinished internal tree node at a byte
// boundary. One transition emits 0..4 bytes and the next boundary state.
// At least two bits per full code means at most 1 + floor(7/2) outputs.
static Z *byte_table(const RcHuffTree *tree) {
    U count = tree->root - 255, root = count - 1;
    Z *table = malloc((size_t)count * 256 * sizeof *table);
    if (!table) fail("Huffman table allocation failed");
    Z a[BYTE_STATES * 2], b[BYTE_STATES * 4], c[BYTE_STATES * 16];
    for (U s = 0; s < count; ++s) {
        for (U bit = 0; bit < 2; ++bit) {
            U node = tree->child[s][bit];
            a[s*2 + bit] = node < 256 ? (Z)root << 40 | (Z)1 << 32 | node :
                                       (Z)(node - 256) << 40;
        }
    }
    // Bits 0..31 store the symbols, 32..39 their count, 40.. the state.
    // Compose two equal-length transitions, doubling from 1 to 8 bits.
    Z *passes[] = {a, b, c, table};
    for (U p = 0, bits = 1; p < 3; ++p, bits *= 2) {
        U width = 1u << bits;
        const Z *src = passes[p];
        Z *dest = passes[p+1];
        for (U hi = 0; hi < count * width; ++hi) {
            Z first = src[hi];
            U used = (first >> 32) & 255;
            const Z *suffix = src + (first >> 40) * width;
            for (U lo = 0; lo < width; ++lo) {
                Z second = suffix[lo];
                U bytes = (U)first | ((U)second << (8 * used));
                dest[hi*width + lo] = ((second >> 32) + used) << 32 | bytes;
            }
        }
    }
    return table;
}

static U unpack_bytes(RcHuff block, B *dst, U cap) {
    const RcHuffTree *tree = block.tree;
    Z *table = byte_table(tree);
    U state = (tree->root - 256) << 8, n = 0;
    Z at = 0, full = block.bits >> 3;
    // Four more symbols are guaranteed while at least 4 * 56 bits remain.
    // Near the end, write only the exact number decoded.
    while (full - at >= 4 * MAX_CODE_BITS / 8 && cap - n >= 4) {
        Z entry = table[state + block.data[at++]];
        U bytes = (U)entry;
#if __BYTE_ORDER__ == __ORDER_BIG_ENDIAN__
        bytes = __builtin_bswap32(bytes);
#endif
        memcpy(dst + n, &bytes, sizeof bytes);
        n += (entry >> 32) & 255;
        state = (entry >> 32) & ~255u;
    }
    free(table);
    // Finish the partial symbol, remaining bytes and final 0..7 bits.
    U node = 256 + (state >> 8);
    for (Z i = at*8; i < block.bits; ++i) {
        U bit = block.data[i >> 3] >> (7 - (i & 7)) & 1;
        node = tree->child[node-256][bit];
        if (node < 256) {
            if (n == cap) fail("invalid Huffman block");
            dst[n++] = (B)node;
            node = tree->root;
        }
    }
    if (node != tree->root) fail("truncated Huffman code");
    return n;
}

U rc_huff_unpack(RcHuff block, B *dst, U capacity) {
    const RcHuffTree *tree = block.tree;
    const B *src = block.data;
    U n = 0;
    // A single-symbol dictionary has zero-length codes and emits no bits.
    if (!block.bits) return 0;
    if (!tree || !src || !dst || block.bits > tree->encoded_bits || tree->root < 256)
        fail("invalid Huffman block");
    U root = tree->root - 256;
    if (root < BYTE_STATES && block.bits >= 32768 &&
        tree->child[root][0] >= 256 && tree->child[root][1] >= 256)
        return unpack_bytes(block, dst, capacity);
    for (Z i = 0; i < block.bits; ) {
        if (n == capacity) fail("invalid Huffman block");
        Z b = i >> 3;
        U both = (U)src[b] << 8;
        if (block.bits - 8 * b > 8) both |= src[b+1];
        U entry = tree->fast[(both >> (8 - (i & 7))) & 255];
        U both_len = entry >> 24;
        if (both_len && i + both_len <= block.bits && n + 1 < capacity) {
            dst[n++] = (B)entry;
            dst[n++] = (B)(entry >> 16);
            i += both_len;
        } else if (entry) {
            dst[n++] = (B)entry;
            i += entry >> 8 & 255;
            if (i > block.bits) fail("truncated Huffman code");
        } else {
            U at = tree->root;
            while (at >= 256) {
                if (i == block.bits) fail("truncated Huffman code");
                U bit = src[i >> 3] >> (7 - (i & 7)) & 1;
                at = tree->child[at-256][bit];
                i++;
            }
            dst[n++] = (B)at;
        }
    }
    return n;
}
