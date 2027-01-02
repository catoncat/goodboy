#!/usr/bin/env python3
"""Replay bounded, deterministic differential tests against a trusted CompilerBench checkout.

Usage: python3 tools/holdout.py /path/to/leaderboards [build/arena] [build/changed]
The upstream oracle is executed locally. No package installation or network access is needed.
"""

import argparse
import random
import runpy
import subprocess
from pathlib import Path

# Per-argument lower and upper limits. The final case per job uses every upper
# limit. In particular, depth is logarithmic in tree size and matrix work is cubic.
BOUNDS = {
    "mix": ((0, 26000),), "nbody": ((0, 251),), "matrix": ((0, 41),),
    "sieve": ((0, 65001),), "sort": ((0, 8309),), "words": ((0, 3260),),
    "route": ((1, 1021),), "life": ((1, 49), (0, 9)),
    "trees": ((0, 10), (0, 5)), "shapes": ((0, 9701),),
    "lru": ((1, 47), (0, 1153)), "snapshots": ((0, 4097),),
    "parse": ((1, 211), (0, 9)), "vm": ((0, 4999),),
    "markdown": ((0, 181),), "squeeze": ((32, 3277),), "regex": ((0, 653),),
    "bigint": ((0, 173), (0, 5)), "json": ((0, 947),),
    "digest": ((0, 13031), (0, 97)), "csv": ((0, 509),),
    "base64": ((0, 2999),), "dates": ((0, 411),), "files": ((0, 601),),
}

# Exercise loop tails, packing boundaries, parse errors, and repeated requests.
EDGES = {
    "matrix": [1, 3, 7, 8, 9, 15, 16, 17, 31, 32, 33],
    "sieve": [1, 2, 3, 4, 9, 25, 49],
    "sort": [1, 2, 255, 256, 257, 4095, 4096, 4097],
    "words": [1, 7, 8, 9, 10, 11, 65536],
    "route": [2, 5, 256, 257],
    "life": [(w, 3) for w in (1, 2, 3, 15, 16, 17, 31, 32, 33, 48, 64)],
    "trees": [(0, 3), (1, 1), (3, 0)], "shapes": [1, 1023, 1024, 1025],
    "lru": [(1, 37), (2, 61), (8, 8), (8, 9)],
    "snapshots": [1, 2, 7, 8, 9, 15, 16, 17, 10001],
    "parse": [(1, 1), (2, 3), (29, 7)], "vm": [1, 2, 255, 256, 257],
    "markdown": [1, 2, 3], "regex": [1, 2], "json": [1],
    "bigint": [(n, 2) for n in (0, 1, 7, 8, 9, 16, 17, 64, 201)],
    "digest": [(n, 1) for n in (0, 1, 7, 8, 9, 55, 56, 63, 64, 65, 119, 120)],
    "base64": [1, 2, 3, 4, 5, 6], "csv": [1], "files": [1], "dates": [1],
}


def questions(jobs, rng):
    lines = []
    for job in sorted(jobs):
        limits = BOUNDS[job]
        for size in EDGES.get(job, []):
            args = (size,) if isinstance(size, int) else size
            seed = 0 if job == "sieve" else rng.getrandbits(32)
            lines.append(" ".join(map(str, (job, seed, *args))))
        for i in range(12):
            seed = (0, 0xffffffff)[i] if i < 2 else rng.getrandbits(32)
            if i == 0 or i == 11:
                args = [pair[int(i == 11)] for pair in limits]
            else:
                args = [rng.randint(lo, hi) for lo, hi in limits]
            lines.append(" ".join(map(str, (job, seed, *args))))
    rng.shuffle(lines)
    if "snapshots" in jobs:
        # Keep the minimal regression at both ends to catch cross-request state.
        regression = "snapshots 2110910666 1"
        lines = [regression, *lines, regression]
    return lines


def check(binary, lines, oracle, changed):
    answer = oracle["changed" if changed else "answer"]
    wants = [answer(line) for line in lines]
    proc = subprocess.run([binary.resolve()], input="".join(q + "\n" for q in lines),
                          capture_output=True, text=True, timeout=30)
    outputs = proc.stdout.splitlines()
    errors = []
    for line, want, got in zip(lines, wants, outputs):
        if got != want and (changed or not oracle["right"](line, got)):
            errors.append(f"{line}: expected {want}, got {got!r}")
    if proc.returncode or len(outputs) != len(lines):
        next_line = lines[len(outputs)] if len(outputs) < len(lines) else "<EOF>"
        errors.append(f"exit {proc.returncode}, replies {len(outputs)}/{len(lines)}, "
                      f"next request {next_line!r}, stderr {proc.stderr[-500:]!r}")
    if errors:
        raise SystemExit(f"{binary}: {len(errors)} failures\n" + "\n".join(errors[:10]))
    print(f"{binary}: {len(lines)} matched across {len({s.split()[0] for s in lines})} jobs")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("upstream", type=Path, help="trusted CompilerBench checkout")
    parser.add_argument("normal", type=Path, nargs="?", default=Path("build/arena"))
    parser.add_argument("changed", type=Path, nargs="?", default=Path("build/changed"))
    args = parser.parse_args()
    try:
        oracle = runpy.run_path(str(args.upstream / "engine" / "oracle.py"))
        jobs = set(oracle["JOBS"]) | {"mix"}
        changes = set(oracle["CHANGES"])
        if jobs != set(BOUNDS) or len(changes) != 8 or not changes <= jobs:
            parser.error("upstream job list changed, review the holdout limits")
        rng = random.Random(0x5241434345)
        check(args.normal, questions(jobs, rng), oracle, False)
        check(args.changed, questions(changes, rng), oracle, True)
    except (OSError, subprocess.TimeoutExpired) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
