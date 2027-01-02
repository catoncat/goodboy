/* judge PREFIX < cases
 * 0: all 128 examples match. 1: first disagreement, one-based line number.
 * 2: malformed input or an expression outside the int64 evaluation domain.
 */
#include <ctype.h>
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

enum { MAX_EXPR = 95, ROWS = 128 };

/* Scan the prefix expression from right to left. For a binary operation
 * the top of the stack is its left operand. */
static int evaluate(const char *expr, size_t len, int64_t x, int64_t y, int64_t *answer) {
    int64_t stack[MAX_EXPR];
    size_t n = 0;
    while (len) {
        char op = expr[--len];
        switch (op) {
        case 'x': stack[n++] = x; continue;
        case 'y': stack[n++] = y; continue;
        case '0': case '1': stack[n++] = op - '0'; continue;
        case 'a':
            if (!n || stack[n-1] == INT64_MIN) return 0;
            if (stack[n-1] < 0) stack[n-1] = -stack[n-1];
            continue;
        }
        if (n < 2) return 0;
        --n;
        int64_t left = stack[n], right = stack[n-1];
        switch (op) {
        case '+':
            if ((right > 0 && left > INT64_MAX - right) ||
                (right < 0 && left < INT64_MIN - right)) return 0;
            stack[n-1] = left + right;
            break;
        case '-':
            if ((right > 0 && left < INT64_MIN + right) ||
                (right < 0 && left > INT64_MAX + right)) return 0;
            stack[n-1] = left - right;
            break;
        case '*':
            if (left > 0 && (right > INT64_MAX / left || right < INT64_MIN / left)) return 0;
            if (left < 0 && ((right > 0 && left < INT64_MIN / right) ||
                             (right < 0 && left < INT64_MAX / right))) return 0;
            stack[n-1] = left * right;
            break;
        case 'm': stack[n-1] = left > right ? left : right; break;
        case 'n': stack[n-1] = left < right ? left : right; break;
        default: return 0;
        }
    }
    if (n != 1) return 0;
    *answer = stack[0];
    return 1;
}

/* Never read through a newline to complete a missing field. Check each
 * digit before accumulation so even an arbitrarily long token is safe. */
static int field(int *c, int64_t *dst) {
    while (*c != '\n' && isspace(*c)) *c = getchar();
    int negative = *c == '-';
    if (negative || *c == '+') *c = getchar();
    if (!isdigit(*c)) return 0;
    uint64_t magnitude = 0, limit = (uint64_t)INT64_MAX + (unsigned)negative;
    do {
        unsigned digit = (unsigned)(*c - '0');
        if (magnitude > (limit - digit) / 10) return 0;
        magnitude = magnitude * 10 + digit;
        *c = getchar();
    } while (isdigit(*c));
    if (*c != EOF && !isspace(*c)) return 0;
    if (negative && magnitude == limit) *dst = INT64_MIN;
    else *dst = negative ? -(int64_t)magnitude : (int64_t)magnitude;
    return 1;
}

int main(int argc, char **argv) {
    if (argc != 2) return 2;
    size_t len = strlen(argv[1]);
    if (!len || len > MAX_EXPR) return 2;
    int c = getchar();
    for (int row = 1; row <= ROWS; ++row) {
        int64_t x, y, truth, prediction;
        if (!field(&c, &x) || !field(&c, &y) || !field(&c, &truth)) return 2;
        while (c != '\n' && isspace(c)) c = getchar();
        if ((c != '\n' && c != EOF) || ferror(stdin)) return 2;
        if (!evaluate(argv[1], len, x, y, &prediction)) return 2;
        if (prediction != truth) {
            printf("%d %" PRId64 " %" PRId64 " %" PRId64 " %" PRId64 "\n",
                   row, x, y, prediction, truth);
            return 1;
        }
        if (c == '\n') c = getchar();
    }
    if (c != EOF || ferror(stdin)) return 2;
    puts("ok");
    return 0;
}
