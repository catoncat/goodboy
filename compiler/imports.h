// Build one declaration graph. The queue grows while we walk its prefix.
// Two hard links can have different relative dependencies. Use the same
// resolved path for identity and for the base of each successive import.
#include <sys/stat.h>

static const char *source_ids[GB_DECLS];
static int source_count;

static void read_unit(const char *path, Word origin) {
    struct stat st;
    if (stat(path,&st)!=0) problem(origin,"cannot read '%s' (%s)",path,strerror(errno));
    if (S_ISREG(st.st_mode)) {
        char *resolved=realpath(path,NULL);
        if (!resolved) problem(origin,"cannot resolve '%s' (%s)",path,strerror(errno));
        for (int i=0;i<source_count;i++) {
            if (!strcmp(source_ids[i],resolved)) {
                free(resolved);
                return;
            }
        }
        if (source_count==GB_DECLS) problem(origin,"too many source files");
        source_ids[source_count++]=strcpy(take(strlen(resolved)+1),resolved);
        free(resolved);
    } else if (origin.line) problem(origin,"expected a regular source file '%s'",path);
    FILE *f=fopen(path,"rb");
    if (!f) problem(origin,"cannot read '%s' (%s)",path,strerror(errno));
    size_t n=fread(source,1,MAX_SOURCE+1,f);
    int failed=ferror(f);
    fclose(f);
    if (failed || n>MAX_SOURCE || memchr(source,0,n)) {
        if (origin.line) problem(origin,"invalid source or larger than 1 MiB in '%s'",path);
        fprintf(stderr,"%s: invalid source or larger than 1 MiB\n",path);
        exit(1);
    }
    file=path;
    source[n]=0;
    tokenize();
}

static const char *unit_path(Word *p) {
    const char *s=p->s;
    size_t n=strlen(s);
    if (n<7 || s[0]!='"' || s[1]=='/' || strchr(s,'\\') || strcmp(s+n-5,".boy\""))
        problem(*p,"expected a relative .boy path without escapes");
    char *resolved=realpath(p->path,NULL);
    if (!resolved) problem(*p,"cannot resolve source path (%s)",strerror(errno));
    const char *slash=strrchr(resolved,'/');
    size_t base=slash ? (size_t)(slash-resolved)+1 : 0;
    char *path=take(base+n);
    memcpy(path,resolved,base);
    free(resolved);
    memcpy(path+base,s+1,n-2);
    path[base+n-2]=0;
    return path;
}

static const char *library_path(Word w) {
    const char *dir=getenv("GOODBOY_LIBRARIES");
    if (!dir || !*dir) problem(w,"use the goodboy driver to load libraries");
    const char *name=w.s;
    if (!isalpha((unsigned char)*name) && *name!='_') problem(w,"expected a library name");
    for (const char *s=name+1;*s;s++)
        if (!word_byte((unsigned char)*s)) problem(w,"expected a library name");
    size_t n=strlen(dir)+strlen(name)+6;
    char *path=take(n);
    snprintf(path,n,"%s/%s.boy",dir,name);
    return path;
}

static void read_imports(void) {
    for (int i=0;i<nmodule;i++) {
        Module *m=&modules[i];
        Word *p=m->data;
        while (equal(p->s,"use")) {
            Word origin=*p++;
            const char *path;
            if (equal(p->s,"std")) {
                p++;
                if (!equal(p->s,".")) problem(*p,"expected '.' after std");
                p++;
                path=library_path(*p++);
            } else path=unit_path(p++);
            if (!equal(p->s,";")) problem(*p,"expected ';' after use");
            ++p;
            read_unit(path,origin);
        }
        m->count-=(int)(p-m->data);
        m->data=p;
    }
}
