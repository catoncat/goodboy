#include "goodboy.h"

static const char whitespace[] = " \n\t\r";
static U parse(const char *s, int base) {
    if (!s || !isdigit((unsigned char)*s)) fail("expected an unsigned integer");
    char *end;
    unsigned long n = strtoul(s, &end, base);
    if (*end || n > UINT32_MAX) fail("expected a u32");
    return (U)n;
}

static void execute(char *line, bool test) {
    char *name = strtok(line, whitespace);
    if (!name) fail("empty request");
    const RcEntry *e = rc_entries;
    while (e->name && strcmp(e->name, name)) ++e;
    if (!e->name) fail("unknown job");
    U args[3] = {0};
    for (U i = 0; i < e->arity; ++i) args[i] = parse(strtok(NULL, whitespace), 10);
    U want = test ? parse(strtok(NULL, whitespace), 0) : 0;
    if (strtok(NULL, whitespace)) fail("too many arguments");
    U result = e->function(args[0], args[1], args[2]);
    rc_reset();
    if (test) {
        if (result != want) {
            fprintf(stderr, "%s: expected %08x, got %08x\n", name, want, result);
            exit(1);
        }
    } else if (printf("%08x\n", result) != 9 || fflush(stdout)) fail("write failed");
}

static void read_lines(FILE *in, bool test) {
    char line[512];
    unsigned n = 0;
    while (fgets(line, sizeof line, in)) {
        if (!strchr(line, '\n') && !feof(in)) fail("line too long");
        execute(line, test);
        ++n;
    }
    if (ferror(in) || (test && !n)) fail("invalid input");
}

int rc_run_jobs(int argc, char **argv) {
    if (argc == 1) read_lines(stdin, false);
    else {
        if (argc < 3 || strcmp(argv[1], "--test")) fail("usage: app [--test files...]");
        for (int i = 2; i < argc; ++i) {
            FILE *f = fopen(argv[i], "r");
            if (!f) fail("cannot read tests");
            read_lines(f, true);
            fclose(f);
        }
    }
    return 0;
}
