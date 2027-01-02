#ifndef GB_SNAPSHOT_H
#define GB_SNAPSHOT_H

// One forwarding map per call. The copied arrays double as a work list:
// install a forwarding entry before following edges, even for a self-loop.
typedef struct GbImage GbImage;
typedef struct { GbImage **bins, *pending; size_t used, size; bool export_text; } GbCopies;
typedef void (*GbWalk)(GbCopies *, void *);
struct GbImage {
    GbImage *link, *next;
    const void *source;
    GbArray array;
    size_t width;
    GbWalk visit;
};

static inline size_t gb_bin(const void *p, U length, size_t n) {
    uintptr_t x=((uintptr_t)p >> 4) ^ length;
    return (x ^ (x >> 11)) & (n-1);
}

static inline void gb_follow(GbCopies *s, GbArray *a, size_t width, GbWalk visit) {
    if (!a->size) { a->data=NULL; return; }
    if (s->used==s->size) {
        size_t n=s->size ? s->size*2 : 8;
        GbImage **bins=rc_vector(n,sizeof *bins);
        for (size_t i=0;i<s->size;++i) for (GbImage *p=s->bins[i],*next;p;p=next) {
            next=p->link;
            size_t b=gb_bin(p->source,p->array.size,n);
            p->link=bins[b]; bins[b]=p;
        }
        s->size=n; s->bins=bins;
    }
    GbImage **bin=&s->bins[gb_bin(a->data,a->size,s->size)];
    for (GbImage *p=*bin;p;p=p->link)
        if (p->source==a->data && p->width==width && p->array.size==a->size) {
            *a=p->array;
            return;
        }
    GbImage *p=alloc(sizeof *p);
    p->source=a->data;
    a->data=rc_vector(a->size,width);
    memcpy(a->data,p->source,width*a->size);
    p->array=*a; p->width=width; p->link=*bin; *bin=p; ++s->used;
    if (visit) {
        p->visit=visit;
        p->next=s->pending; s->pending=p;
    }
}

static inline void gb_copy_text(GbCopies *s, void *value) {
    if (!s->export_text) return;
    GbStr *v=value;
    if (!v->len) { v->data=""; return; }
    // The same view may occur in many fields. Two slices that share a
    // start address but have different lengths must stay distinguishable.
    GbArray bytes={(void *)v->data,gb_length(*v)};
    gb_follow(s,&bytes,1,NULL);
    v->data=bytes.data;
}

static inline void gb_copies_finish(GbCopies *s) {
    while (s->pending) {
        GbImage *p=s->pending;
        s->pending=p->next;
        for (U i=0;i<p->array.size;++i)
            p->visit(s,(char *)p->array.data+i*p->width);
    }
}

static inline void gb_snapshot(void *value, GbWalk root) {
    GbCopies s={0};
    root(&s,value);
    gb_copies_finish(&s);
}

static inline void gb_export_trial(void *value, GbWalk root) {
    GbCopies s={.export_text=true};
    root(&s,value);
    gb_copies_finish(&s);
}
#endif
