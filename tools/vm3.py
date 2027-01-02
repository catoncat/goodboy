"""Emit or run a one-core ablation of the Goodboy stack interpreter.

All versions assemble the text on every call. The sole Goodboy-specific
construct used here is the job declaration, replaced by the corresponding
C signature. This separates the interpreter from stdin and output timings.
"""

import argparse
import os
from pathlib import Path
import re
from statistics import median
import subprocess
import tempfile
from time import monotonic_ns


ROOT = Path(__file__).resolve().parents[1]
JOB = ROOT / "fighters/goodboy/jobs/vm.boy"
HEADER = r"""#define _POSIX_C_SOURCE 200809L
#include <stdint.h>
#include <stdlib.h>
#include <stdio.h>
#include <string.h>
#include <time.h>
#include <ctype.h>
typedef uint32_t U;
static void fail(const char *why) { puts(why); exit(2); }

"""
STANDARD = r"""job vm(seed, loops) {
    char program[] =
        "get 0 push 1664525 mul push 1013904223 add set 0 "
        "get 0 push 13 shr push 255 and set 2 "
        "get 2 load get 0 xor get 2 store "
        "get 1 get 2 load add set 1 "
        "get 3 push 4294967295 add set 3 "
        "get 3 jump 0 halt";
    enum { Push, Get, Set, Load, Store, Add, Mul, Xor, And, Shr, Jump, Halt };
    const char *names[] = {"push","get","set","load","store","add",
                           "mul","xor","and","shr","jump","halt"};
    typedef struct { U op, arg; } Instruction;
    Instruction code[sizeof program];
    U n = 0;
    for (char *t = strtok(program, " "); t; t = strtok(NULL, " ")) {
        if (isdigit(*t)) code[n-1].arg = (U)strtoul(t, NULL, 10);
        else {
            U k = 0;
            while (k <= Halt && strcmp(t, names[k])) k++;
            if (k > Halt) fail("unknown instruction");
            code[n++] = (Instruction){k, 0};
        }
    }
    U slots[] = {seed, 0, 0, loops}, mem[256] = {0}, stack[sizeof program];
"""
LOOPS = {
    "old": r"""    U pc = 0, *sp = stack;
    if (!loops) return 0;
    for (;;) {
        U op = code[pc].op, arg = code[pc++].arg, b;
        switch (op) {
        case Push: *sp++ = arg; break;
        case Get: *sp++ = slots[arg]; break;
        case Set: slots[arg] = *--sp; break;
        case Load: sp[-1] = mem[sp[-1]]; break;
        case Store: b = *--sp; mem[b] = *--sp; break;
        case Jump: if (*--sp) pc = arg; break;
        case Halt: return slots[1];
        default:
            b = *--sp;
            U *a = sp - 1;
            switch (op) {
            case Add: *a += b; break;
            case Mul: *a *= b; break;
            case Xor: *a ^= b; break;
            case And: *a &= b; break;
            case Shr: *a >>= b; break;
            }
        }
    }
}
""",
    "flat": r"""    U pc = 0, *sp = stack;
    if (!loops) return 0;
    for (;;) {
        U arg = code[pc].arg;
        switch (code[pc++].op) {
        case Push: *sp++ = arg; break;
        case Get: *sp++ = slots[arg]; break;
        case Set: slots[arg] = *--sp; break;
        case Load: sp[-1] = mem[sp[-1]]; break;
        case Store: mem[sp[-1]] = sp[-2]; sp -= 2; break;
        case Jump: if (*--sp) pc = arg; break;
        case Halt: return slots[1];
        case Add: --sp; sp[-1] += *sp; break;
        case Mul: --sp; sp[-1] *= *sp; break;
        case Xor: --sp; sp[-1] ^= *sp; break;
        case And: --sp; sp[-1] &= *sp; break;
        case Shr: --sp; sp[-1] >>= *sp; break;
        }
    }
}
""",
    "top": r"""    U pc = 0, top = 0, *sp = stack;
    if (!loops) return 0;
    for (;;) {
        U arg = code[pc].arg;
        switch (code[pc++].op) {
        case Push: *sp++ = top; top = arg; break;
        case Get: *sp++ = top; top = slots[arg]; break;
        case Set: slots[arg] = top; top = *--sp; break;
        case Load: top = mem[top]; break;
        case Store: mem[top] = *--sp; top = *--sp; break;
        case Jump: if (top) pc = arg; top = *--sp; break;
        case Halt: return slots[1];
        case Add: top += *--sp; break;
        case Mul: top *= *--sp; break;
        case Xor: top ^= *--sp; break;
        case And: top &= *--sp; break;
        case Shr: top = *--sp >> top; break;
        }
    }
}
""",
    "chunk": r"""    Instruction *pc = code;
    U top = 0, below = 0, *sp = stack;
    if (!loops) return 0;
    for (;;) {
        Instruction i = *pc++;
        // Push and Get only produce values. Consume any run of them, then
        // execute the next instruction at its original jump address.
        while (i.op <= Get) {
            *sp++ = below;
            below = top;
            top = i.op == Push ? i.arg : slots[i.arg];
            i = *pc++;
        }
        switch (i.op) {
        case Load: top = mem[top]; continue;
        case Halt: return slots[1];
        case Store: mem[top] = below; top = *--sp; break;
        case Set: slots[i.arg] = top; top = below; break;
        case Jump: if (top) pc = code + i.arg; top = below; break;
        case Add: top += below; break;
        case Mul: top *= below; break;
        case Xor: top ^= below; break;
        case And: top &= below; break;
        case Shr: top = below >> top; break;
        }
        // Every path reaching here needs one refill. Store already popped
        // a second value. Load and Halt bypass this step.
        below = *--sp;
    }
}
""",
}

HARNESS = r"""static inline double stamp(void) {
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC,&ts);
    return ts.tv_sec*1e9+ts.tv_nsec;
}
int main(void) {
    enum { N=sizeof f/sizeof *f, R=11 };
    U sizes[]={50000,50,997};
    for (U t=0;t<3;t++) {
        U loops=sizes[t], reps=135000 / (loops + 32) + 1;
        double times[N][R];
        for(U r=0;r<R;r++) {
            U base=0;
            for(U k=0;k<N;k++) {
                U j=(r+k)%N;
                Task cp=f[j];
                U total=0;
                double time=stamp();
                for(U x=0;x<reps;x++) total = 31 * total + cp(97531*(r+1)+x,loops);
                time = stamp()-time;
                if (k==0)base=total;
                if(total!=base){fprintf(stderr,"mismatch %s at %u loops\n",label[j],loops);return 1;}
                times[j][r]=time/reps;
            }
        }
        printf("%u loops",loops);
        for(U j=0;j<N;j++) {
            double *v=times[j];
            for(U a=1;a<R;a++) for(U b=a; b && v[b-1]>v[b]; --b){
               double x=v[b];v[b]=v[b-1];v[b-1]=x;
            }
            printf(" %s %.0fns %.3fx",label[j],v[R/2],times[0][R/2]/v[R/2]);
        }
        puts("");
    }
    return 0;
}
"""

OTHER = {
    "deep": "get 0 push 117 get 1 push 215 get 3 push 43 mul xor add mul xor set 1",
    "memory": "get 3 push 255 and set 2 get 1 get 2 load add get 0 xor get 2 store "
              "get 2 load set 1",
}


def generate(workload):
    variants = {name: STANDARD + body for name, body in LOOPS.items()}
    variants["two"] = JOB.read_text()
    functions = []
    for name, source in variants.items():
        if source.count("job vm(seed, loops)") != 1:
            raise ValueError("review the new VM entry point")
        if workload in OTHER:
            text = OTHER[workload] + " get 3 push 4294967295 add set 3 get 3 jump 0 halt"
            source, count = re.subn(r'char program\[\]\s*=\s*[^;]*;', f'char program[] = "{text}";', source)
            if count != 1:
                raise ValueError("review the new assembly format")
        functions.append(source.replace("job vm(seed, loops)", f"static U {name}(U seed, U loops)"))
    return "\n".join([HEADER, *functions,
                      "typedef U (*Task)(U,U);",
                      "static Task f[]={" + ", ".join(variants) + "};",
                      "static const char *label[]={" + ", ".join(f'"{name}"' for name in variants) + "};",
                      HARNESS])


def whole(d, compiler):
    baseline = d / "vm.boy"
    baseline.write_text(STANDARD + LOOPS["old"])
    programs = (d / "old", d / "chosen")
    for app, source in zip(programs, (baseline, JOB), strict=True):
        subprocess.run([compiler, "release", app, source], check=True)
    times = {app: [] for app in programs}
    count = 31
    for r in range(8):
        feed = "".join(f"vm {(r + j * 309715307) & 0xffffffff} 50000\n" for j in range(count))
        answers = []
        for app in (programs if r % 2 == 0 else programs[::-1]):
            start = monotonic_ns()
            answers.append(subprocess.check_output([app], input=feed, text=True, timeout=20))
            times[app].append((monotonic_ns() - start) / count)
        if len(answers[0].splitlines()) != count or answers[0] != answers[1]:
            raise ValueError(f"release answers differ in round {r}")
    baseline_ns, chosen_ns = (median(times[app]) for app in programs)
    print(f"release, 8 paired runs of {count} requests each, 50000 loops, including launch and I/O")
    print(f"old {baseline_ns:.0f}ns chosen {chosen_ns:.0f}ns {baseline_ns / chosen_ns:.3f}x")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    modes = p.add_mutually_exclusive_group()
    modes.add_argument("--emit", type=Path, help="write a standalone C11 experiment instead of running it")
    modes.add_argument("--release", type=Path, help="compare the unmodified jobs via this Goodboy compiler")
    p.add_argument("--workload", choices=("official", *OTHER), default="official")
    args = p.parse_args()
    if args.emit:
        args.emit.write_text(generate(args.workload))
        return
    with tempfile.TemporaryDirectory(prefix="vm3-bench-") as temp:
        if args.release:
            if args.workload != "official":
                p.error("--release always uses the original job")
            whole(Path(temp), args.release)
            return
        src = Path(temp) / "bench.c"
        app = Path(temp) / "bench"
        src.write_text(generate(args.workload))
        subprocess.run([os.environ.get("CC", "cc"), "-std=c11", "-Wall", "-Werror", "-O3",
                        src, "-o", app], check=True)
        subprocess.run([app], check=True, timeout=30)


if __name__ == "__main__":
    main()
