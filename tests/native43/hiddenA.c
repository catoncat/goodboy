/*
 * Best single payout from a loyalty calendar. Each day earns 1 to 4
 * points at close, cyclically by code. On days 4 through 7 a member
 * may convert the opening balance once, at 4, 8, 12 or 16 tokens per
 * point. On a strictly later day 8 or 9 the member can redeem the
 * tokens once at 8 or 16 cents each. Unconverted points have no cash
 * value. Return the maximum payout in cents, or zero if unavailable.
 */
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>

enum { LIMIT = 4096 };

static uint32_t payout(const unsigned char *days, size_t n) {
    static const uint32_t earned[] = {1, 2, 3, 4, 1, 2, 3, 4, 1, 2};
    static const uint32_t tokens[] = {0, 0, 0, 0, 4, 8, 12, 16, 0, 0};
    uint32_t balance = 0, best = 0, cents = 0;
    for (size_t i = 0; i < n; ++i) balance += earned[days[i]];
    /* Visit conversion dates backwards. Balance is the opening balance,
       and cents is the best redemption rate strictly to their right. */
    while (n) {
        unsigned d = days[--n];
        balance -= earned[d];
        uint32_t value = balance * tokens[d] * cents;
        if (best < value) best = value;
        if (d == 9) cents = 16;
        if (d == 8 && cents == 0) cents = 8;
    }
    return best;
}

int main(void) {
    unsigned char days[LIMIT];
    char line[LIMIT + 3];
    while (fgets(line, sizeof line, stdin)) {
        size_t n = 0;
        for (const char *p = line; *p && *p != '\n' && *p != '\r'; ++p) {
            if (*p == '-') {
                if (n) --n;
            } else if (*p == '?') {
                printf("%" PRIu32 "\n", payout(days, n));
            } else if (*p >= '0' && *p <= '9' && n < LIMIT) {
                days[n++] = (unsigned char)(*p - '0');
            } else {
                return 1;
            }
        }
        printf("%" PRIu32 "\n", payout(days, n));
    }
    return ferror(stdin) ? 1 : 0;
}
