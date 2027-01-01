// Linux development driver. Recheck the full program on every edit.
// Project-local code can be linked with a new pool of checked literals.
#define _GNU_SOURCE
#include <errno.h>
#include <elf.h>
#include <sys/mman.h>
#include <sys/uio.h>
#include <stdint.h>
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
    path(obj, tmpdir, "layout");
}

static void add_file(TCCState *cc, const char *leaf) {
    char name[PATH_MAX];
    path(name, home, leaf);
    if (tcc_add_file(cc, name) < 0) exit(1);
}

static TCCState *backend(void) {
    char name[PATH_MAX], options[PATH_MAX+128];
    TCCState *cc = tcc_new();
    if (!cc) exit(1);
    snprintf(options, sizeof options, "-Werror -Wimplicit-function-declaration "
             "-nostdinc -nostdlib -rdynamic \"-Wl,-rpath,%s/dev\"", home);
    tcc_set_options(cc, options);
    path(name, home, "sys");
    if (tcc_add_include_path(cc, name) < 0) exit(1);
    path(name, home, "include");
    if (tcc_add_include_path(cc, name) < 0 || tcc_set_output_type(cc, TCC_OUTPUT_EXE) < 0) exit(1);
    return cc;
}

// libtcc can coalesce named data sections. The exported array symbol tells
// us exactly where to link the integer pool, even when values repeat.
// Only the freshly linked executable in our private directory is parsed.
static Elf64_Shdr section(const char *image, const Elf64_Ehdr *h, unsigned index) {
    Elf64_Shdr s;
    // Some TCC versions place the section table on a four-byte boundary.
    memcpy(&s, image+h->e_shoff+index*sizeof s, sizeof s);
    return s;
}

static int pool_offset(const char *image, size_t size, size_t bytes, size_t *offset) {
    const Elf64_Ehdr *h = (const Elf64_Ehdr *)image;
    if (size < sizeof *h || memcmp(h->e_ident, ELFMAG, SELFMAG) ||
        h->e_ident[EI_CLASS] != ELFCLASS64 || h->e_shentsize != sizeof(Elf64_Shdr) ||
        h->e_shoff > size || h->e_shnum > (size-h->e_shoff)/sizeof(Elf64_Shdr)) return 0;
    for (unsigned i=1; i<h->e_shnum; ++i) {
        Elf64_Shdr syms = section(image,h,i);
        if (syms.sh_type != SHT_DYNSYM || syms.sh_link >= h->e_shnum) continue;
        Elf64_Shdr names = section(image,h,syms.sh_link);
        if (syms.sh_offset > size || syms.sh_size > size-syms.sh_offset ||
            names.sh_offset > size || names.sh_size > size-names.sh_offset) return 0;
        for (size_t k=0; k<syms.sh_size/sizeof(Elf64_Sym); ++k) {
            Elf64_Sym s;
            memcpy(&s,image+syms.sh_offset+k*sizeof s,sizeof s);
            if (ELF64_ST_TYPE(s.st_info) != STT_OBJECT || s.st_size != bytes ||
                s.st_shndx >= h->e_shnum ||
                s.st_name + sizeof "gb_literals" > names.sh_size ||
                memcmp(image+names.sh_offset+s.st_name,"gb_literals",sizeof "gb_literals")) continue;
            Elf64_Shdr data = section(image,h,s.st_shndx);
            if (data.sh_type != SHT_PROGBITS || data.sh_offset > size ||
                data.sh_size > size-data.sh_offset || s.st_value < data.sh_addr ||
                bytes > data.sh_size || s.st_value-data.sh_addr > data.sh_size-bytes) return 0;
            *offset = data.sh_offset + (s.st_value-data.sh_addr);
            return 1;
        }
    }
    return 0;
}

// A .gbo keeps the linked prefix and suffix, with the data pool omitted.
// The key includes the checked IR and installation directory (loader/rpath).
// Each build creates a new executable. Published executables are never read.
typedef struct { size_t prefix, span, key, pool; } Layout;
static const char stamp[] = "Goodboy object 2\n" GOODBOY_SDK_ID;

enum CacheAction { KEEP, CREATE, REPLACE };

static const char *mapping(const char *name, size_t *size, int private_output) {
    int fd=open(name,O_RDONLY|O_CLOEXEC|O_NOFOLLOW|O_NONBLOCK);
    if (fd<0) return NULL;
    struct stat st;
    const char *p=MAP_FAILED;
    if (!fstat(fd,&st) && S_ISREG(st.st_mode) && st.st_uid==geteuid() &&
        (private_output || !(st.st_mode&0022)) && st.st_size>0) {
        *size=(size_t)st.st_size;
        p=mmap(NULL,*size,PROT_READ,MAP_PRIVATE,fd,0);
    }
    close(fd);
    if (p!=MAP_FAILED) return p;
    errno=EINVAL;
    return NULL;
}

static int relink(const char *name,const char *key,size_t len,size_t bytes,
                  enum CacheAction *publish) {
    size_t size;
    const char *image=mapping(name,&size,0);
    if (!image) { *publish=errno==ENOENT ? CREATE : KEEP; return 0; }
    int ok=0;
    Layout plan;
    if (size < sizeof stamp+sizeof plan) goto done;
    const char *tag=image+size-sizeof stamp;
    if (memcmp(tag,"Goodboy object ",sizeof "Goodboy object "-1)) goto done;
    *publish=REPLACE;
    if (size < sizeof stamp+sizeof plan+len || memcmp(tag,stamp,sizeof stamp)) goto done;
    memcpy(&plan,tag-sizeof plan,sizeof plan);
    if (plan.key!=len || plan.pool!=bytes || plan.prefix>plan.span ||
        plan.span < sizeof(Elf64_Ehdr) || memcmp(image,ELFMAG,SELFMAG) ||
        plan.span!=size-sizeof plan-sizeof stamp-len ||
        memcmp(image+plan.span,key,len)) goto done;
    struct iovec parts[]={
        {(void *)image,plan.prefix}, {gb_numbers,bytes},
        {(void *)(image+plan.prefix),plan.span-plan.prefix}
    };
    int fd=open(temp,O_WRONLY|O_CREAT|O_EXCL|O_CLOEXEC,0777);
    if (fd<0) fatal(temp);
    if (writev(fd,parts,3)!=(ssize_t)(plan.span+bytes) || close(fd)) fatal(temp);
    ok=1;
done:
    munmap((void *)image,size);
    return ok;
}

static int finish(const char *key,size_t len,size_t bytes,int publish) {
    int ok=0;
    size_t size, offset=0;
    const char *image=mapping(temp,&size,1);
    if (!image) fatal(temp);
    if (bytes) {
        if (!pool_offset(image,size,bytes,&offset)) {
            fputs("goodboy: missing linked literal pool\n", stderr);
            exit(1);
        }
        int fd=open(temp,O_WRONLY|O_CLOEXEC);
        if (fd<0 || pwrite(fd,gb_numbers,bytes,offset)!=(ssize_t)bytes || close(fd)) fatal(temp);
    }
    if (publish) {
        Layout plan={offset,size-bytes,len,bytes};
        struct iovec parts[]={
            {(void *)image,offset}, {(void *)(image+offset+bytes),size-offset-bytes},
            {(void *)key,len}, {&plan,sizeof plan}, {(void *)stamp,sizeof stamp}
        };
        int fd=open(obj,O_WRONLY|O_CREAT|O_EXCL|O_CLOEXEC,0600);
        if (fd>=0) {
            ssize_t wrote=writev(fd,parts,5);
            if (!close(fd) && wrote==(ssize_t)(plan.span+len+sizeof plan+sizeof stamp))
                ok=1;
        }
    }
    munmap((void *)image,size);
    return ok;
}

static int build(int argc, char **argv) {
    char *source=NULL;
    size_t size=0;
    FILE *out=open_memstream(&source,&size);
    if (!out) fatal("open_memstream");
    gb_collect_numbers=1;
    fputs("extern const unsigned long long gb_literals[];\n",out);
    if (goodboy_translate(argc-2,argv+2,out)) return 1;
    // Reserve initialized ELF data rather than zero-fill storage. The
    // initializer is always overwritten before the executable is published.
    if (gb_number_count)
        fprintf(out,"const unsigned long long gb_literals[%d]={1};\n",gb_number_count);
    // This NUL terminates libtcc's input. The remaining bytes participate
    // only in matching a previous layout.
    fputc(0,out);
    fputs(home,out);
    if (fclose(out)) return 1;
    char cache[PATH_MAX+5];
    prepare(argv[2]);
    snprintf(cache,sizeof cache,"%s.gbo",argv[2]);
    enum CacheAction publish=KEEP;
    int ready=0;
    size_t bytes=sizeof(*gb_numbers)*(size_t)gb_number_count;
    if (!relink(cache,source,size,bytes,&publish)) {
        char loader[PATH_MAX];
        path(loader,home,"dev/libc.so");
        if (setenv("LD_SO",loader,1)) fatal("LD_SO");
        TCCState *cc=backend();
        add_file(cc,"crt/crt1.o");
        add_file(cc,"crt/crti.o");
        if (tcc_compile_string(cc,source)<0) return 1;
        add_file(cc,"dev/libc.so");
        add_file(cc,"dev/libgoodboy.so");
        add_file(cc,"dev/libtcc1.a");
        add_file(cc,"crt/crtn.o");
        if (tcc_output_file(cc,temp)<0) return 1;
        tcc_delete(cc);
        ready=finish(source,size,bytes,publish!=KEEP);
    }
    if (rename(temp,argv[2])) fatal(argv[2]);
    *temp=0;
    if (ready) {
        // Publish an optional layout only after committing the executable.
        unsigned flags=publish==CREATE ? RENAME_NOREPLACE : 0;
        if (!renameat2(AT_FDCWD,obj,AT_FDCWD,cache,flags)) *obj=0;
    }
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
