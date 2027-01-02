/*
 * cc -std=c11 -O2 tests/native43/channel.c -o channel
 * channel train|blind CC ORACLE KIND SEED NEWDIR
 * NEWDIR already exists. The compiler receives only absolute output paths
 * and its calibration limit. C, O and B in the log mean compiler, oracle
 * and bridge. P lines carry the initial token, step and raw program reply.
 * The optional second hidden fraction goes to blind-w.csv. The original
 * blind.csv schema and the unmodified replies in the transcript stay intact.
 * Every result file is new. Reading blind-private is a separate last step.
 */
#define _DARWIN_C_SOURCE 1
#define _DEFAULT_SOURCE 1
#define _POSIX_C_SOURCE 200809L
#define _XOPEN_SOURCE 700
#include <sys/types.h>
#include <sys/resource.h>
#include <sys/stat.h>
#include <sys/wait.h>
#include <ctype.h>
#include <errno.h>
#include <fcntl.h>
#include <inttypes.h>
#include <limits.h>
#include <signal.h>
#include <stdarg.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>

enum { SAMPLES = 32, STEPS = 64, LINE = 512, DIGITS = 42, FIELDS = 8 };
__extension__ typedef unsigned __int128 Magnitude;
typedef struct { char n[DIGITS], d[DIGITS]; } Rat;
typedef struct {
    char token[33];
    Rat reading;
    uint64_t count;
    int joined, initial;
} Snapshot;
typedef struct {
    char token[33];
    int x;
    Rat r, z, w;  /* Empty w.d for a four-field prediction. */
} Prediction;
typedef struct {
    pid_t pid;
    FILE *to, *from;
    const char *role;
    unsigned index, snapshots, appends, initials, steps;
    uint64_t start;
} Child;

static char dir[PATH_MAX], compiler[PATH_MAX], oracle[PATH_MAX];
static char source[PATH_MAX], plan[PATH_MAX], program[PATH_MAX], hidden[PATH_MAX];
static FILE *logfile, *costs;
static Child cc, ref, app;
static Snapshot *table;
static size_t capacity, used;
static Prediction samples[SAMPLES][STEPS+1];
static uint64_t rng;
static int blind;

static _Noreturn void fail(const char *fmt, ...) {
    va_list args;
    va_start(args,fmt);
    fputs("channel: ",stderr);
    vfprintf(stderr,fmt,args);
    fputc('\n',stderr);
    va_end(args);
    exit(2);
}

static _Noreturn void sysfail(const char *where) {
    fail("%s: %s",where,strerror(errno));
}

static uint64_t now(void) {
    struct timespec ts;
    if (clock_gettime(CLOCK_MONOTONIC,&ts)) sysfail("clock");
    return (uint64_t)ts.tv_sec*1000000000u+(uint64_t)ts.tv_nsec;
}

static uint64_t micros(struct timeval t) {
    return (uint64_t)t.tv_sec*1000000u+(uint64_t)t.tv_usec;
}

static void filename(char *dst,const char *leaf) {
    int n=snprintf(dst,PATH_MAX,"%s/%s",dir,leaf);
    if (n<0 || n>=PATH_MAX) fail("path too long");
}

static void cloexec(int fd) {
    if (fcntl(fd,F_SETFD,FD_CLOEXEC)<0) sysfail("FD_CLOEXEC");
}

static FILE *fresh(const char *leaf) {
    char name[PATH_MAX];
    filename(name,leaf);
    int fd=open(name,O_CREAT|O_EXCL|O_WRONLY,0600);
    if (fd<0) sysfail(name);
    cloexec(fd);
    FILE *f=fdopen(fd,"w");
    if (!f) sysfail(name);
    return f;
}

static void cleanup(void) {
    Child *children[]={&cc,&ref,&app};
    for (unsigned i=0;i<3;i++) if (children[i]->pid>0) {
        pid_t p=children[i]->pid;
        kill(p,SIGKILL);
        while (waitpid(p,NULL,0)<0 && errno==EINTR) {}
    }
    free(table);
}

static void launch(Child *child,const char *role,unsigned index,const char *exe,
                   const char *a,const char *b,const char *c,const char *d,
                   const char *e,const char *f) {
    int in[2],out[2];
    if (pipe(in)<0 || pipe(out)<0) sysfail("pipe");
    *child=(Child){.role=role,.index=index,.start=now()};
    pid_t p=fork();
    if (p<0) sysfail("fork");
    if (!p) {
        signal(SIGPIPE,SIG_DFL);
        if (chdir(dir)<0 || dup2(in[0],STDIN_FILENO)<0 ||
            dup2(out[1],STDOUT_FILENO)<0) { perror("channel setup"); _exit(126); }
        for (unsigned i=0;i<2;i++) {
            if (in[i]>1) close(in[i]);
            if (out[i]>1) close(out[i]);
        }
        execl(exe,exe,a,b,c,d,e,f,(char *)NULL);
        perror(exe);
        _exit(127);
    }
    child->pid=p;
    close(in[0]); close(out[1]);
    cloexec(in[1]); cloexec(out[0]);
    child->to=fdopen(in[1],"w");
    child->from=fdopen(out[0],"r");
    if (!child->to || !child->from) sysfail("fdopen");
}

static void measure(const Child *child,const struct rusage *r,int code) {
    uint64_t rss=(uint64_t)r->ru_maxrss;
#ifndef __APPLE__
    rss*=1024;
#endif
    if (fprintf(costs,"%s,%u,%u,%u,%u,%u,%" PRIu64 ",%" PRIu64 ",%" PRIu64 ",%d\n",
                child->role,child->index,child->snapshots,child->appends,
                child->initials,child->steps,micros(r->ru_utime)+micros(r->ru_stime),
                (now()-child->start+500)/1000,rss,code)<0 || fflush(costs)) sysfail("cost CSV");
}

static void finish(Child *child) {
    if (child->to) { fclose(child->to); child->to=NULL; }
    fclose(child->from); child->from=NULL;
    struct rusage r;
    int status;
    while (wait4(child->pid,&status,0,&r)<0) if (errno!=EINTR) sysfail("wait4");
    child->pid=0;
    int code=WIFEXITED(status)?WEXITSTATUS(status):128+WTERMSIG(status);
    measure(child,&r,code);
    if (code) {
        fprintf(stderr,"channel: %s %u exited with status %d\n",child->role,child->index,code);
        exit(code);
    }
}

/* Reject embedded zeroes, missing terminators and oversized records. */
static int read_line(FILE *f,char *line,const char *role) {
    size_t n=0;
    int c;
    while ((c=fgetc(f))!=EOF) {
        if (c=='\n') {
            if (n && line[n-1]=='\r') --n;
            line[n]=0;
            return 1;
        }
        if (!c || n+1>=LINE) fail("invalid or oversized %s record",role);
        line[n++]=(char)c;
    }
    if (ferror(f)) sysfail(role);
    if (n) fail("unterminated %s record",role);
    return 0;
}

static void send_line(Child *child,const char *line) {
    if (fprintf(child->to,"%s\n",line)<0 || fflush(child->to)) {
        finish(child);
        fail("%s closed its input",child->role);
    }
}

static int split(char *line,char **word) {
    int n=0;
    char *p=line;
    while (*p) {
        p+=strspn(p," \t");
        if (!*p) break;
        if (n==FIELDS) fail("too many fields");
        word[n++]=p;
        p+=strcspn(p," \t");
        if (*p) *p++=0;
    }
    return n;
}

static uint64_t number(const char *s) {
    char *end;
    if (!isdigit((unsigned char)*s)) fail("bad nonnegative integer: %s",s);
    errno=0;
    unsigned long long v=strtoull(s,&end,10);
    if (errno || *end) fail("bad nonnegative integer: %s",s);
    return (uint64_t)v;
}

static void check_append(const char *s) {
    if (*s=='-' || *s=='+') ++s;
    if (number(s)>1000) fail("append outside [-1000,1000]");
}

static Magnitude magnitude(const char *s) {
    if (*s=='-' || *s=='+') ++s;
    if (!*s) fail("missing digits");
    Magnitude v=0;
    for (;*s;++s) {
        unsigned d=(unsigned)(*s-'0');
        if (d>9 || v>(~(Magnitude)0-d)/10) fail("invalid 128-bit integer");
        v=v*10+d;
    }
    return v;
}

static Rat rational(const char *n,const char *d) {
    if (strlen(n)>=DIGITS || strlen(d)>=DIGITS || !magnitude(d)) fail("bad fraction %s/%s",n,d);
    (void)magnitude(n);
    Rat r;
    strcpy(r.n,n); strcpy(r.d,d);
    return r;
}

/* Compare reduced unsigned magnitudes and signs. Even products of two
   valid 128-bit protocol integers need not fit in a 128-bit integer. */
static Magnitude gcd(Magnitude a,Magnitude b) {
    while (b) { Magnitude rest=a%b; a=b; b=rest; }
    return a;
}

static void decimal(char *dst,Magnitude x,int negative) {
    char digits[DIGITS];
    size_t n=0;
    if (negative && x) *dst++='-';
    do { digits[n++]=(char)('0'+x%10); x/=10; } while (x);
    while (n) *dst++=digits[--n];
    *dst=0;
}

/* Canonicalize the additional CSV observation without changing the raw
   initializer passed to the program or narrowing a 128-bit protocol value. */
static Rat reduced(Rat r) {
    Magnitude n=magnitude(r.n),d=magnitude(r.d),g=gcd(n,d);
    Rat result={0};
    decimal(result.n,n/g,(r.n[0]=='-')^(r.d[0]=='-'));
    decimal(result.d,d/g,0);
    return result;
}

static int equal(Rat a,Rat b) {
    Magnitude x=magnitude(a.n),y=magnitude(a.d),u=magnitude(b.n),v=magnitude(b.d);
    if (!x || !u) return x==u;
    if (((a.n[0]=='-')^(a.d[0]=='-'))!=((b.n[0]=='-')^(b.d[0]=='-'))) return 0;
    Magnitude g=gcd(x,y),h=gcd(u,v);
    return x/g==u/h && y/g==v/h;
}

static size_t slot(const char *token) {
    uint64_t h=14695981039346656037ull;
    for (unsigned i=0;i<32;i++) h=(h^(unsigned char)token[i])*1099511628211ull;
    size_t pos=(size_t)h&(capacity-1);
    while (table[pos].token[0] && strcmp(token,table[pos].token)) pos=(pos+1)&(capacity-1);
    return pos;
}

static Snapshot *lookup(const char *token,int add) {
    if (strlen(token)!=32 || strspn(token,"0123456789abcdefABCDEF")!=32) fail("invalid token");
    if (!capacity || (add && used>=capacity/2)) {
        size_t n=capacity;
        Snapshot *old=table;
        capacity=n?2*n:256;
        table=calloc(capacity,sizeof *table);
        if (!table) sysfail("snapshot table");
        for (size_t i=0;i<n;i++) if (old[i].token[0]) table[slot(old[i].token)]=old[i];
        free(old);
    }
    Snapshot *s=table+slot(token);
    if (!s->token[0]) {
        if (!add) fail("unknown token %s",token);
        ++used;
        strcpy(s->token,token);
    }
    return s;
}

static void record(const char *format,...) {
    va_list args;
    va_start(args,format);
    int written=vfprintf(logfile,format,args);
    va_end(args);
    if (written<0 || fflush(logfile)) sysfail("transcript");
}

static void exchange(const char *line,char *token,int calibrating) {
    char reply[LINE],copy[LINE],*v[FIELDS];
    send_line(&ref,line);
    if (!read_line(ref.from,reply,"oracle")) {
        finish(&ref);
        fail("oracle stopped before reply");
    }
    record("O %s\n",reply);
    strcpy(copy,reply);
    if (split(copy,v)!=3) fail("oracle reply needs TOKEN NUM DEN");
    Snapshot *s=lookup(v[0],1);
    Rat measured=rational(v[1],v[2]);
    if (s->reading.d[0] && !equal(measured,s->reading)) fail("inconsistent oracle token");
    s->reading=measured;
    if (token) strcpy(token,s->token);
    if (calibrating) send_line(&cc,reply);
}

static void discover(void) {
    char line[LINE],copy[LINE],*v[FIELDS];
    while (read_line(cc.from,line,"compiler")) {
        record("C %s\n",line);
        strcpy(copy,line);
        int n=split(copy,v);
        if (n==1 && !strcmp(v[0],"S")) {
            ++cc.snapshots; ++ref.snapshots;
        } else if (n==3 && !strcmp(v[0],"A")) {
            (void)lookup(v[1],0);
            check_append(v[2]);
            ++cc.appends; ++ref.appends;
        } else if (blind && (n==6 || n==8) && !strcmp(v[0],"I")) {
            if (cc.initials>=SAMPLES) fail("too many initial records");
            Snapshot *s=lookup(v[1],0);
            if (s->initial) fail("duplicate initial record");
            s->initial=1;
            Prediction *head=&samples[cc.initials++][0];
            strcpy(head->token,s->token);
            head->r=rational(v[2],v[3]);
            head->z=rational(v[4],v[5]);
            if (n==8) head->w=rational(v[6],v[7]);
            continue;
        } else fail("invalid compiler request: %s",line);
        exchange(line,NULL,1);
    }
    finish(&cc);
    if (blind && cc.initials!=SAMPLES) fail("expected %d snapshots, received %u",SAMPLES,cc.initials);
}

static int next_input(void) {
    rng+=UINT64_C(0x9e3779b97f4a7c15);
    uint64_t x=rng;
    x=(x^(x>>30))*UINT64_C(0xbf58476d1ce4e5b9);
    x=(x^(x>>27))*UINT64_C(0x94d049bb133111eb);
    return (int)((x^(x>>31))%2001)-1000;
}

/* The compiler is already gone. Every chain starts at its own I token. */
static void collect(void) {
    for (unsigned i=0;i<SAMPLES;i++) {
        for (unsigned j=1;j<=STEPS;j++) {
            Prediction *p=&samples[i][j];
            p->x=next_input();
            char line[LINE];
            snprintf(line,sizeof line,"A %s %d",samples[i][j-1].token,p->x);
            record("B %s\n",line);
            ++ref.appends; ++ref.steps;
            exchange(line,p->token,0);
        }
    }
}

static void predict(unsigned i) {
    Prediction *head=samples[i];
    int extended=head->w.d[0]!=0;
    launch(&app,"program",i+1,program,head->r.n,head->r.d,head->z.n,head->z.d,
           extended ? head->w.n : NULL,extended ? head->w.d : NULL);
    for (unsigned j=1;j<=STEPS;j++) {
        char line[32];
        snprintf(line,sizeof line,"%d",head[j].x);
        send_line(&app,line);
    }
    if (fclose(app.to)) sysfail("close program input");
    app.to=NULL;
    char line[LINE],*v[FIELDS];
    while (read_line(app.from,line,"program")) {
        unsigned j=++app.steps;
        record("P %s %u %s\n",head->token,j,line);
        if (j>STEPS || split(line,v)!=(extended ? 6 : 4))
            fail("bad prediction for %s step %u",head->token,j);
        head[j].r=rational(v[0],v[1]);
        head[j].z=rational(v[2],v[3]);
        if (extended) head[j].w=rational(v[4],v[5]);
    }
    finish(&app);
    if (app.steps!=STEPS) fail("short predictions for %s (%u)",head->token,app.steps);
}

/* First and only private-file read. Neither predictions nor validation
   queries can depend on the counts in the oracle's private output. */
static int evaluate(void) {
    FILE *f=fopen(hidden,"r");
    if (!f) sysfail(hidden);
    char line[LINE],*v[FIELDS];
    while (read_line(f,line,"private")) {
        if (split(line,v)!=4) fail("bad private record");
        Snapshot *s=lookup(v[0],0);
        uint64_t count=number(v[1]);
        if ((s->joined && s->count!=count) || !equal(s->reading,rational(v[2],v[3])))
            fail("inconsistent private record for %s",s->token);
        s->joined=1; s->count=count;
    }
    if (fclose(f)) sysfail(hidden);
    FILE *csv=fresh("blind.csv");
    FILE *extra=NULL;
    fputs("token,step,input,ref_token,pred_rn,pred_rd,true_rn,true_rd,pred_zn,pred_zd,count,ok\n",csv);
    unsigned errors=0;
    for (unsigned i=0;i<SAMPLES;i++) {
        for (unsigned j=0;j<=STEPS;j++) {
            Prediction *p=&samples[i][j];
            Snapshot *s=lookup(p->token,0);
            if (!s->joined) fail("missing count for %s",s->token);
            int ok=equal(p->r,s->reading);
            if (!ok && !errors++)
                fprintf(stderr,"channel: mismatch at token %s step %u: %s/%s vs %s/%s\n",
                        samples[i][0].token,j,p->r.n,p->r.d,s->reading.n,s->reading.d);
            fprintf(csv,"%s,%u,",samples[i][0].token,j);
            if (j) fprintf(csv,"%d",p->x);
            fprintf(csv,",%s,%s,%s,%s,%s,%s,%s,%" PRIu64 ",%d\n",s->token,p->r.n,p->r.d,
                    s->reading.n,s->reading.d,p->z.n,p->z.d,s->count,ok);
            if (p->w.d[0]) {
                if (!extra) {
                    extra=fresh("blind-w.csv");
                    fputs("token,step,pred_wn,pred_wd\n",extra);
                }
                Rat w=reduced(p->w);
                fprintf(extra,"%s,%u,%s,%s\n",samples[i][0].token,j,w.n,w.d);
            }
        }
    }
    if (ferror(csv) || fclose(csv)) sysfail("blind.csv");
    if (extra && (ferror(extra) || fclose(extra))) sysfail("blind-w.csv");
    if (errors) fprintf(stderr,"channel: %u incorrect readings\n",errors);
    return errors!=0;
}

int main(int argc,char **argv) {
    if (argc!=7 || (strcmp(argv[1],"train") && strcmp(argv[1],"blind"))) {
        fprintf(stderr,"usage: %s train|blind CC ORACLE KIND SEED NEWDIR\n",argv[0]);
        return 2;
    }
    Child bridge={.role="bridge",.start=now()};
    blind=!strcmp(argv[1],"blind");
    rng=number(argv[5])^UINT64_C(0xd1b54a32d192ed03);
    if (!realpath(argv[6],dir)) sysfail(argv[6]);
    if (!realpath(argv[2],compiler)) sysfail(argv[2]);
    if (!realpath(argv[3],oracle)) sysfail(argv[3]);
    filename(source,"program.boy");
    filename(plan,"plan");
    filename(program,"program");
    filename(hidden,blind?"blind-private":"private");
    if (atexit(cleanup)) fail("atexit");
    signal(SIGPIPE,SIG_IGN);
    logfile=fresh(blind?"blind.log":"train.log");
    costs=fresh(blind?"blind-cost.csv":"train-cost.csv");
    fputs("role,index,s,a,i,steps,cpu_us,wall_us,rss_bytes,status\n",costs);
    if (fflush(costs)) sysfail("cost CSV");
    if (blind) launch(&cc,"compiler",0,compiler,"--calibrate",plan,"32",NULL,NULL,NULL);
    else launch(&cc,"compiler",0,compiler,"--discover",source,plan,NULL,NULL,NULL);
    launch(&ref,"oracle",0,oracle,argv[4],argv[1],argv[5],hidden,NULL,NULL);
    discover();
    if (blind) collect();
    if (fclose(ref.to)) sysfail("close oracle input");
    ref.to=NULL;
    char extra[LINE];
    if (read_line(ref.from,extra,"oracle")) fail("unsolicited oracle output: %s",extra);
    finish(&ref);
    int result=0;
    if (blind) {
        for (unsigned i=0;i<SAMPLES;i++) predict(i);
        result=evaluate();
    }
    struct rusage self;
    if (getrusage(RUSAGE_SELF,&self)) sysfail("getrusage");
    bridge.snapshots=cc.snapshots; bridge.appends=cc.appends;
    bridge.initials=cc.initials; bridge.steps=ref.steps;
    measure(&bridge,&self,result);
    if (fclose(logfile) || fclose(costs)) sysfail("closing result files");
    return result;
}
