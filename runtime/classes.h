#ifndef GOODBOY_CLASSES_H
#define GOODBOY_CLASSES_H
#include "checked_runtime.h"

// Class numbers follow first occurrence. Matching signatures always get
// compared in full. The hash only chooses where to start looking.
typedef struct {
    U n, width, count;
    U *id, *rep, *edge;
} GbClasses;

static inline GbClasses gb_classes_start(GbArray colors,U width) {
    U n=colors.size;
    if (width && n>UINT32_MAX/width) fail("transition table too large");
    GbClasses s={n,width,0,rc_vector(n,sizeof(U)),rc_vector(n,sizeof(U)),
                 rc_vector(n*width,sizeof(U))};
    if (n) memcpy(s.id,colors.data,(size_t)n*sizeof(U));
    return s;
}

static inline void gb_classes_edge(GbClasses *s,U i,U a,U next) {
    if (next>=s->n) fail("transition outside the state set");
    s->edge[i*s->width+a]=next;
}

static inline void gb_classes_finish(GbClasses *s) {
    U n=s->n, m=s->width;
    if (!n) return;
    RcMark mark=rc_mark();
    size_t cap=2*(size_t)n+1;
    U *slots=rc_vector(cap,sizeof(U)), *old=s->id, *next=rc_vector(n,sizeof(U));
    for (;;) {
        // Equal signatures agree now and on one more step than before.
        U count=0;
        memset(slots,0,cap*sizeof(U));
        for (U i=0;i<n;++i) {
            const U *row=s->edge+i*m;
            U h=old[i];
            for (U a=0;a<m;++a) h=(h^old[row[a]])*16777619u;
            size_t b=h%cap;
            while (slots[b]) {
                U r=s->rep[slots[b]-1];
                if (old[i]==old[r]) {
                    U a=0;
                    while (a<m && old[row[a]]==old[s->edge[r*m+a]]) ++a;
                    if (a==m) break;
                }
                if (++b==cap) b=0;
            }
            if (!slots[b]) { s->rep[count]=i; slots[b]=++count; }
            next[i]=slots[b]-1;
        }
        U *prev=old; old=next; next=prev;
        // Partitions can only split. A stable count proves a fixed point.
        if (count==s->count || count==n) { s->count=count; break; }
        s->count=count;
    }
    if (old!=s->id) memcpy(s->id,old,(size_t)n*sizeof(U));
    rc_rewind(mark);
    // rep[g] >= g, so compacting in increasing order keeps future rows intact.
    for (U g=0;g<s->count;++g)
        for (U a=0;a<m;++a)
            s->edge[g*m+a]=s->id[s->edge[s->rep[g]*m+a]];
}
#endif
