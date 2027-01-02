// Completed handling units at a dispatch and returns depot. Positive scans
// feed 36-piece outbound cases. Negative scans feed 48-piece returns totes.
// The two packing lines may not mix goods. Only sealed units are counted.
#ifdef __APPLE__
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
    int64_t count, sealed;
    int loose[2];
} Ledger;

typedef struct {
    Ledger ledger;
    char token[33];
    size_t chain;
} Snapshot;

enum { BUCKETS = 4096 };
static size_t links[BUCKETS], used, space;
static Snapshot *items;
static uint64_t rng;
static FILE *entropy, *audit;
static int blind;

static _Noreturn void fail(void) {
    fputs("final: invalid request or I/O failure\n", stderr);
    exit(2);
}

static uint64_t hash(const char *s) {
    uint64_t h = UINT64_C(14695981039346656037);
    while (*s) h = (h ^ (unsigned char)*s++) * UINT64_C(1099511628211);
    return h;
}

static int draw(unsigned limit) {
    rng = rng * UINT64_C(6364136223846793005) + UINT64_C(1442695040888963407);
    return (int)((rng >> 32) % limit);
}

static void post(Ledger *book, int x) {
    int line = x < 0;
    int pack = line ? 48 : 36;
    int units = book->loose[line] + (line ? -x : x);
    int finished = units / pack;
    if (book->count == INT64_MAX || book->sealed > INT64_MAX - finished) fail();
    ++book->count;
    book->loose[line] = units % pack;
    book->sealed += finished;
}

static Ledger initial(void) {
    Ledger book = {0};
    if (!blind) {
        int scans = 1 + draw(30);
        for (int i = 0; i < scans; ++i) {
            int amount = 1 + draw(55);
            post(&book, draw(4) == 0 ? -amount : amount);
        }
    } else {
        // Wholesale manifests and reverse-logistics collections arrive in
        // separate batches. Some lines are cartons, others are loose pieces.
        int scans = 129 + draw(9872);
        while (scans > 0) {
            int sign = draw(3) == 0 ? -1 : 1;
            int batch = 4 + draw(43);
            if (batch > scans) batch = scans;
            for (int i = 0; i < batch; ++i) {
                int amount = draw(3) ? (1 + draw(80)) * 12 : 1 + draw(1000);
                post(&book, sign * amount);
            }
            scans -= batch;
        }
    }
    return book;
}

static const Ledger *lookup(const char *token) {
    size_t i = links[hash(token) % BUCKETS];
    while (i) {
        const Snapshot *s = &items[i - 1];
        if (!strcmp(token, s->token)) return &s->ledger;
        i = s->chain;
    }
    return NULL;
}

static void issue(Ledger value) {
    if (used == space) {
        if (space > SIZE_MAX / sizeof *items / 2) fail();
        space = space ? space * 2 : 128;
        Snapshot *more = realloc(items, space * sizeof *items);
        if (!more) fail();
        items = more;
    }
    Snapshot *s = &items[used];
    static const char hex[] = "0123456789abcdef";
    do {
        unsigned char bytes[16];
        if (fread(bytes, 1, sizeof bytes, entropy) != sizeof bytes) fail();
        for (size_t i = 0; i < sizeof bytes; ++i) {
            s->token[2*i] = hex[bytes[i] >> 4];
            s->token[2*i + 1] = hex[bytes[i] & 15];
        }
        s->token[32] = 0;
    } while (lookup(s->token));
    size_t slot = hash(s->token) % BUCKETS;
    s->ledger = value;
    s->chain = links[slot];
    links[slot] = ++used;
    if (audit && (fprintf(audit, "%s %" PRId64 " %" PRId64 " 1\n",
                          s->token, value.count, value.sealed) < 0 || fflush(audit))) fail();
    if (printf("%s %" PRId64 " 1\n", s->token, value.sealed) < 0 || fflush(stdout)) fail();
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
    char *number = strtok(NULL, sep);
    if (!id || strlen(id) != 32 || !number || strtok(NULL, sep)) fail();
    char *end;
    errno = 0;
    long amount = strtol(number, &end, 10);
    if (errno || end == number || *end || amount < -1000 || amount > 1000) fail();
    const Ledger *saved = lookup(id);
    if (!saved) fail();
    Ledger child = *saved;
    post(&child, (int)amount);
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
    if ((argc != 4 && argc != 5) || strcmp(argv[1], "final")) fail();
    blind = !strcmp(argv[2], "blind");
    if (!blind && strcmp(argv[2], "train")) fail();
    rng = hash(argv[3]) ^ (hash(argv[2]) << 1);
    entropy = fopen("/dev/urandom", "rb");
    if (!entropy) fail();
    if (argc == 5) audit = private_log(argv[4]);
    char line[160];
    while (fgets(line, sizeof line, stdin)) {
        if (!strchr(line, '\n') && !feof(stdin)) fail();
        request(line);
    }
    if (ferror(stdin) || (audit && fclose(audit)) || fclose(entropy)) fail();
    free(items);
    return 0;
}
