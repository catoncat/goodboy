// Every source module is parsed and type checked before code generation.
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <ctype.h>

enum { MAX_SOURCE = 1<<20, MAX_TOKENS = 1<<18, MAX_NAMES = 1024 };
typedef struct { int pos, size, line; } Token;
typedef struct { char name[96]; int n; } Symbol;
static Token tokens[MAX_TOKENS + 8];
static char source[MAX_SOURCE + 2];
static const char *file;
static FILE *out;
static int nt, njobs;
static Symbol jobs[MAX_NAMES];

static void error(int i, const char *why) {
    fprintf(stderr, "%s:%d: %s\n", file, tokens[i].line, why);
    exit(1);
}

static int is(int i, const char *s) {
    return i >= 0 && i < nt && (int)strlen(s) == tokens[i].size &&
        !memcmp(source + tokens[i].pos, s, tokens[i].size);
}
static void tokenize(void) {
    int stack[256], depth = 0, line = 1;
    nt = 0;
    for (int p = 0; source[p];) {
        unsigned char c = source[p];
        if (isspace(c)) { line += c == '\n'; p++; continue; }
        if (nt == MAX_TOKENS) error(nt-1, "too many tokens");
        int start = p++;
        tokens[nt] = (Token){start,1,line};
        if (c == '/' && source[p] == '/') {
            while (source[p] && source[p] != '\n') ++p;
            continue;
        }
        if (c == '/' && source[p] == '*') {
            ++p;
            while (source[p] && !(source[p] == '*' && source[p+1] == '/'))
                line += source[p++] == '\n';
            if (!source[p]) error(nt, "unterminated comment");
            p += 2;
            continue;
        }
        if (c == '#') error(nt,"preprocessor directives are not part of Goodboy");
        if (c == '"') {
            while (source[p] && source[p] != c) {
                if (source[p] == '\\' && source[p+1]) ++p;
                if (source[p++] == '\n') error(nt,"newline in literal");
            }
            if (!source[p]) error(nt,"unterminated literal");
            ++p;
        } else if (isalnum(c) || c == '_') {
            while (isalnum((unsigned char)source[p]) || source[p] == '_') ++p;
        } else if (c == '-' && source[p] == '>') {
            ++p;
        } else if (strchr("({[", c)) {
            if (depth == 256) error(nt, "nesting limit");
            stack[depth++] = nt;
        } else if (strchr(")}]", c)) {
            if (!depth) error(nt, "unmatched closing delimiter");
            int open = stack[--depth];
            char a = source[tokens[open].pos];
            if ((a == '(' ? ')' : a == '[' ? ']' : '}') != c) error(nt,"mismatched delimiter");
        }
        tokens[nt++].size = p - start;
    }
    if (depth) error(stack[depth-1],"unclosed delimiter");
    tokens[nt] = (Token){(int)strlen(source),0,line};
}

#include "checked.h"

int goodboy_translate(int argc, char **argv, FILE *destination) {
    out = destination;
    int check=argc>1 && !strcmp(argv[1],"--check");
    for (int i = 1+check; i < argc; ++i) {
        file = argv[i];
        FILE *f = fopen(file,"rb");
        if (!f) { perror(file); return 1; }
        size_t n = fread(source,1,MAX_SOURCE+1,f);
        int failed = ferror(f);
        fclose(f);
        if (failed || n > MAX_SOURCE || memchr(source,0,n)) {
            fprintf(stderr,"%s: invalid source or larger than 1 MiB\n",file);
            return 1;
        }
        source[n] = 0;
        tokenize();
        if (nt) collect_module();
    }
    if (!nmodule) { fputs("goodboy: no source declarations\n",stderr); return 1; }
    checked_module();
    if (check) return 0;
    if (!njobs && !entry) { fputs("goodboy: no main or jobs\n",stderr); return 1; }
    if (!entry) fputs("int main(int argc,char **argv){return rc_run_jobs(argc,argv);}\n",out);
    fputs("const RcEntry rc_entries[] = {" "\n",out);
    for (int i = 0; i < njobs; ++i)
        fprintf(out,"{\"%s\",%d,__ra_job_%s},\n",jobs[i].name,jobs[i].n,jobs[i].name);
    fputs("{0,0,0}};" "\n",out);
    return ferror(out) ? 1 : 0;
}

#ifndef GOODBOY_NATIVE
int main(int argc, char **argv) {
    return goodboy_translate(argc, argv, stdout);
}
#endif
