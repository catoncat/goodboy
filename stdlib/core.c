#include "goodboy.h"

// One lifetime per request. Blocks are kept for later requests, but previously
// used bytes are zeroed before reuse. No per-object allocator metadata.
typedef struct Block {
    struct Block *next;
    size_t cap, used;
    size_t reserved;
    B data[];
} Block;
static Block *pool, *current;

_Noreturn void fail(const char *message) {
    fprintf(stderr, "goodboy: %s\n", message);
    exit(2);
}

void *alloc(size_t bytes) {
    if (bytes > SIZE_MAX - 64) fail("allocation overflow");
    size_t n = bytes ? (bytes + 15) & ~(size_t)15 : 16;
    Block *b = current;
    if (!b || n > b->cap - b->used) {
        Block **slot = b ? &b->next : &pool;
        while (*slot && (*slot)->cap < n) slot = &(*slot)->next;
        if (!*slot) {
            size_t capacity = n > 65536 ? n : 65536;
            *slot = calloc(1, sizeof(Block) + capacity);
            if (!*slot) fail("allocation failed");
            (*slot)->cap = capacity;
        }
        current = b = *slot;
    }
    B *start = b->data + b->used;
    b->used += n;
    return start;
}

void *rc_vector(size_t n, size_t width) {
    if (n > SIZE_MAX / width) fail("vector length overflow");
    return alloc(n * width);
}

// Finalizers run in reverse registration order while their storage is live.
// Only the runtime registers them. A finalizer must not allocate or reenter.
typedef struct Cleanup { struct Cleanup *prev; void (*fn)(void *); void *value; } Cleanup;
static Cleanup *pending;
void rc_on_release(void (*cleanup)(void *),void *value) {
    Cleanup *c=alloc(sizeof *c);
    *c=(Cleanup){pending,cleanup,value};
    pending=c;
}
static void release_to(void *stop) {
    while (pending!=stop) {
        Cleanup *c=pending;
        pending=c->prev;
        c->fn(c->value);
    }
}

// Keep a trial's blocks alive until the caller has copied out its result.
// Neither an inner rewind nor an inner finalizer can touch the parent pool.
RcParent rc_enter_trial(void) {
    RcParent parent={pool,current,pending};
    pool=current=NULL;
    pending=NULL;
    return parent;
}
void *rc_leave_trial(RcParent parent) {
    release_to(NULL);
    Block *retired=pool;
    pool=parent.pool;
    current=parent.current;
    pending=parent.cleanup;
    return retired;
}
void rc_free_trial(void *storage) {
    for (Block *b=storage,*next;b;b=next) {
        next=b->next;
        free(b);
    }
}
void rc_reset(void) {
    release_to(NULL);
    for (Block *b = pool; b; b = b->next) {
        memset(b->data, 0, b->used);
        b->used = 0;
    }
    current = pool;
}

// Restore a compiler-owned region. Older values must stay alive, while
// subsequent zero-initialized allocations must never see the previous lap.
RcMark rc_mark(void) {
    return (RcMark){current,current ? current->used : 0,pending};
}
void rc_rewind(RcMark mark) {
    release_to(mark.cleanup);
    Block *first=mark.block ? mark.block : pool;
    if (!first) return;
    for (Block *b=first; b; b=b->next) {
        size_t keep=b==first ? mark.used : 0;
        if (keep>b->used) fail("invalid region");
        memset(b->data+keep,0,b->used-keep);
        b->used=keep;
        if (b==current) break;
        // A larger allocation can pass over several now-empty blocks.
        // Keep the blocks this lap actually needed, not every past size.
        // Only the first block can hold a surviving outer checkpoint here.
        while (b->next && b->next!=current && !b->next->used) {
            Block *skip=b->next;
            b->next=skip->next;
            free(skip);
        }
    }
    current=first;
}

U fnv(const void *data, size_t n) {
    const B *p = data;
    U h = 2166136261u;
    for (size_t i = 0; i < n; ++i) h = (h ^ p[i]) * 16777619u;
    return h;
}

static void reserve(Buf *b, U n) {
    if (n >= UINT32_MAX - b->n) fail("buffer overflow");
    U need = b->n + n + 1;
    if (need <= b->cap) return;
    U capacity = b->cap ? b->cap : 64;
    while (capacity < need) capacity = capacity > UINT32_MAX/2 ? need : capacity * 2;
    char *p = alloc(capacity);
    if (b->n) memcpy(p, b->s, b->n);
    b->s = p;
    b->cap = capacity;
}
void append(Buf *b, const void *data, U n) {
    reserve(b, n);
    if (n) memmove(b->s + b->n, data, n);
    b->n += n;
    b->s[b->n] = 0;
}
void add(Buf *b, const char *text) { append(b, text, (U)strlen(text)); }
void put(Buf *b, char c) {
    reserve(b, 1);
    b->s[b->n++] = c;
    b->s[b->n] = 0;
}
void number(Buf *b, U value) {
    char digits[10];
    U n = 10;
    do { digits[--n] = '0' + value % 10; } while ((value /= 10));
    append(b, digits + n, 10 - n);
}
