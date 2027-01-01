// Goodboy front end. Token-level lowering preserves host expressions, including
// their operator spelling. The native backend type-checks the combined module.
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <ctype.h>

enum { MAX_SOURCE = 1<<20, MAX_TOKENS = 1<<18, MAX_NAMES = 1024 };
typedef struct { int pos, size, line, match; } Token;
typedef struct { char name[96]; int n; } Symbol;
static Token tokens[MAX_TOKENS + 8];
static char source[MAX_SOURCE + 2];
static const char *file;
static int nt, nvec, njobs;
static Symbol vecs[MAX_NAMES], jobs[MAX_NAMES];

static void error(int i, const char *why) {
    fprintf(stderr, "%s:%d: %s\n", file, tokens[i].line, why);
    exit(1);
}

static int is(int i, const char *s) {
    return i >= 0 && i < nt && (int)strlen(s) == tokens[i].size &&
        !memcmp(source + tokens[i].pos, s, tokens[i].size);
}
static void need(int i, const char *s) { if (!is(i,s)) error(i,"unexpected token"); }
static void name(int i, char *s) {
    if (i >= nt || tokens[i].size >= 96) error(i,"expected identifier");
    int n = tokens[i].size;
    memcpy(s, source + tokens[i].pos, n);
    s[n] = 0;
    if (!isalpha((unsigned char)*s) && *s != '_') error(i,"expected identifier");
}

static void tokenize(void) {
    int stack[256], depth = 0, line = 1;
    nt = 0;
    for (int p = 0; source[p];) {
        unsigned char c = source[p];
        if (isspace(c)) { line += c == '\n'; p++; continue; }
        if (nt == MAX_TOKENS) error(nt-1, "too many tokens");
        int start = p++;
        tokens[nt] = (Token){start,1,line,-1};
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
        if (c == '"' || c == 39) {
            while (source[p] && source[p] != c) {
                if (source[p] == '\\' && source[p+1]) ++p;
                if (source[p++] == '\n') error(nt,"newline in literal");
            }
            if (!source[p]) error(nt,"unterminated literal");
            ++p;
        } else if (isalnum(c) || c == '_') {
            while (isalnum((unsigned char)source[p]) || source[p] == '_') ++p;
            if (p-start >= 5 && !memcmp(source+start,"__ra_",5))
                error(nt,"reserved compiler prefix");
        } else if (c == '-' && (source[p] == '-' || source[p] == '>')) {
            ++p;
        } else if (strchr("({[", c)) {
            if (depth == 256) error(nt, "nesting limit");
            stack[depth++] = nt;
        } else if (strchr(")}]", c)) {
            if (!depth) error(nt, "unmatched closing delimiter");
            int open = stack[--depth];
            char a = source[tokens[open].pos];
            if ((a == '(' ? ')' : a == '[' ? ']' : '}') != c) error(nt,"mismatched delimiter");
            tokens[open].match = nt;
            tokens[nt].match = open;
        }
        tokens[nt++].size = p - start;
    }
    if (depth) error(stack[depth-1],"unclosed delimiter");
    tokens[nt] = (Token){(int)strlen(source),0,line,-1};
}

static int grouping(int i, int start) {
    if (i == start || is(i-1,"return") || is(i-1,"else") || is(i-1,"do")) return 1;
    if (is(i-1,")")) {
        int head = tokens[i-1].match - 1;
        return is(head,"if") || is(head,"while") || is(head,"for") || is(head,"switch");
    }
    unsigned char c = source[tokens[i-1].pos];
    return !isalnum(c) && c != '_' && c != ']';
}

static void emit(int start, int end, int depth) {
    int saved = nvec;
    for (int i = start; i < end;) {
        Token t = tokens[i];
        if (i > start) {
            int gap = tokens[i-1].pos + tokens[i-1].size;
            fwrite(source + gap, 1, t.pos - gap, stdout);
        }
        if (is(i, "job")) {
            if (depth || njobs >= MAX_NAMES) error(i,"invalid job declaration");
            Symbol *job = &jobs[njobs++];
            name(i+1, job->name);
            need(i+2,"(");
            int limit = tokens[i+2].match;
            need(limit+1,"{");
            printf("static U __ra_job_%s(", job->name);
            for (int j = i+3; j < limit; j += 2) {
                if (job->n == 3) error(j,"at most three arguments");
                char id[96]; name(j,id);
                if (j+1 != limit) need(j+1,",");
                printf("%sU %s",job->n++ ? "," : "",id);
            }
            if (!job->n || is(limit-1,",")) error(i,"invalid job argument list");
            for (int j = job->n; j < 3; ++j) printf(",U __ra_unused%d",j);
            printf(")");
            i = limit+1;
        } else if (is(i,"each")) {
            char id[96]; name(i+1,id);
            need(i+2,"in");
            int j = i+3;
            while (j < end && !is(j,"{")) j = tokens[j].match > j ? tokens[j].match+1 : j+1;
            if (j == end || j == i+3) error(i,"expected loop bound and block");
            printf("for (U __ra_end_%s = (",id);
            emit(i+3,j,depth+1);
            printf("), %s = 0; %s < __ra_end_%s; ++%s)",id,id,id,id);
            i = j;
        } else if (is(i,"vec")) {
            if (nvec >= MAX_NAMES || !depth) error(i,"invalid vector declaration");
            char type[96], id[96]; name(i+1,type); name(i+2,id);
            need(i+3,"(");
            int limit = tokens[i+3].match;
            need(limit+1,";");
            printf("const size_t __ra_n_%s = (",id);
            emit(i+4,limit,depth+1);
            printf("); %s *const %s = rc_vector(__ra_n_%s,sizeof(%s))",type,id,id,type);
            strcpy(vecs[nvec++].name,id);
            i = limit+1;
        } else {
            int index = -1, id_at = i, after = i+1;
            // Parentheses around a single name preserve its checked subscript.
            // Do not treat a function call with a vector argument as that vector.
            if (is(i,"(") && grouping(i,start)) {
                after = t.match+1;
                int close = after-1;
                while (is(id_at,"(") && tokens[id_at].match == close) { id_at++; close--; }
                if (close != id_at) after = i+1;
            }
            if (is(after,"[") && !is(i-1,".") && !is(i-1,"->")) {
                for (int k=nvec-1; k>=0; --k) if (is(id_at,vecs[k].name)) { index=k; break; }
            }
            if (index >= 0) {
                int limit = tokens[after].match;
                const char *id = vecs[index].name;
                printf("%s[rc_index((",id);
                emit(after+1,limit,depth+1);
                printf("),__ra_n_%s)]",id);
                i = limit+1;
            } else if (t.match > i) {
                putchar(source[t.pos]);
                emit(i+1,t.match,depth+1);
                putchar(source[tokens[t.match].pos]);
                i = t.match+1;
            } else {
                fwrite(source + t.pos, 1, t.size, stdout);
                i++;
            }
        }
    }
    nvec = saved;
}

int main(int argc, char **argv) {
    puts("#include \"goodboy.h\"");
    for (int i = 1; i < argc; ++i) {
        file = argv[i];
        FILE *f = fopen(file,"rb");
        if (!f) { perror(file); return 1; }
        size_t n = fread(source,1,MAX_SOURCE+1,f);
        if (ferror(f) || n > MAX_SOURCE || memchr(source,0,n)) {
            fprintf(stderr,"%s: invalid source or larger than 1 MiB\n",file);
            return 1;
        }
        fclose(f);
        source[n] = 0;
        tokenize();
        if (strpbrk(file,"\"\\\n\r")) error(0,"unsupported file name");
        printf("#line %d \"%s\"\n",tokens[0].line,file);
        emit(0,nt,0);
        putchar('\n');
    }
    if (!njobs) { fputs("goodboy: no jobs\n",stderr); return 1; }
    puts("const RcEntry rc_entries[] = {");
    for (int i = 0; i < njobs; ++i)
        printf("{\"%s\",%d,__ra_job_%s},\n",jobs[i].name,jobs[i].n,jobs[i].name);
    puts("{0,0,0}};");
    return ferror(stdout) ? 1 : 0;
}
