#!/usr/bin/env python3
"""Reproduce the v0.3 frontend experiment on a private copy, one process at a time."""
import argparse
import csv
import sys
from pathlib import Path
from random import Random
from statistics import median
from subprocess import DEVNULL, PIPE, run
from tempfile import TemporaryDirectory
from time import perf_counter_ns

TOOLS = Path(__file__).resolve().parent
NAMES = ("B", "F", "P", "L", "FP", "FPL", "FPIL")


def make_cases(src):
    gen=['''fn step$N(x: u32) -> u32 {
    return x * 2951u + $A;
}
job walk$N(start: u32, count: u32) -> u32 {
    let buckets = new u32[37u];
    var x = start;
    var seen = 0u;
    each i in count {
        x = step$N(x + i);
        let pos = (x >> 16u) % len(buckets);
        let v = buckets[pos];
        if v == 0u || v > x {
            buckets[pos] = x + 1u;
            seen = seen + 1u;
        } else {
            buckets[pos] = v + 9u;
        }
    }
    fold h from seen by j in len(buckets) times 219u {
        yield buckets[j] ^ x;
    }
    return h;
}
''','''struct Pair$N { low: int, high: int }
fn narrow$N(a: Pair$N, x: int) -> Pair$N {
    if x < a.low { return Pair$N(x, a.high); }
    if x > a.high { return Pair$N(a.low, x); }
    return a;
}
job range$N(x: u32, n: u32) -> u32 {
    var window = Pair$N(int(x),int(x));
    var scale = 0u;
    each i in n {
        x = (x >> 3u) ^ ((x ^ $A) * 121u);
        window = narrow$N(window, int(x));
        if i % 3u == 0u {
            scale = scale + u32(window.high - window.low);
        }
    }
    return scale ^ u32(window.high * 233 - window.low);
}
''','''job sorting$N(x: u32, n: u32) -> u32 {
    rank keys, places by i in n {
        x = (x + 13u) * 91u + $A;
        yield x >> 21u;
    }
    fold h by j in n times 7u {
        let p = places[j];
        yield keys[p] + p * 17u;
    }
    return h + x;
}
''']
    for i in range(24):
        (src/f'u{i:02}.boy').write_text(gen[i%3].replace('$N',str(i)).replace('$A',str(1181+i*4)+'u'))


def summarize(path):
    with path.open(newline="") as stream:
        reader = csv.DictReader(stream)
        names = reader.fieldnames[1:]
        rows = [row for row in reader if int(row["round"]) > 0]
    print(path.name, "medians (ms)", *(f"{k} {median(float(r[k]) for r in rows):.3f}"
                                     for k in names), flush=True)


def sample(stage, exe, files, cfile, source):
    if stage == "front":
        result = run([exe, *files], stdout=DEVNULL, stderr=PIPE, check=True, timeout=30)
        return float(result.stderr) / 1000
    command = ["cc", "-Werror", "-std=c11", "-ffp-contract=off", "-O0", "-c",
               "-I" + str(source / "stdlib"), "-I" + str(source / "runtime"),
               cfile, "-o", cfile.with_suffix(".o")]
    start = perf_counter_ns()
    run(command, stdout=DEVNULL, stderr=PIPE, check=True, timeout=60)
    return (perf_counter_ns() - start) / 1e6


def experiment(source, output, tmp, quick):
    if not (source / "compiler/frontend.c").is_file():
        raise SystemExit("pass --source pointing to a Goodboy 0.3 source checkout")
    corpus = tmp / "corpus"
    corpus.mkdir()
    make_cases(corpus)
    files = sorted(corpus.glob("*.boy"))
    sizes = [f"source {len(files)} files {sum(x.stat().st_size for x in files)} bytes"]
    variants = ("B", "FPL") if quick else NAMES
    programs = {}
    for name in variants:
        exe, cfile = tmp / f"cc-{name}", tmp / f"out-{name}.c"
        run([sys.executable, "-B", TOOLS / "emit4_variants.py", source / "compiler",
             tmp / name, name], check=True)
        run(["cc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror", "-I" + str(tmp / name),
             TOOLS / "emit4_timer.c", "-o", exe], check=True, timeout=60)
        data = run([exe, *files], stdout=PIPE, stderr=PIPE, check=True, timeout=30).stdout
        cfile.write_bytes(data)
        sizes.append(f"{name} {len(data)} bytes {len(data.splitlines())} lines")
        programs[name] = exe, cfile
    for same in (("B", "F", "P", "FP"), ("L", "FPL")):
        if len({programs[n][1].read_bytes() for n in same if n in programs}) > 1:
            raise SystemExit(f"unexpected output change in {same}")
    output.mkdir(parents=True)
    (output / "emit-sizes.txt").write_text("\n".join(sizes) + "\n")
    print(*sizes, sep="\n", flush=True)
    rng = Random(33)
    for stage, rounds in ([("front", 3), ("clang", 2)] if quick else
                          [("front", 16), ("clang", 6)]):
        path = output / f"emit-{stage}.csv"
        with path.open("w", newline="") as stream:
            rows = csv.DictWriter(stream, fieldnames=["round", *variants])
            rows.writeheader()
            for i in range(rounds):
                values = {"round": i}
                for name in rng.sample(variants, len(variants)):
                    exe, cfile = programs[name]
                    values[name] = sample(stage, exe, files, cfile, source)
                rows.writerow(values)
        summarize(path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--read", type=Path, help="read results without compiling")
    action.add_argument("--out", type=Path, help="create this new directory for results")
    parser.add_argument("--source", type=Path, default=TOOLS.parent / "build/repos/goodboy")
    parser.add_argument("--quick", action="store_true", help="smoke test B and FPL only")
    args = parser.parse_args()
    if args.read:
        print((args.read / "emit-sizes.txt").read_text(), end="")
        for stage in ("front", "clang"):
            summarize(args.read / f"emit-{stage}.csv")
    else:
        if args.out.exists():
            parser.error("--out must be a new directory")
        with TemporaryDirectory(prefix="goodboy-emit-bench-") as scratch:
            experiment(args.source.resolve(), args.out.resolve(), Path(scratch), args.quick)
