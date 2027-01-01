#include "goodboy.h"
#include "text.h"

struct RcHuffTree {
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
        if (depth > 56) fail("Huffman code too long");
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
    RcHuffTree *tree = alloc(sizeof *tree);
    U freq[256] = {0}, len = 0, id = 256;
    Z active[256], total = 0;
    for (U i = 0; i < n; i++) freq[src[i]]++;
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
    HuffCode code[256];
    make_codes(tree, code, tree->root, 0, 0);
    for (U prefix = 0; prefix < 256; prefix++) {
        U first = tree->fast[prefix];
        U second = tree->fast[(prefix << (first >> 8)) & 255] & 65535;
        U length = (first >> 8) + (second >> 8);
        if (first && second && length <= 8)
            tree->fast[prefix] = first | (second & 255) << 16 | length << 24;
    }
    B *data = alloc((total + 7) / 8 + 1);
    Z hold = 0, pos = 0;
    U held = 0;
    for (U i = 0; i < n; i++) {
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

U rc_huff_unpack(RcHuff block, B *dst, U capacity) {
    const RcHuffTree *tree = block.tree;
    const B *src = block.data;
    U n = 0;
    // A single-symbol dictionary has zero-length codes and emits no bits.
    for (Z i = 0; i < block.bits; ) {
        if (n == capacity || tree->root < 256) fail("invalid Huffman block");
        Z b = i >> 3;
        U both = (U)src[b] << 8 | src[b+1]; // pack reserves a zero lookahead byte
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
