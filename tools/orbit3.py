#!/usr/bin/env python3
"""Compare scheduling and layout of five-body interactions without approximate arithmetic.

Run from the workspace root after make kit. --emit DIR produces two self-contained
C programs for target machines without a development checkout. They share exactly
the same Goodboy lowering. Only states.c adds observers in the inner program.
"""
from pathlib import Path
import argparse
import json
import os
import re
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
FIX = ROOT / "tests"
JOB = ROOT / "fighters/goodboy/jobs/nbody.boy"


def candidates():
    original = (FIX / "orbit3-original.boy").read_text()
    tensor = (FIX / "orbit3-tensor.boy").read_text()
    direct = original.replace("            F u = vx[i], v = vy[i], w = vz[i];\n", "")
    for acc, dim in zip("uvw", "xyz"):
        direct = direct.replace(f"            v{dim}[i] = {acc};\n", "")
        direct = direct.replace(f"                {acc} -=", f"                v{dim}[i] -=")
    fused = original.replace("        }\n        each i in 5 {\n            x[i]", "            x[i]")
    empty = tensor.replace("each i in 4 {", "each i in 5 {", 1)
    particles = tensor.replace("F x[5][3] = {0}, v[5][3] = {0}, m[5] = {sun};",
        "struct { F x[3], v[3], m; } a[5] = {0}; a[0].m = sun;")
    particles = re.sub(r"([xvm])\[([ij])\]", r"a[\2].\1", particles)
    inline = tensor.replace("F p = m[j] * pull, q = m[i] * pull;\n                ", "")
    inline = inline.replace("d[k] * p;", "d[k] * (m[j] * pull);")
    inline = inline.replace("d[k] * q;", "d[k] * (m[i] * pull);")
    inline = inline.replace("sq(", "orbit_norm(")

    def columns(s):
        return s.replace("        each i in 4 {\n            for (U j = i + 1; j < 5; ++j) {",
                         "        for (U j = 1; j < 5; ++j) {\n            each i in j {", 1)

    def dot(s):
        return s[s.index("job nbody"):].replace(
            "F d[3];\n                each k in 3 { d[k] = x[i][k] - x[j][k]; }\n                F r2 = orbit_norm(d);",
            "F d[3], r2 = 0;\n                each k in 3 { d[k] = x[i][k] - x[j][k]; r2 += d[k]*d[k]; }"
        ).replace("energy += m[i] * orbit_norm(v[i]) / 2;",
            "F speed = 0;\n        each k in 3 { speed += v[i][k] * v[i][k]; }\n        energy += m[i] * speed / 2;").replace(
            "F d[3];\n            each k in 3 { d[k] = x[i][k] - x[j][k]; }\n            energy -= m[i] * m[j] / sqrt(orbit_norm(d));",
            "F r2 = 0;\n            each k in 3 { F d = x[i][k] - x[j][k]; r2 += d*d; }\n            energy -= m[i] * m[j] / sqrt(r2);")

    return {"orig": original, "direct": direct, "fused": fused, "soa00": empty,
            "soa004": tensor, "norm1": inline, "dot1": dot(inline), "dot1j": columns(dot(inline)),
            "aos004": particles, "aos00j": columns(particles), "fighter": JOB.read_text()}


def observe(s):
    if "x[5][3]" in s:
        values = "x[i][0],x[i][1],x[i][2],v[i][0],v[i][1],v[i][2],m[i]"
    elif "a[5]" in s:
        values = "a[i].x[0],a[i].x[1],a[i].x[2],a[i].v[0],a[i].v[1],a[i].v[2],a[i].m"
    else:
        mass = "mass" if "mass[5]" in s else "m"
        values = f"x[i],y[i],z[i],vx[i],vy[i],vz[i],{mass}[i]"
    ret = "    return (U)(fabs(energy)"
    if s.count(ret) != 1:
        raise ValueError("update state observer for changed nbody source")
    dump = ("    each i in 5 { F a7[] = {" + values +
            "}; memcpy(state+7*i,a7,sizeof(a7)); }\n    state[35]=energy;\n")
    return s.replace(ret, dump+ret)


def generate(frontend, tmp, variants, verify):
    parts = [HEADER]
    for key, source in variants.items():
        path = tmp / f"{key}.boy"
        path.write_text(observe(source) if verify else source)
        code = subprocess.check_output([frontend, path], text=True)
        # 0.3 emits its own entry point before the dispatch table. 0.2
        # placed main in the installed runtime instead.
        body = code[code.index("#line"):code.index("const RcEntry")].partition("\nint main(")[0] + "\n"
        body = body.replace("__ra_job_nbody", f"run_{key}")
        body = re.sub(r"\b(orbit_norm|orbit_delta|sq)\b", lambda m: key + "_" + m.group(), body)
        parts.append(body.replace(str(path), path.name))
    parts.append("static const struct { const char *name; U (*run)(U,U,U); } tests[] = {\n")
    parts.extend(f'{{"{k}",run_{k}}},\n' for k in variants)
    parts.append("};\n")
    if verify:
        answers = json.loads((ROOT/"evidence/upgrade/final.json").read_text())["answers"]["nbody"]
        assert len(answers) == 24
        parts.append("static const U official[]={" + ",".join("0x"+a for a in answers) + "};\n")
        parts.append(CHECK)
    else:
        parts.append(BENCH)
    return "".join(parts)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--emit", type=Path, help="write standalone C programs to a new directory")
    parser.add_argument("--frontend", type=Path, default=ROOT / "build/goodboy-cc")
    parser.add_argument("--candidate", type=Path, help="compare an alternate fighter without changing the submission")
    args = parser.parse_args()
    if args.emit:
        args.emit.mkdir(parents=True)
    with tempfile.TemporaryDirectory(prefix="orbit-") as folder:
        tmp = Path(folder)
        variants = candidates()
        if args.candidate:
            variants["fighter"] = args.candidate.read_text()
        for name in ("states", "orbit3"):
            src = (args.emit or tmp) / (name + ".c")
            src.write_text(generate(args.frontend, tmp, variants, name == "states"))
            if not args.emit:
                exe = tmp / name
                subprocess.run([os.getenv("CC", "cc"), "-std=c11", "-ffp-contract=off", "-fno-math-errno",
                                "-O3", src, "-lm", "-o", exe], check=True)
                subprocess.run([exe], check=True)


HEADER = r"""
#define _POSIX_C_SOURCE 200809L
#include <stdint.h>
#include <stdbool.h>
#include <string.h>
#include <math.h>
#include <stdlib.h>
#include <stdio.h>
#include <time.h>
typedef uint32_t U;
typedef double F;
static inline U roll(U *p) { return *p = *p * 1664525u + 1013904223u; }
static F state[36];
"""

CHECK = r"""
int main(void) {
    U s = 0x14cbab35;
    U limits[] = {0,1,2,3,4,5,11,17,63,127,251,999,4096,5441,20001,65537};
    U seeds[] = {0,1,0xffffffffu,0x80000000u};
    for (U i=0; i<24+64+160; i++) {
        U seed,steps;
        if (i<24) { seed = 2774813107u+i*7919; steps = 20000; }
        else if (i<24+64) { seed = seeds[(i-24)/16]; steps = limits[(i-24)%16]; }
        else { seed = roll(&s); steps = (roll(&s)>>3)%35000; }
        F want[36];
        U answer = 0;
        for (U j=0; j<sizeof(tests)/sizeof(tests[0]); j++) {
            U got = tests[j].run(seed,steps,0);
            if (!j) {
                memcpy(want,state,sizeof state);
                answer = got;
                if (i<24 && got!=official[i]) { printf("bad reference %u\n",i); return 2; }
            } else if (answer!=got || memcmp(want,state,sizeof state)) {
                printf("bad %s %u %u\n",tests[j].name,seed,steps);
                return 1;
            }
        }
    }
    puts("24 official answers and 224 independent trajectories, all 36 doubles match exactly");
}
"""

BENCH = r"""
enum { N=sizeof tests/sizeof tests[0], R=9, Q=24 };
static int cmp(const void *a, const void *b) {
    double x=*(const double*)a, y=*(const double*)b;
    return (x>y)-(x<y);
}
static double now(void) {
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC,&t);
    return t.tv_sec*1e6+t.tv_nsec/1e3;
}
int main(void) {
    U s=920163, seed[Q], expect[Q], order[N];
    double t[N][R];
    for (U i=0; i<N; i++) order[i]=i;
    for (int z=-1; z<R; z++) {
        for (U i=0; i<Q; i++) {
            seed[i]=roll(&s);
            expect[i]=tests[0].run(seed[i],20000,0);
        }
        for (U i=N; i>1; i--) {
            U b=roll(&s)%i, x=order[i-1];
            order[i-1]=order[b];
            order[b]=x;
        }
        for (U n=0; n<N; n++) {
            U i=order[n];
            double begin=now();
            for (U j=0; j<Q; j++) {
                if (tests[i].run(seed[j],20000,0)!=expect[j]) {
                    fprintf(stderr,"wrong answer: %s\n",tests[i].name);
                    return 1;
                }
            }
            double elapsed=(now()-begin)/Q;
            if (z>=0) t[i][z]=elapsed;
        }
    }
    for (U i=0; i<N; i++) {
        printf("%12s",tests[i].name);
        for (U j=0; j<R; j++) printf(" %.1f",t[i][j]);
        qsort(t[i],R,sizeof(double),cmp);
        printf(" | %.1f us\n",t[i][R/2]);
    }
}
"""

if __name__ == "__main__":
    main()
