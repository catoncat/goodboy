// Keep the stock fused counter for known domains. Unknown domains can
// become provably wide and mixed after a prefix of the producer.
#define RC_PROVEN_BODY(index, result, ...) do { \
    if (__ra_pr_n < 256 || (__ra_pr_width && __ra_pr_width<=RC_RANK_MAX_BINS)) { \
        GB_ORIGINAL_BODY(index, result, __VA_ARGS__); \
    } else { \
        for (uint32_t index=0;index<64;index++) { \
            RC_PROVEN_PRODUCE(index, result, __VA_ARGS__); \
        } \
        GBWork __ra_pr_work; \
        if (gb_begin(&__ra_pr_work,__ra_pr_keys,__ra_pr_n,GB_HOW)) { \
            for (uint32_t index=64;index<__ra_pr_n;index++) { \
                RC_PROVEN_PRODUCE(index, result, __VA_ARGS__); \
                gb_accept(&__ra_pr_work,__ra_pr_keys,index,result,GB_HOW); \
            } \
            gb_done(&__ra_pr_work,__ra_pr_keys,__ra_pr_n,__ra_pr_ids,__ra_pr_reverse,GB_HOW); \
        } else { \
            for (uint32_t index=64;index<__ra_pr_n;index++) { \
                RC_PROVEN_PRODUCE(index, result, __VA_ARGS__); \
            } \
            rc_order(__ra_pr_keys,__ra_pr_n,__ra_pr_ids,__ra_pr_reverse,RC_ORDER_AUTO); \
        } \
    } \
} while(0)
