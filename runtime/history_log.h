#ifndef GB_HISTORY_LOG_H
#define GB_HISTORY_LOG_H
// Register the log once, at the lexical birth of its watch. Enlarging the
// payload must not cause unrelated allocations in an inner loop to escape.
typedef struct { U *data; U capacity; } GbHistoryLog;
static inline void gb_log_free(void *ptr) {
    free(((GbHistoryLog *)ptr)->data);
}
static inline GbHistoryLog *gb_log_new(void) {
    GbHistoryLog *h=alloc(sizeof *h);
    h->capacity=0;h->data=NULL;
    rc_on_release(gb_log_free,h);
    return h;
}
static inline U *gb_log_push(GbHistoryLog *h,U *length,size_t words) {
    if(*length==h->capacity) {
        U old=h->capacity;
        if(old==UINT32_MAX)fail("history limit");
        U cap=!old ? 8u : old>UINT32_MAX/2 ? UINT32_MAX : old*2u;
        if(cap>SIZE_MAX/sizeof(U)/words)fail("history size overflow");
        void *data=realloc(h->data,sizeof(U)*words*cap);
        if(!data)fail("history allocation failed");
        h->data=data;h->capacity=cap;
    }
    return h->data+words*(*length)++;
}
#endif
