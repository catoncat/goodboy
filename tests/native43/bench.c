/*
 * cc -O2 -std=c11 tests/native43/bench.c -o bench
 * ./bench NEWDIR PATH_HAND PATH_BATCH PATH_NATIVE [PATH_DIRECT] > runs.csv
 *
 * One checked warmup per executable, then seven different batches per
 * distribution. All runs are serial. Line endings count toward input_bytes
 * but not chars. ops counts edits (including ignored undos). Each '?' and
 * each line ending independently produces a decimal answer and a newline.
 * Cases, oracle answers and complete program outputs stay in NEWDIR.
 */
#define _DARWIN_C_SOURCE 1
#define _DEFAULT_SOURCE 1
#define _POSIX_C_SOURCE 200809L

#include <sys/types.h>
#include <sys/resource.h>
#include <sys/stat.h>
#include <sys/wait.h>
#include <errno.h>
#include <fcntl.h>
#include <inttypes.h>
#include <limits.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>

enum { MODES = 3, BATCHES = 7, MAX_OPS = 230 };
static const char *const modes[] = {"append", "random", "rollback"};
static const char *const labels[] = {"hand", "batch", "native", "direct"};

typedef struct {
    uint32_t seed;
    unsigned lines, ops, queries, undos, ignored;
    char input[PATH_MAX], expected[PATH_MAX];
} Case;

static void fail(const char *what) {
    perror(what);
    exit(EXIT_FAILURE);
}

static void path(char *dst, const char *dir, unsigned mode, unsigned sample,
                 const char *part, const char *suffix) {
    int n = snprintf(dst, PATH_MAX, "%s/%s-%02u.%s%s",
                     dir, modes[mode], sample + 1, part, suffix);
    if (n < 0 || n >= PATH_MAX) {
        errno = ENAMETOOLONG;
        fail(dir);
    }
}

static int create(const char *name) {
    int fd = open(name, O_CREAT | O_EXCL | O_WRONLY, 0600);
    if (fd < 0) fail(name);
    return fd;
}

static uint64_t size_of(const char *name) {
    struct stat st;
    if (stat(name, &st) < 0) fail(name);
    if (!S_ISREG(st.st_mode) || st.st_size < 0) {
        fprintf(stderr, "%s is not a regular file\n", name);
        exit(EXIT_FAILURE);
    }
    return (uint64_t)st.st_size;
}

static unsigned draw(uint32_t *state, unsigned bound) {
    uint32_t x = *state;
    x ^= x << 13;
    x ^= x >> 17;
    x ^= x << 5;
    *state = x;
    return (unsigned)(((uint64_t)x * bound) >> 32);
}

/* Recompute from the live stack, independently of the candidates' updates.
 * Walking backwards gives each earlier weight the sum of all later (w+1). */
static void answer(FILE *out, const unsigned char *stack, unsigned n) {
    uint64_t score = 0, suffix = 0;
    while (n) {
        unsigned w = stack[--n];
        score += w * suffix;
        suffix += w + 1;
    }
    if (fprintf(out, "%" PRIu64 "\n", score) < 0) fail("oracle");
}

static Case generate(const char *dir, unsigned mode, unsigned sample) {
    Case c = {0};
    path(c.input, dir, mode, sample, "in", "");
    path(c.expected, dir, mode, sample, "expected", "");
    FILE *in = fdopen(create(c.input), "w");
    FILE *out = fdopen(create(c.expected), "w");
    if (!in || !out) fail("fdopen");
    c.seed = 0x734af913u ^ ((mode + 1) * 0x9e3779b9u) ^ ((sample + 1) * 0x85ebca6bu);
    uint32_t rng = c.seed;
    c.lines = 12 + draw(&rng, 9);
    for (unsigned line = 0; line < c.lines; ++line) {
        unsigned char stack[MAX_OPS];
        unsigned n = 0, push = 0, pop = 0;
        unsigned edits = 160 + draw(&rng, MAX_OPS - 159);
        unsigned until = 6 + draw(&rng, 5);
        c.ops += edits;
        for (unsigned i = 0; i < edits; ++i) {
            int undo = 0;
            if (mode == 1) {
                undo = draw(&rng, 3) == 0;
            } else if (mode == 2) {
                /* Bursts grow the stack, retreat, and sometimes overshoot. */
                if (!push && !pop) {
                    push = 8 + draw(&rng, 16);
                    pop = push - 2 + draw(&rng, 7);
                }
                if (push) --push;
                else { --pop; undo = 1; }
            }
            if (undo) {
                ++c.undos;
                if (n) --n;
                else ++c.ignored;
                if (fputc('-', in) == EOF) fail(c.input);
            } else {
                unsigned w = draw(&rng, 10);
                stack[n++] = (unsigned char)w;
                if (fputc('0' + (int)w, in) == EOF) fail(c.input);
            }
            if (!--until) {
                if (fputc('?', in) == EOF) fail(c.input);
                ++c.queries;
                answer(out, stack, n);
                until = 6 + draw(&rng, 5);
            }
        }
        if (fputc('\n', in) == EOF) fail(c.input);
        answer(out, stack, n);
    }
    if (fclose(in)) fail(c.input);
    if (fclose(out)) fail(c.expected);
    return c;
}

static void verify(const char *want, const char *actual) {
    FILE *a = fopen(want, "rb"), *b = fopen(actual, "rb");
    if (!a) fail(want);
    if (!b) fail(actual);
    for (size_t i = 0; ; ++i) {
        int x = fgetc(a), y = fgetc(b);
        if (x != y) {
            fprintf(stderr, "%s differs at byte %zu (expected %d, got %d)\n", actual, i, x, y);
            exit(EXIT_FAILURE);
        }
        if (x == EOF) break;
    }
    if (ferror(a) || ferror(b)) fail("read output");
    if (fclose(a) || fclose(b)) fail("close output");
}

static uint64_t now_ns(void) {
    struct timespec t;
    if (clock_gettime(CLOCK_MONOTONIC, &t)) fail("clock_gettime");
    return (uint64_t)t.tv_sec * 1000000000 + (uint64_t)t.tv_nsec;
}

static uint64_t micros(struct timeval t) {
    return (uint64_t)t.tv_sec * 1000000 + (uint64_t)t.tv_usec;
}

static void run(const char *exe, const Case *c, const char *output,
                unsigned mode, unsigned sample, unsigned impl, unsigned order) {
    int in = open(c->input, O_RDONLY);
    if (in < 0) fail(c->input);
    int out = create(output);
    int status;
    struct rusage usage;
    const uint64_t start = now_ns();
    pid_t pid = fork();
    if (pid < 0) fail("fork");
    if (!pid) {
        if (dup2(in, STDIN_FILENO) < 0 || dup2(out, STDOUT_FILENO) < 0) _exit(126);
        if (in > STDOUT_FILENO) close(in);
        if (out > STDOUT_FILENO) close(out);
        execl(exe, exe, (char *)NULL);
        _exit(127);
    }
    close(in);
    close(out);
    while (wait4(pid, &status, 0, &usage) < 0) {
        if (errno != EINTR) fail("wait4");
    }
    const uint64_t elapsed = now_ns() - start;
    if (!WIFEXITED(status) || WEXITSTATUS(status)) {
        fprintf(stderr, "%s failed on %s (wait status %d)\n", exe, c->input, status);
        exit(EXIT_FAILURE);
    }
    verify(c->expected, output);
    if (!order) return; /* Unscored warmup. */
    uint64_t cpu = micros(usage.ru_utime) + micros(usage.ru_stime);
    uint64_t rss = (uint64_t)usage.ru_maxrss;
#ifndef __APPLE__
    rss *= 1024;
#endif
    if (printf("%s,%u,%u,%u,%u,%u,%s,%" PRIu64 ",%" PRIu64 ",%" PRIu64
               ",%" PRIu64 ",%u,%" PRIu32 ",%" PRIu64 ",%" PRIu64 ",%u,%u\n",
               modes[mode], sample + 1, c->lines, c->ops + c->queries, c->ops,
               c->queries, labels[impl], cpu, (elapsed + 500) / 1000, rss,
               size_of(exe), order, c->seed, size_of(c->input), size_of(output),
               c->undos, c->ignored) < 0 || fflush(stdout)) fail("write CSV");
}

int main(int argc, char **argv) {
    if (argc != 5 && argc != 6) {
        fprintf(stderr, "usage: %s NEWDIR PATH_HAND PATH_BATCH PATH_NATIVE [PATH_DIRECT]\n", argv[0]);
        return 2;
    }
    const char *dir = argv[1];
    unsigned count = (unsigned)argc - 2;
    for (unsigned i = 0; i < count; ++i) {
        (void)size_of(argv[i+2]);
        if (access(argv[i+2], X_OK)) fail(argv[i+2]);
    }
    if (mkdir(dir, 0700) < 0 && errno != EEXIST) fail(dir);
    puts("mode,sample,lines,chars,ops,queries,impl,cpu_us,wall_us,rss_bytes,"
         "exe_bytes,order,seed,input_bytes,output_bytes,undos,ignored_undos");
    if (fflush(stdout)) fail("write CSV");
    for (unsigned sample = 0; sample < BATCHES; ++sample) {
        for (unsigned j = 0; j < MODES; ++j) {
            unsigned mode = (sample + j) % MODES;
            Case c = generate(dir, mode, sample);
            char output[PATH_MAX];
            if (!sample && !j) {
                for (unsigned i = 0; i < count; ++i) {
                    path(output, dir, mode, sample, labels[i], ".warm.out");
                    run(argv[i+2], &c, output, mode, sample, i, 0);
                }
            }
            /* Rotate the first seat and mirror each consecutive pair.
             * Each executable occupies every position once or twice for
             * four implementations, twice or three times for three. */
            for (unsigned seat = 0; seat < count; ++seat) {
                unsigned place = sample % 2 ? count - seat - 1 : seat;
                unsigned i = (mode + sample/2 + place) % count;
                path(output, dir, mode, sample, labels[i], ".out");
                run(argv[i+2], &c, output, mode, sample, i, seat+1);
            }
        }
    }
    return 0;
}
