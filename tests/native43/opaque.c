#if defined(__APPLE__)
#define _DARWIN_C_SOURCE
#endif
#define _POSIX_C_SOURCE 200809L
#include <errno.h>
#include <fcntl.h>
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>

enum { WINDOW = 11, MAX_BATCH = 64, LIMIT = 1000 };
typedef struct {
    int64_t count, sum;
    int ring[WINDOW];
} Snapshot;
typedef struct {
    char token[33];
    Snapshot value;
} Entry;

static int sliding, blind;
static FILE *entropy, *audit;
static Entry *table;
static size_t capacity, used;
static uint64_t seed;

static void fail(void) {
    fputs("protocol or I/O error\n", stderr);
    exit(2);
}

static uint64_t hash(const char *s) {
    uint64_t v = UINT64_C(14695981039346656037);
    while (*s) v = (v ^ (unsigned char)*s++) * UINT64_C(1099511628211);
    return v;
}

/* Reproducible data generation. Token bytes never come from this stream. */
static unsigned draw(unsigned bound) {
    uint64_t z = (seed += UINT64_C(0x9e3779b97f4a7c15));
    z = (z ^ (z >> 30)) * UINT64_C(0xbf58476d1ce4e5b9);
    z = (z ^ (z >> 27)) * UINT64_C(0x94d049bb133111eb);
    return (unsigned)((z ^ (z >> 31)) % bound);
}

static int between(int lo, int hi) {
    return lo + (int)draw((unsigned)(hi - lo + 1));
}

static int64_t gcd(int64_t a, int64_t b) {
    while (b) {
        int64_t rest = a % b;
        a = b;
        b = rest;
    }
    return a;
}

static void append(Snapshot *s, int x) {
    if (s->count >= INT64_MAX / LIMIT) fail();
    if (sliding) {
        int at = (int)(s->count % WINDOW);
        if (s->count >= WINDOW) s->sum -= s->ring[at];
        s->ring[at] = x;
    }
    s->sum += x;
    ++s->count;
}

static int length(void) {
    if (blind) return between(129, 10000);
    return between(sliding ? WINDOW : 1, 30);
}

/* Every history is built from individual in-range observations. A prescribed
   total restricts the next draw only enough to keep the remaining sum feasible. */
static Snapshot history(int n, int fixed, int target, const int *suffix) {
    Snapshot s = {0};
    for (int i = 0; i < n; ++i) {
        int x;
        if (suffix && i >= n - WINDOW) {
            x = suffix[i - (n - WINDOW)];
        } else if (fixed) {
            int room = (n - i - 1) * LIMIT;
            int lo = target - room, hi = target + room;
            x = between(lo < -LIMIT ? -LIMIT : lo, hi > LIMIT ? LIMIT : hi);
            target -= x;
        } else {
            x = between(-LIMIT, LIMIT);
        }
        append(&s, x);
    }
    return s;
}

static void paired(Snapshot *a, Snapshot *b, int index) {
    int n = length(), m;
    do m = length(); while (m == n);
    if (!sliding) {
        int d = (int)gcd(n, m);
        int p = between(1, d * (blind ? 20 : 90));
        if (index % 2 == 0) p = -p;
        *a = history(n, 1, p * (n / d), NULL);
        *b = history(m, 1, p * (m / d), NULL);
        return;
    }

    /* Some equal observations diverge on the first extension. Others
       agree under every two-extension experiment, but diverge later. */
    int left[WINDOW], right[WINDOW], sum;
    int at = index % 2 ? 2 : 0;
    do {
        sum = 0;
        for (int i = 0; i < WINDOW; ++i) {
            left[i] = between(-LIMIT, LIMIT);
            sum += left[i];
        }
    } while (left[at] == left[at + 1] || (index == 0 && sum >= 0) ||
             (index == 1 && sum <= 0));

    for (int attempt = 0; ; ++attempt) {
        if (attempt == 128) {
            memcpy(right, left, sizeof left);
            right[at] = left[at + 1];
            right[at + 1] = left[at];
            break;
        }
        int remaining = sum;
        for (int i = 0; i < WINDOW - 1; ++i) {
            right[i] = i < at ? left[i] : between(-LIMIT, LIMIT);
            remaining -= right[i];
        }
        if (right[at] != left[at] && remaining >= -LIMIT && remaining <= LIMIT) {
            right[WINDOW - 1] = remaining;
            break;
        }
    }
    *a = history(n, 0, 0, left);
    *b = history(m, 0, 0, right);
}

static Snapshot initial(void) {
    static Snapshot pool[MAX_BATCH];
    static int remaining;
    if (!remaining) {
        int size = blind ? 40 : MAX_BATCH;
        int pairs = size / 6 + between(0, size / 10);
        for (int i = 0; i < pairs; ++i) paired(&pool[2*i], &pool[2*i+1], i);
        for (int i = 2 * pairs; i < size; ++i)
            pool[i] = history(length(), 0, 0, NULL);
        for (int i = size - 1; i > 0; --i) {
            int j = between(0, i);
            Snapshot tmp = pool[j];
            pool[j] = pool[i];
            pool[i] = tmp;
        }
        remaining = size;
    }
    return pool[--remaining];
}

static Entry *find(const char *token) {
    size_t i = (size_t)hash(token) & (capacity - 1);
    while (table[i].token[0] && strcmp(table[i].token, token))
        i = (i + 1) & (capacity - 1);
    return table + i;
}

static void grow(void) {
    Entry *previous = table;
    size_t old = capacity;
    if (old > SIZE_MAX / (2 * sizeof *table)) fail();
    capacity = old ? 2 * old : 256;
    table = calloc(capacity, sizeof *table);
    if (!table) fail();
    for (size_t i = 0; i < old; ++i)
        if (previous[i].token[0]) *find(previous[i].token) = previous[i];
    free(previous);
}

static void issue(Snapshot s) {
    static const char hex[] = "0123456789abcdef";
    if (used >= capacity / 2) grow();
    char token[33] = {0};
    Entry *e;
    do {
        unsigned char raw[16];
        if (fread(raw, 1, sizeof raw, entropy) != sizeof raw) fail();
        for (size_t i = 0; i < sizeof raw; ++i) {
            token[2*i] = hex[raw[i] >> 4];
            token[2*i+1] = hex[raw[i] & 15];
        }
        e = find(token);
    } while (e->token[0]);
    memcpy(e->token, token, sizeof token);
    e->value = s;
    ++used;

    int64_t width = sliding && s.count > WINDOW ? WINDOW : s.count;
    int64_t g = gcd(s.sum < 0 ? -s.sum : s.sum, width);
    int64_t num = s.sum / g, den = width / g;
    if (audit) {
        if (fprintf(audit, "%s %" PRId64 " %" PRId64 " %" PRId64 "\n",
                    token, s.count, num, den) < 0 || fflush(audit)) fail();
    }
    if (printf("%s %" PRId64 " %" PRId64 "\n", token, num, den) < 0 ||
        fflush(stdout)) fail();
}

static void request(char *line) {
    const char *sep = " \t\r\n";
    char *op = strtok(line, sep);
    if (!op) fail();
    if (!strcmp(op, "S")) {
        if (strtok(NULL, sep)) fail();
        issue(initial());
        return;
    }
    if (strcmp(op, "A") || !capacity) fail();
    char *id = strtok(NULL, sep);
    char *arg = strtok(NULL, sep);
    if (!id || strlen(id) != 32 || !arg || strtok(NULL, sep)) fail();
    char *end;
    errno = 0;
    long x = strtol(arg, &end, 10);
    if (errno || end == arg || *end || x < -LIMIT || x > LIMIT) fail();
    Entry *old = find(id);
    if (!old->token[0]) fail();
    Snapshot child = old->value;
    append(&child, (int)x);
    issue(child);
}

static FILE *private_log(const char *path) {
    int fd = open(path, O_CREAT | O_WRONLY | O_NOFOLLOW, 0600);
    struct stat st;
    if (fd < 0 || fstat(fd, &st) || !S_ISREG(st.st_mode) || st.st_nlink != 1 ||
        fchmod(fd, 0600) || ftruncate(fd, 0)) fail();
    FILE *f = fdopen(fd, "w");
    if (!f) fail();
    return f;
}

int main(int argc, char **argv) {
    if (argc != 4 && argc != 5) fail();
    sliding = !strcmp(argv[1], "window");
    blind = !strcmp(argv[2], "blind");
    if ((!sliding && strcmp(argv[1], "mean")) ||
        (!blind && strcmp(argv[2], "train"))) fail();
    seed = hash(argv[1]) ^ (hash(argv[2]) << 1) ^ (hash(argv[3]) << 2);
    entropy = fopen("/dev/urandom", "rb");
    if (!entropy) fail();
    if (argc == 5) audit = private_log(argv[4]);
    char line[160];
    while (fgets(line, sizeof line, stdin)) {
        if (!strchr(line, '\n') && !feof(stdin)) fail();
        request(line);
    }
    if (ferror(stdin) || (audit && fclose(audit)) || fclose(entropy)) fail();
    free(table);
    return 0;
}
