// Every source module is parsed and type checked before code generation.
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <ctype.h>

enum { MAX_SOURCE = 1<<20, MAX_TOKENS = 1<<18, MAX_NAMES = 1024 };
typedef struct { char name[96]; int n; } Symbol;
static char source[MAX_SOURCE + 2];
static const char *file;
static FILE *out;
static int njobs;
static Symbol jobs[MAX_NAMES];

#include "checked.h"
#include "action_shape.h"
#include "world.h"
#include "observer.h"
#include "concept.h"
#include "concept_emit.h"
#include "concept_dream.h"
#include "concept_search.h"
#include <errno.h>
#include "transfer.h"
#include "lessons.h"

static _Noreturn void lex_error(int line,const char *why) {
    fprintf(stderr, "%s:%d: %s\n", file, line, why);
    exit(1);
}

// Byte offsets, token boundaries and delimiter diagnostics all come from
// one pass. The scratch handles are recycled after each source module.
static int word_byte(unsigned char c) {
    return (unsigned)(c-'0')<10 || (unsigned)((c|32)-'a')<26 || c=='_';
}
static void tokenize(void) {
    typedef struct { int pos, size, line, col; } Token;
    static Token words[MAX_TOKENS];
    int depth=0, stack[256], line=1, row=0, n=0, raw=0;
    int used=0;
    int p=0;
    while (source[p]) {
        unsigned char c=source[p++];
        if (c==' ' || (unsigned)(c-'\t')<5) {
            if (c=='\n') { ++line; row=p; }
            continue;
        }
        if (raw==MAX_TOKENS) lex_error(line,"too many tokens");
        int start=p-1;
        if (c=='/' && source[p]=='/') {
            while (source[p] && source[p]!='\n') ++p;
            continue;
        }
        if (c=='/' && source[p]=='*') {
            int first=line;
            ++p;
            while (source[p] && !(source[p]=='*' && source[p+1]=='/'))
                if (source[p++]=='\n') { ++line; row=p; }
            if (!source[p]) lex_error(first,"unterminated comment");
            p+=2;
            continue;
        }
        if (c=='#') lex_error(line,"preprocessor directives are not part of Goodboy");
        if (c=='"') {
            while (source[p] && source[p]!='"') {
                if (source[p]=='\\' && source[p+1]) ++p;
                if (source[p++]=='\n') lex_error(line,"newline in literal");
            }
            if (!source[p]) lex_error(line,"unterminated literal");
            ++p;
        } else if (word_byte(c)) {
            while (word_byte((unsigned char)source[p])) ++p;
            if ((unsigned)(c-'0')<10 && source[p]=='.' &&
                (unsigned)(source[p+1]-'0')<10) {
                raw+=2;
                ++p;
                while (word_byte((unsigned char)source[p])) ++p;
            }
        } else if (c=='-' && source[p]=='>') ++p;
        else if ((source[p]=='=' && (c=='!' || c=='=' || c=='<' || c=='>')) ||
                 (source[p]==c && (c=='<' || c=='>' || c=='&' || c=='|'))) {
            ++raw; ++p;
        } else if (c=='(' || c=='[' || c=='{') {
            if (depth==256) lex_error(line,"nesting limit");
            stack[depth++]=n;
        } else if (c==')' || c==']' || c=='}') {
            if (!depth) lex_error(line,"unmatched closing delimiter");
            char a=source[words[stack[--depth]].pos];
            if ((a=='(' ? ')' : a=='[' ? ']' : '}')!=c) lex_error(line,"mismatched delimiter");
        }
        if (++raw>MAX_TOKENS) lex_error(line,"too many tokens");
        words[n++]=(Token){start,p-start,line,start-row+1};
        used+=p-start+1;
    }
    if (depth) lex_error(words[stack[depth-1]].line,"unclosed delimiter");
    if (!n) return;
    if (nmodule==GB_DECLS) lex_error(words[0].line,"too many source files");
    Module *m=&modules[nmodule++];
    m->count=n+1;
    m->data=take(sizeof(Word)*(n+1));
    char *pool=take(used);
    for (int i=0;i<n;++i) {
        Token t=words[i];
        memcpy(pool,source+t.pos,t.size);
        pool[t.size]=0;
        m->data[i]=(Word){pool,file,t.line,t.col};
        pool+=t.size+1;
    }
    m->data[n]=(Word){"",file,line,p-row+1};
}

static void load_world_library(Word name,const char *variable) {
    file=getenv(variable);
    if (!file || !*file) problem(name,"use the goodboy driver to load the world library");
    FILE *lib=fopen(file,"rb");
    if (!lib) { perror(file); exit(1); }
    size_t n=fread(source,1,MAX_SOURCE+1,lib);
    int invalid=ferror(lib) || n>MAX_SOURCE || memchr(source,0,n);
    fclose(lib);
    if (invalid) problem(name,"invalid world library");
    source[n]=0;
    tokenize();
}

int goodboy_translate(int argc, char **argv, FILE *destination) {
    if(argc==3 && !strcmp(argv[1],"--read-experience"))return action_memory(argv[2]);
    if(argc>1 && (!strcmp(argv[1],"--study") || !strcmp(argv[1],"--infer") ||
       !strcmp(argv[1],"--questions") || !strcmp(argv[1],"--reflect")))return es_cli(argc,argv);
    if(argc==3 && !strcmp(argv[1],"--band-grid"))return xt_band(xt_radius(argv[2]));
    if(argc==3 && !strcmp(argv[1],"--input-grid"))return xt_grid(xt_radius(argv[2]));
    if(argc==5 && !strcmp(argv[1],"--sample-grid"))return xt_train(xt_radius(argv[2]),argv[3],argv[4]);
    if(argc==4 && !strcmp(argv[1],"--render-grid"))return xt_render(argv[3],xt_radius(argv[2]));
    if(argc==2 && !strcmp(argv[1],"--dream"))return kd_dream();
    if(argc>1 && (!strcmp(argv[1],"--induce") || !strcmp(argv[1],"--absorb") || !strcmp(argv[1],"--vocabulary")))return k_cmd(argc,argv);
    if(argc==4 && !strcmp(argv[1],"--discover"))return odiscover(argv[2],argv[3]);
    if(argc==4 && !strcmp(argv[1],"--calibrate")) {
        char *tail;long n=strtol(argv[3],&tail,10);
        if(*tail || n<1 || n>10000)ob_fail("expected 1..10000 initializations");
        return ocalibrate(argv[2],(int)n);
    }
    out = destination;
    int check=0, first=1;
    int live=argc>1 && !strcmp(argv[1],"--controller-shape");
    int support=argc>1 && !strcmp(argv[1],"--experience-shape");
    int shape=live || support || (argc>1 && !strcmp(argv[1],"--action-shape"));
    if(shape)first++;
    for(;first<argc;first++) {
        if(!strcmp(argv[first],"--check"))check=1;
        else if(!strcmp(argv[first],"--explain"))hexplain=1;
        else if(!strcmp(argv[first],"--discovery=source"))gd_mode=GD_SOURCE;
        else if(!strcmp(argv[first],"--discovery=once"))gd_mode=GD_ONCE;
        else if(!strcmp(argv[first],"--discovery=basic"))gd_mode=GD_BASIC;
        else if(!strcmp(argv[first],"--discovery=passive"))gd_mode=GD_PASSIVE;
        else if(!strcmp(argv[first],"--history=batch"))hmode=H_BATCH;
        else if(!strcmp(argv[first],"--history=tree"))ed_tree_only=1;
        else if(!strcmp(argv[first],"--history=source"))hmode=H_SOURCE_ONLY;
        else break;
    }
    for (int i = first; i < argc; ++i) {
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
    }
    if (!nmodule) { fputs("goodboy: no source declarations\n",stderr); return 1; }
    if(shape)return action_shape(support ? 2 : live);
    WorldSyntax syntax={0};
    if (town_collect(&syntax)) {
        town_generate(&syntax);
        load_world_library(syntax.name,"GOODBOY_WORLD_LIBRARY");
        if (syntax.moves) load_world_library(syntax.name,"GOODBOY_SEEK_LIBRARY");
        if (syntax.analyze) load_world_library(syntax.name,"GOODBOY_BARRIER_LIBRARY");
    }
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
