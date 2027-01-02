#ifndef GB_SNAPSHOT_H
#define GB_SNAPSHOT_H

// One forwarding map per call. The copied arrays double as a work list:
// install a forwarding entry before following edges, even for a self-loop.
typedef struct GbImage GbImage;
typedef struct { GbImage **bins, *pending; size_t used, size; } GbCopies;
typedef void (*GbWalk)(GbCopies *, void *);
struct GbImage {
    GbImage *link, *next;
    const void *source;
    GbArray array;
    size_t width;
    GbWalk visit;
};

static inline size_t gb_bin(const void *p, size_t n) {
    uintptr_t x=(uintptr_t)p >> 4;
    return (x ^ (x >> 11)) & (n-1);
}

static inline void gb_follow(GbCopies *s, GbArray *a, size_t width, GbWalk visit) {
    if (!a->size) return;
    if (s->used==s->size) {
        size_t n=s->size ? s->size*2 : 8;
        GbImage **bins=rc_vector(n,sizeof *bins);
        for (size_t i=0;i<s->size;++i) for (GbImage *p=s->bins[i],*next;p;p=next) {
            next=p->link;
            size_t b=gb_bin(p->source,n);
            p->link=bins[b]; bins[b]=p;
        }
        s->size=n; s->bins=bins;
    }
    GbImage **bin=&s->bins[gb_bin(a->data,s->size)];
    for (GbImage *p=*bin;p;p=p->link)
        if (p->source==a->data) { *a=p->array; return; }
    GbImage *p=alloc(sizeof *p);
    p->source=a->data;
    a->data=rc_vector(a->size,width);
    memcpy(a->data,p->source,width*a->size);
    p->array=*a; p->link=*bin; *bin=p; ++s->used;
    if (visit) {
        p->width=width; p->visit=visit;
        p->next=s->pending; s->pending=p;
    }
}

static inline void gb_snapshot(void *value, GbWalk root) {
    GbCopies s={0};
    root(&s,value);
    while (s.pending) {
        GbImage *p=s.pending;
        s.pending=p->next;
        for (U i=0;i<p->array.size;++i)
            p->visit(&s,(char *)p->array.data+i*p->width);
    }
}
#endif
