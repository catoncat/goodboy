#!/bin/sh
# Run from the repository root. The destination must be a new empty directory.
# nice -n 15 sh tests/native43/watch.sh "$(mktemp -d)" /absolute/path/to/goodboy
set -eu
set -C
umask 077
export LC_ALL=C
if [ "$#" -lt 1 ] || [ "$#" -gt 2 ] || [ ! -d "$1" ] || [ ! -w "$1" ]; then
    echo "usage: $0 EMPTY_DIRECTORY [GOODBOY]" >&2
    exit 2
fi
out=$(cd "$1" && pwd -P)
if [ -n "$(ls -A "$out")" ]; then
    echo "destination is not empty: $out" >&2
    exit 2
fi
gb=${2:-build/goodboy}
case "$gb" in /*) ;; *) gb="$(pwd -P)/$gb" ;; esac
[ -x "$gb" ] || { echo "cannot execute $gb" >&2; exit 2; }
T=tests/native43
mkdir "$out/tmp"
TMPDIR="$out/tmp"
export TMPDIR
"$gb" --version > "$out/version"
cc -O2 -std=c11 "$T/oracle.c" -o "$out/oracle"
cc -O2 -std=c11 "$T/bench.c" -o "$out/bench"

# Measure the release command once. Its wall time includes child compilation
# and linking. Child accounting is the host's wait4 report for the driver.
cat > "$out/measure.c" <<'C'
#define _DEFAULT_SOURCE 1
#define _DARWIN_C_SOURCE 1
#define _POSIX_C_SOURCE 200809L
#include <sys/types.h>
#include <sys/resource.h>
#include <sys/stat.h>
#include <sys/wait.h>
#include <errno.h>
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>
#include <unistd.h>

static uint64_t ns(void) {
    struct timespec time;
    if (clock_gettime(CLOCK_MONOTONIC,&time)) { perror("clock"); exit(1); }
    return (uint64_t)time.tv_sec*1000000000+time.tv_nsec;
}
static uint64_t us(struct timeval time) {
    return (uint64_t)time.tv_sec*1000000+time.tv_usec;
}
int main(int argc, char **argv) {
    if (argc<6) return 2;
    uint64_t start=ns();
    pid_t child=fork();
    if (child<0) { perror("fork"); return 1; }
    if (!child) {
        if (dup2(2,1)<0) _exit(126);
        execv(argv[2],argv+2);
        perror(argv[2]); _exit(127);
    }
    struct rusage usage;
    int status;
    while (wait4(child,&status,0,&usage)<0) {
        if (errno!=EINTR) { perror("wait4"); return 1; }
    }
    uint64_t wall=(ns()-start+500)/1000;
    if (!WIFEXITED(status)) return 128+WTERMSIG(status);
    if (WEXITSTATUS(status)) return WEXITSTATUS(status);
    struct stat info;
    if (stat(argv[4],&info)<0) { perror(argv[4]); return 1; }
    printf("%s,%" PRIu64 ",%" PRIu64 ",%" PRIu64 "\n",argv[1],
           us(usage.ru_utime)+us(usage.ru_stime),wall,(uint64_t)info.st_size);
    return fflush(stdout)!=0;
}
C
cc -std=c11 -O2 "$out/measure.c" -o "$out/measure"
printf 'impl,cpu_us,wall_us,exe_bytes\n' > "$out/build.csv"
build_one() {
    label=$1
    shift
    "$out/measure" "$label" "$gb" release "$out/$label" "$@" >> "$out/build.csv"
    "$gb" emit --explain "$@" > "$out/$label.c" 2> "$out/$label.plan"
}
build_one hand "$T/parcel-hand.boy"
build_one batch --history=batch examples/parcels.boy
build_one native examples/parcels.boy
build_one direct --history=source "$T/explicit.boy"

# Keep a hard upper bound on all lines passed to batch in the exhaustive
# check. Only the three incremental executables ever see the stress cases.
"$out/oracle" generate > "$out/all.in"
awk 'length($0)<=64' "$out/all.in" > "$out/short.in"
awk 'length($0)>64' "$out/all.in" > "$out/long.in"
printf 'suite,lines,answers,max_chars,programs\n' > "$out/checks.csv"
verify() {
    suite=$1
    shift
    input="$out/$suite.in"
    expected="$out/$suite.expected"
    "$out/oracle" answers < "$input" > "$expected"
    for exe in "$@"; do
        "$out/$exe" < "$input" > "$out/$suite.$exe.out"
        cmp "$expected" "$out/$suite.$exe.out"
    done
    awk -v suite="$suite" -v programs="$*" '
        FNR==NR { lines++; if (length>longest) longest=length; next }
        { answers++ }
        END { if (!lines || !answers) exit 1
              print suite "," lines "," answers "," longest "," programs }
    ' "$input" "$expected" >> "$out/checks.csv"
}
verify short hand batch native direct
verify long hand native direct
"$out/bench" "$out/cases" "$out/hand" "$out/batch" "$out/native" "$out/direct" > "$out/runs.csv"

# Compare within one input before taking the median of the seven ratios.
awk -F, '
function med(k,    i,j,x,a) {
    for (i=1; i<=7; i++) {
        x=values[k,i]
        for (j=i; j>1 && a[j-1]>x; j--) a[j]=a[j-1]
        a[j]=x
    }
    return a[4]
}
NR==1 { next }
{
    key=$1 "/" $7
    if ($2<1 || $2>7 || seen[key,$2]++ || $8<=0 || $9<=0) exit 1
    values[key "/cpu",$2]=$8+0
    values[key "/wall",$2]=$9+0
    values[key "/rss",$2]=$10+0
}
END {
    if (NR!=85) exit 1
    split("append random rollback", modes, " ")
    split("hand batch native direct", impl, " ")
    print "mode,impl,cpu_us,wall_us,rss_bytes,impl_over_native_cpu,cpu_native_wins,impl_over_native_wall,wall_native_wins"
    for (i=1; i<=3; i++) for (j=1; j<=4; j++) {
        key=modes[i] "/" impl[j]; base=modes[i] "/native"
        cw=ww=0
        for (s=1; s<=7; s++) {
            if (!seen[key,s] || !seen[base,s]) exit 1
            cpu=values[key "/cpu",s]/values[base "/cpu",s]
            wall=values[key "/wall",s]/values[base "/wall",s]
            values["paired_cpu",s]=cpu
            values["paired_wall",s]=wall
            cw+=(cpu>1)
            ww+=(wall>1)
        }
        printf "%s,%s,%d,%d,%d,%.5f,%d,%.5f,%d\n",modes[i],impl[j],
               med(key "/cpu"),med(key "/wall"),med(key "/rss"),
               med("paired_cpu"),cw,med("paired_wall"),ww
    }
}' "$out/runs.csv" > "$out/summary.csv"
cat "$out/version" "$out/build.csv" "$out/checks.csv" "$out/summary.csv"
