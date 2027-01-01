#ifndef GOODBOY_TEXT_H
#define GOODBOY_TEXT_H

/* Static Huffman blocks, MSB first. The dictionary and encoded bytes live
   until the next request reset. Equal weights are ordered by creation id.
   There is no original length field. A single distinct byte has a zero-bit
   code, so a constant stream decodes to zero symbols, just like empty input. */
typedef struct RcHuffTree RcHuffTree;
typedef struct { const RcHuffTree *tree; B *data; Z bits; } RcHuff;
RcHuff rc_huff_pack(const B *src, U n);
U rc_huff_unpack(RcHuff block, B *dst, U capacity);

#endif
