/* Standalone exercise generator. Only the 128 decimal observations leave
   the process. The grammar, memory and random choices are never printed. */
#include <errno.h>
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

enum { KEEP = 24, TRAIN = 12, ROWS = 128, MAX_OPS = 6, MAX_BINARY = 5 };
typedef struct { char text[MAX_OPS + MAX_BINARY + 2]; } Term;
typedef struct { Term op[KEEP]; unsigned n; } Library;
typedef struct { int x, y; } Point;
typedef int64_t I;

static uint64_t draw(uint64_t *state) {
    uint64_t z = (*state += UINT64_C(0x9e3779b97f4a7c15));
    z = (z ^ (z >> 30)) * UINT64_C(0xbf58476d1ce4e5b9);
    z = (z ^ (z >> 27)) * UINT64_C(0x94d049bb133111eb);
    return z ^ (z >> 31);
}

static int pick(uint64_t *state, int n) {
    return (int)(draw(state) % (unsigned)n);
}

/* Check the complete prefix spelling before any recursive evaluation.
   With at most six leaves of magnitude <= 28, every intermediate has
   magnitude <= 28^6. Unary absolute value does not change that bound. */
static int shape(const char *s, int *parameters) {
    int need = 1, binary = 0, ops = 0;
    *parameters = 0;
    for (; *s; ++s) {
        if (!need) return -1;
        if (strchr("xy01", *s)) {
            --need;
            *parameters |= (*s == 'x') | ((*s == 'y') << 1);
        } else if (*s == 'a') {
            ++ops;
        } else if (strchr("+-*mn", *s)) {
            ++need; ++binary; ++ops;
        } else return -1;
    }
    if (need) return -1;
    return binary <= MAX_BINARY && ops <= MAX_OPS ? ops : 0;
}

static int load(FILE *db, Library *lib) {
    char tag[5], formula[4097];
    unsigned rows, eligible = 0;
    if (fscanf(db, "%4s %*s %u", tag, &rows) != 2 || strcmp(tag, "GBK1")) return 0;
    for (unsigned i = 0; i < rows && eligible < KEEP; ++i) {
        unsigned long long support;
        if (fscanf(db, "%*s %*s %llu %*s %4096s", &support, formula) != 2) return 0;
        if (support < 2) continue;
        int params;
        int ops = shape(formula, &params);
        if (ops < 0) return 0;
        if (!params || !formula[1]) continue;
        ++eligible;
        if (ops) strcpy(lib->op[lib->n++].text, formula);
    }
    return !ferror(db);
}

static I value(const char **pc, I x, I y) {
    char op = *(*pc)++;
    if (op == 'x') return x;
    if (op == 'y') return y;
    if (op == '0' || op == '1') return op - '0';
    I a = value(pc, x, y);
    if (op == 'a') return a < 0 ? -a : a;
    I b = value(pc, x, y);
    switch (op) {
    case '+': return a + b;
    case '-': return a - b;
    case '*': return a * b;
    case 'm': return a > b ? a : b;
    default: return a < b ? a : b;
    }
}

static I apply(const Term *t, I x, I y) {
    const char *pc = t->text;
    return value(&pc, x, y);
}

/* A formal parameter is replaced consistently at all its occurrences. */
static int substitute(Term *out, const char *s, const char *x, const char *y) {
    size_t n = 0;
    for (; *s; ++s) {
        const char *part = *s == 'x' ? x : *s == 'y' ? y : s;
        size_t add = part == s ? 1 : strlen(part);
        if (n + add >= sizeof out->text) return 0;
        memcpy(out->text + n, part, add);
        n += add;
    }
    out->text[n] = 0;
    int params;
    return shape(out->text, &params) > 0;
}

static const char *argument(uint64_t *r, const char *original) {
    static const char *const options[] = {"x", "y", "0", "1", "ax", "ay", "+x1", "-y1"};
    return pick(r, 3) ? original : options[pick(r, 8)];
}

static Term primitive(uint64_t *r) {
    Term t = {{"+-*mn"[pick(r, 5)], 'x', 'y', 0}};
    return t;
}

static int propose(uint64_t *r, const Library *lib, int attempt, Term *out) {
    /* Try two remembered operators, then one. Even an empty or oversized
       library can start a course from the primitive grammar. */
    int used = attempt < 192 ? 2 : attempt < 320 ? 1 : 0;
    if (used > (int)lib->n) used = (int)lib->n;
    int i = used ? pick(r, (int)lib->n) : 0;
    Term a = used ? lib->op[i] : primitive(r);
    Term b = used < 2 ? primitive(r) :
             lib->op[(i + 1 + pick(r, (int)lib->n - 1)) % lib->n];
    Term right, left;
    const char *x = argument(r, "x");
    const char *y = argument(r, "y");
    if (!substitute(&right, b.text, x, y)) return 0;

    /* Parallel application and nested application use different contexts. */
    if (pick(r, 3) == 0) {
        int into_x = !strchr(a.text, 'y') || (strchr(a.text, 'x') && pick(r, 2));
        if (!substitute(&left, a.text, into_x ? right.text : "x",
                        into_x ? "y" : right.text)) return 0;
        strcpy(right.text, (const char *[]){"x", "y", "0", "1"}[pick(r, 4)]);
    } else {
        x = argument(r, "x");
        y = argument(r, "y");
        if (!substitute(&left, a.text, x, y)) return 0;
    }
    char join[] = {"+-*mn"[pick(r, 5)], 'x', 'y', 0};
    if (!substitute(out, join, left.text, right.text)) return 0;

    /* Mutate one operator without changing its arity, or wrap the result. */
    int mutation = pick(r, 4);
    if (mutation == 0) {
        size_t at = (size_t)pick(r, (int)strlen(out->text));
        if (strchr("+-*mn", out->text[at])) out->text[at] = "+-*mn"[pick(r, 5)];
    } else if (mutation == 1) {
        Term inner = *out;
        if (!substitute(out, "ax", inner.text, "y")) return 0;
    }
    int params;
    return shape(out->text, &params) >= 3 && params == 3;
}

/* Reject trivial rewrites on a fixed grid unrelated to either data split.
   Each admitted target has witnesses for both inputs and for a difference
   from each reusable operator. No external answer or solver is consulted. */
static int novel(const Term *t, const Library *lib) {
    static const int points[] = {-4, -1, 0, 1, 3};
    unsigned same = (1u << lib->n) - 1u;
    int uses_x = 0, uses_y = 0;
    for (int i = 0; i < 5; ++i) for (int j = 0; j < 5; ++j) {
        int x = points[i], y = points[j];
        I z = apply(t, x, y);
        uses_x |= z != apply(t, 0, y);
        uses_y |= z != apply(t, x, 0);
        for (unsigned k = 0; k < lib->n; ++k)
            if ((same >> k & 1u) && apply(&lib->op[k], x, y) != z) same &= ~(1u << k);
    }
    return uses_x && uses_y && !same;
}

/* Coordinate draws have independent random streams. The same seed gives
   identical inputs regardless of the library, retries or accepted formula. */
static void inputs(Point rows[ROWS], uint64_t train, uint64_t test) {
    unsigned char taken[57][57] = {{0}};
    for (int i = 0; i < 8; ++i) {
        int a = 1 + pick(&train, 5), b = 6 + pick(&train, 7);
        rows[i].x = ((i & 1) ? b : a) * ((i & 2) ? -1 : 1);
        rows[i].y = ((i & 1) ? a : b) * ((i & 4) ? -1 : 1);
    }
    int side = pick(&train, 2) ? -1 : 1;
    rows[8] = (Point){0, side * (2 + pick(&train, 4))};
    rows[9] = (Point){-side * (2 + pick(&train, 4)), 0};
    int diag = 1 + pick(&train, 12);
    rows[10] = (Point){diag, diag};
    rows[11] = (Point){-diag, diag};
    for (int i = TRAIN - 1; i > 0; --i) {
        int j = pick(&train, i + 1);
        Point temp = rows[i]; rows[i] = rows[j]; rows[j] = temp;
    }
    for (int i = 0; i < TRAIN; ++i) taken[rows[i].x+28][rows[i].y+28] = 1;
    for (int i = TRAIN; i < ROWS; ) {
        int x = pick(&test, 57) - 28;
        int y = pick(&test, 57) - 28;
        if (i < TRAIN + 16) {
            x = pick(&test, 55) - 27;
            y = ((i & 1) ? x : -x) + pick(&test, 3) - 1;
        } else if (i < TRAIN + 32) {
            if (i & 1) x = pick(&test, 3) - 1;
            else y = pick(&test, 3) - 1;
        }
        if (taken[x+28][y+28]) continue;
        taken[x+28][y+28] = 1;
        rows[i++] = (Point){x,y};
    }
}

int main(int argc, char **argv) {
    if (argc != 3) return 2;
    char *end;
    errno = 0;
    uint64_t seed = strtoull(argv[2], &end, 10);
    if (errno || end == argv[2] || *end) return 2;
    FILE *db = fopen(argv[1], "r");
    if (!db) return 2;
    Library lib = {0};
    int ok = load(db, &lib);
    if (fclose(db) || !ok) return 2;
    uint64_t r = seed ^ UINT64_C(0x755db88a7168fef3);
    Term exercise;
    int attempt = 0;
    for (; attempt < 640; ++attempt)
        if (propose(&r, &lib, attempt, &exercise) && novel(&exercise, &lib)) break;
    if (attempt == 640) return 1;
    Point rows[ROWS];
    inputs(rows, seed ^ UINT64_C(0x412602091ac29c03), seed ^ UINT64_C(0xc0bfa60d61d15033));
    for (int i = 0; i < ROWS; ++i) {
        I x = rows[i].x, y = rows[i].y;
        if (printf("%" PRId64 " %" PRId64 " %" PRId64 "\n", x, y, apply(&exercise, x, y)) < 0)
            return 1;
    }
    return fflush(stdout) != 0;
}
