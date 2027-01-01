// Linux development driver. Recheck the full program on every edit.
// Project-local code can be linked with a new pool of checked literals.
#define _GNU_SOURCE
#include <errno.h>
#include <stdint.h>
#include <inttypes.h>
#include <fcntl.h>
#include <libtcc.h>
#include <limits.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>

int goodboy_translate(int argc, char **argv, FILE *destination);

extern int gb_collect_numbers, gb_number_count;
extern uint64_t *gb_numbers;

static char home[PATH_MAX], tmpdir[PATH_MAX], temp[PATH_MAX], obj[PATH_MAX];
static void cleanup(void) {
    if (*temp) unlink(temp);
    if (*obj) unlink(obj);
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
    path(obj, tmpdir, "code.o");
}

static void add_file(TCCState *cc, const char *leaf) {
    char name[PATH_MAX];
    path(name, home, leaf);
    if (tcc_add_file(cc, name) < 0) exit(1);
}

static TCCState *backend(int mode) {
    char name[PATH_MAX], options[PATH_MAX+128];
    TCCState *cc = tcc_new();
    if (!cc) exit(1);
    snprintf(options, sizeof options, "-Werror -Wimplicit-function-declaration "
             "-nostdinc -nostdlib -rdynamic \"-Wl,-rpath,%s/dev\"", home);
    tcc_set_options(cc, options);
    path(name, home, "sys");
    if (tcc_add_include_path(cc, name) < 0) exit(1);
    path(name, home, "include");
    if (tcc_add_include_path(cc, name) < 0 || tcc_set_output_type(cc, mode) < 0) exit(1);
    return cc;
}

// The ELF object and its provenance are published by a single rename. ELF
// readers ignore the trailer outside the section table. A successful lookup
// pins the inode until the linker is done, even under concurrent rebuilds.
static const char stamp[] = "Goodboy object 1\n" GOODBOY_SDK_ID;
static int cached(const char *name,const char *source,size_t size,int *publish) {
    int fd=open(name,O_RDONLY|O_CLOEXEC|O_NOFOLLOW|O_NONBLOCK);
    if (fd<0) { *publish=errno==ENOENT; return -1; }
    struct stat st;
    char tag[sizeof stamp];
    uint64_t n;
    if (fstat(fd,&st) || !S_ISREG(st.st_mode) || st.st_uid!=geteuid() ||
        (st.st_mode&0022) || st.st_size<(off_t)(sizeof tag+sizeof n)) goto miss;
    off_t at=st.st_size-sizeof tag;
    if (pread(fd,tag,sizeof tag,at)!=sizeof tag || memcmp(tag,"Goodboy object ",15)) goto miss;
    *publish=1;
    at-=sizeof n;
    if (memcmp(tag,stamp,sizeof tag) || pread(fd,&n,sizeof n,at)!=sizeof n ||
        n!=size || (uint64_t)at<n) goto miss;
    char buf[16384];
    for (size_t pos=0;pos<size;) {
        size_t count=size-pos<sizeof buf ? size-pos : sizeof buf;
        if (pread(fd,buf,count,at-(off_t)size+(off_t)pos)!=(ssize_t)count ||
            memcmp(buf,source+pos,count)) goto miss;
        pos+=count;
    }
    return fd;
miss:
    close(fd);
    return -1;
}

static void publish_object(const char *name,const char *source,size_t size) {
    FILE *f=fopen(obj,"ab");
    if (!f) return;
    uint64_t n=size;
    int ok=fwrite(source,1,size,f)==size && fwrite(&n,1,sizeof n,f)==sizeof n &&
           fwrite(stamp,1,sizeof stamp,f)==sizeof stamp;
    if (!fclose(f) && ok && !chmod(obj,0600)) (void)rename(obj,name);
}

static int build(int argc, char **argv) {
    char *source = NULL;
    size_t size = 0;
    FILE *out = open_memstream(&source, &size);
    if (!out) fatal("open_memstream");
    gb_collect_numbers=1;
    fputs("extern const unsigned long long gb_literals[];\n",out);
    if (goodboy_translate(argc-2,argv+2,out) || fclose(out)) return 1;
    char loader[PATH_MAX], cache[PATH_MAX+5], pin[64];
    path(loader,home,"dev/libc.so");
    if (setenv("LD_SO",loader,1)) fatal("LD_SO");
    prepare(argv[2]);
    snprintf(cache,sizeof cache,"%s.gbo",argv[2]);
    int publish=0, fd=cached(cache,source,size,&publish);
    if (fd<0) {
        TCCState *unit=backend(TCC_OUTPUT_OBJ);
        if (tcc_compile_string(unit,source)<0 || tcc_output_file(unit,obj)<0) return 1;
        tcc_delete(unit);
    } else {
        // libtcc selects its input format by suffix. Use a private .o link
        // to the pinned fd rather than reopening the public cache path.
        snprintf(pin,sizeof pin,"/proc/self/fd/%d",fd);
        if (symlink(pin,obj)) fatal(obj);
    }
    TCCState *cc=backend(TCC_OUTPUT_EXE);
    add_file(cc,"crt/crt1.o");
    add_file(cc,"crt/crti.o");
    if (tcc_add_file(cc,obj)<0) return 1;
    if (fd>=0) close(fd);
    if (gb_number_count) {
        char *values=NULL;
        size_t len=0;
        FILE *pool=open_memstream(&values,&len);
        if (!pool) fatal("literal pool");
        fputs("const unsigned long long gb_literals[]={",pool);
        for (int i=0;i<gb_number_count;++i) fprintf(pool,"%" PRIu64 "ULL,",gb_numbers[i]);
        fputs("};\n",pool);
        if (fclose(pool) || tcc_compile_string(cc,values)<0) return 1;
        free(values);
    }
    add_file(cc,"dev/libc.so");
    add_file(cc,"dev/libgoodboy.so");
    add_file(cc,"dev/libtcc1.a");
    add_file(cc,"crt/crtn.o");
    if (tcc_output_file(cc,temp)<0) return 1;
    tcc_delete(cc);
    if (rename(temp,argv[2])) fatal(argv[2]);
    if (fd<0 && publish) publish_object(cache,source,size);
    free(source);
    free(gb_numbers);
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
