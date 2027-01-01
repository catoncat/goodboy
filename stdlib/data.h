#ifndef GOODBOY_DATA_H
#define GOODBOY_DATA_H

/* Row-major (rows x inner) * (inner x cols). Output must be disjoint. */
void rc_mm(F *out, const F *left, const F *right, U rows, U inner, U cols);

/* Open-addressed counter for NUL-terminated keys up to seven bytes long.
 * Entries [0, len) are occupied. The counter owns a copy of each key. */
typedef struct { union { char key[8]; Z bits; }; U hash, count; } RcFrequency;
typedef struct { RcFrequency *entries; U cap, len; void *slots; U buckets; } RcCounter;
RcCounter rc_counter(U reserve);
void rc_count_packed(RcCounter *c, Z bits, U hash);
void rc_increment(RcCounter *c, const char *key);

/* Monotone integer priority queue. At insertion, the priority must be in
 * [now, now + window]. Taking a value moves now to its priority. */
typedef struct { U value, next; } RcLink;
typedef struct {
    U *heads;
    RcLink *nodes;
    U now, slots, len, cap, spare;
} RcQueue;
RcQueue rc_queue(U window, U reserve);
void rc_push(RcQueue *q, U priority, U value);
U rc_take(RcQueue *q);

#endif
