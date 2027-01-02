// Storage sizing from a signed meter trace, with freely chosen initial
// charge. A capacity is feasible when a vertical translation of the whole
// running energy curve fits inside [0, capacity]. Include the empty prefix.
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

typedef struct {
    int64_t count, net, low, high;
} Trace;

typedef struct {
    char id[33];
    Trace trace;
    size_t next;
} Entry;

enum { BUCKETS = 8192, LIMIT = 1000 };
static Entry *entries;
static size_t used, capacity, heads[BUCKETS];
static uint64_t sequence;
static FILE *entropy, *audit;
static int blind;

static _Noreturn void fail(void) {
    fputs("unknown: invalid request or I/O failure\n", stderr);
    exit(2);
}

static uint64_t hash(const char *s) {
    uint64_t h = UINT64_C(14695981039346656037);
    while (*s) h = (h ^ (unsigned char)*s++) * UINT64_C(1099511628211);
    return h;
}

static int draw(unsigned limit) {
    sequence = sequence * UINT64_C(6364136223846793005) + UINT64_C(1442695040888963407);
    return (int)((sequence >> 32) % limit);
}

static void append(Trace *t, int x) {
    if (t->count >= INT64_MAX / LIMIT) fail();
    ++t->count;
    t->net += x;
    if (t->net < t->low) t->low = t->net;
    if (t->net > t->high) t->high = t->net;
}

static Trace initial(void) {
    Trace t = {0};
    if (!blind) {
        int n = 1 + draw(30);
        for (int i = 0; i < n; ++i) append(&t, draw(177) - 88);
    } else {
        // Longer regulated cycles. Follow a moving set point, at a limited
        // rate, rather than starting with independent increments.
        int n = 129 + draw(9872);
        int amplitude = 220 + draw(1601);
        int target = 0;
        for (int i = 0; i < n; ++i) {
            if (i % 7 == 0) target = draw(2 * amplitude + 1) - amplitude;
            int ramp = 32 + draw(151);
            int gap = target - (int)t.net;
            append(&t, gap > ramp ? ramp : gap < -ramp ? -ramp : gap);
        }
    }
    return t;
}

static const Trace *lookup(const char *id) {
    for (size_t link = heads[hash(id) % BUCKETS]; link; link = entries[link - 1].next) {
        Entry *e = &entries[link - 1];
        if (!strcmp(e->id, id)) return &e->trace;
    }
    return NULL;
}

static void issue(Trace trace) {
    if (used == capacity) {
        if (capacity > SIZE_MAX / (2 * sizeof *entries)) fail();
        capacity = capacity ? 2 * capacity : 128;
        Entry *more = realloc(entries, capacity * sizeof *entries);
        if (!more) fail();
        entries = more;
    }
    Entry *e = &entries[used];
    static const char hex[] = "0123456789abcdef";
    do {
        unsigned char bytes[16];
        if (fread(bytes, 1, sizeof bytes, entropy) != sizeof bytes) fail();
        for (size_t i = 0; i < sizeof bytes; ++i) {
            e->id[2*i] = hex[bytes[i] >> 4];
            e->id[2*i+1] = hex[bytes[i] & 15];
        }
        e->id[32] = 0;
    } while (lookup(e->id));
    size_t bucket = hash(e->id) % BUCKETS;
    e->trace = trace;
    e->next = heads[bucket];
    heads[bucket] = ++used;
    int64_t amount = trace.high - trace.low;
    if (audit && (fprintf(audit, "%s %" PRId64 " %" PRId64 " 1\n",
                          e->id, trace.count, amount) < 0 || fflush(audit))) fail();
    if (printf("%s %" PRId64 " 1\n", e->id, amount) < 0 || fflush(stdout)) fail();
}

static void request(char *line) {
    const char *sep = " \t\r\n";
    char *cmd = strtok(line, sep);
    if (!cmd) fail();
    if (!strcmp(cmd, "S")) {
        if (strtok(NULL, sep)) fail();
        issue(initial());
        return;
    }
    if (strcmp(cmd, "A")) fail();
    char *id = strtok(NULL, sep);
    char *arg = strtok(NULL, sep);
    if (!id || strlen(id) != 32 || !arg || strtok(NULL, sep)) fail();
    char *end;
    errno = 0;
    long delta = strtol(arg, &end, 10);
    if (errno || *end || end == arg || delta < -LIMIT || delta > LIMIT) fail();
    const Trace *old = lookup(id);
    if (!old) fail();
    Trace child = *old;
    append(&child, (int)delta);
    issue(child);
}

static FILE *private_log(const char *path) {
    int fd = open(path, O_CREAT | O_WRONLY | O_NOFOLLOW, 0600);
    struct stat st;
    if (fd < 0 || fstat(fd, &st) || !S_ISREG(st.st_mode) || st.st_nlink != 1 ||
        fchmod(fd, 0600) || ftruncate(fd, 0)) fail();
    FILE *out = fdopen(fd, "w");
    if (!out) fail();
    return out;
}

int main(int argc, char **argv) {
    if ((argc != 4 && argc != 5) || strcmp(argv[1], "unknown")) fail();
    blind = !strcmp(argv[2], "blind");
    if (!blind && strcmp(argv[2], "train")) fail();
    sequence = hash(argv[3]) ^ (hash(argv[2]) << 1);
    entropy = fopen("/dev/urandom", "rb");
    if (!entropy) fail();
    if (argc == 5) audit = private_log(argv[4]);
    char line[160];
    while (fgets(line, sizeof line, stdin)) {
        if (!strchr(line, '\n') && !feof(stdin)) fail();
        request(line);
    }
    if (ferror(stdin) || (audit && fclose(audit)) || fclose(entropy)) fail();
    free(entries);
    return 0;
}
