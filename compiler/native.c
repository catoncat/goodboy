// Linux kit driver. The frontend and the development compiler share one
// process. Every build type-checks the whole module and links the installed
// runtime. Only the resulting executable is written to the project directory.
#define _GNU_SOURCE
#include <errno.h>
#include <libtcc.h>
#include <limits.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>

int goodboy_translate(int argc, char **argv, FILE *destination);

static char home[PATH_MAX], tmpdir[PATH_MAX], temp[PATH_MAX];
static void cleanup(void) {
    if (*temp) unlink(temp);
    if (*tmpdir) rmdir(tmpdir);
}

static void fatal(const char *what) {
    perror(what);
    exit(1);
}

static void path(char *buf, const char *root, const char *name) {
    if (snprintf(buf, PATH_MAX, "%s/%s", root, name) >= PATH_MAX) {
        errno = ENAMETOOLONG;
        fatal(name);
    }
}

static void prepare(const char *output) {
    char parent[PATH_MAX];
    if (!*output || strlen(output) >= sizeof parent) {
        fputs("goodboy: invalid output path\n", stderr);
        exit(1);
    }
    strcpy(parent, output);
    char *last = strrchr(parent, '/');
    if (last == NULL) strcpy(parent, ".");
    else if (last == parent) parent[1] = 0;
    else *last = 0;
    for (char *p = parent + 1; ; ++p) {
        if (*p && *p != '/') continue;
        char saved = *p;
        *p = 0;
        if (mkdir(parent, 0777) && errno != EEXIST) fatal(parent);
        *p = saved;
        if (!saved) break;
    }
    path(tmpdir, parent, ".goodboy.XXXXXXXX");
    if (!mkdtemp(tmpdir)) fatal(tmpdir);
    atexit(cleanup);
    path(temp, tmpdir, "app");
}

static void add_file(TCCState *cc, const char *leaf) {
    char name[PATH_MAX];
    path(name, home, leaf);
    if (tcc_add_file(cc, name) < 0) exit(1);
}

static int build(int argc, char **argv) {
    char *source = NULL;
    size_t size = 0;
    FILE *out = open_memstream(&source, &size);
    if (!out) fatal("open_memstream");
    if (goodboy_translate(argc-2, argv+2, out) || fclose(out)) return 1;
    char loader[PATH_MAX], name[PATH_MAX], options[PATH_MAX+128];
    path(loader, home, "dev/libc.so");
    if (setenv("LD_SO", loader, 1)) fatal("LD_SO");
    TCCState *cc = tcc_new();
    if (!cc) return 1;
    snprintf(options, sizeof options, "-Werror -Wimplicit-function-declaration "
             "-nostdinc -nostdlib -rdynamic \"-Wl,-rpath,%s/dev\"", home);
    tcc_set_options(cc, options);
    path(name, home, "sys");
    if (tcc_add_include_path(cc, name) < 0) return 1;
    path(name, home, "include");
    if (tcc_add_include_path(cc, name) < 0 || tcc_set_output_type(cc, TCC_OUTPUT_EXE) < 0) return 1;
    add_file(cc, "crt/crt1.o");
    add_file(cc, "crt/crti.o");
    if (tcc_compile_string(cc, source) < 0) return 1;
    free(source);
    add_file(cc, "dev/libc.so");
    add_file(cc, "dev/libgoodboy.so");
    add_file(cc, "dev/libtcc1.a");
    add_file(cc, "crt/crtn.o");
    prepare(argv[2]);
    int failed = tcc_output_file(cc, temp);
    tcc_delete(cc);
    if (failed) return 1;
    if (rename(temp, argv[2])) fatal(argv[2]);
    return 0;
}

int main(int argc, char **argv) {
    ssize_t n = readlink("/proc/self/exe", home, sizeof home);
    if (n <= 0 || n >= (ssize_t)sizeof home) return 1;
    home[n] = 0;
    *strrchr(home, '/') = 0;
    if (strpbrk(home, "\n\r\\\",:")) {
        fputs("goodboy: unsupported toolchain directory name\n", stderr);
        return 1;
    }
    if (argc > 1 && !strcmp(argv[1], "emit")) return goodboy_translate(argc-1, argv+1, stdout);
    if (argc >= 4 && !strcmp(argv[1], "build")) return build(argc, argv);
    char script[PATH_MAX];
    path(script, home, "goodboy-tools");
    argv[0] = script;
    execv(script, argv);
    fatal(script);
}
