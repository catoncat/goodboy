#!/usr/bin/env python3
"""Time one checked translation of the same source tree with two frontends."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from random import Random
from statistics import median
from subprocess import DEVNULL, PIPE, run
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]


def fingerprint(paths):
    digest = sha256()
    for file in paths:
        digest.update(file.name.encode() + b"\0" + sha256(file.read_bytes()).digest())
    return digest.hexdigest()


def experiment(baseline, candidate, work):
    files = sorted((baseline / "fighters/goodboy/jobs").glob("*.boy"))
    if not files:
        raise SystemExit("provide an extracted research tree as baseline")
    results = dict(files=len(files), source_sha256=fingerprint(files),
                   compiler=run(["cc", "--version"], capture_output=True, text=True,
                                check=True).stdout.splitlines()[0])
    for name, tree in (("before", baseline), ("after", candidate)):
        compiler = tree / "compiler"
        exe = work / name
        run(["cc", "-O2", "-Wall", "-Wextra", "-Werror", "-std=c11", "-I", compiler,
             ROOT / "tools/emit4_timer.c", "-o", exe], check=True, timeout=60)
        data = run([exe, *files], capture_output=True, check=True, timeout=30).stdout
        run(["cc", "-std=c11", "-Werror", "-ffp-contract=off", "-fsyntax-only",
             "-I", tree / "stdlib", "-I", tree / "runtime", "-x", "c", "-"],
            input=data, check=True, timeout=60)
        results[name] = dict(bytes=len(data), lines=len(data.splitlines()),
                             frontend_sha256=fingerprint([compiler / "frontend.c",
                                                          *sorted(compiler.glob("*.h"))]))
    orders = [("before", "after"), ("after", "before")] * 10
    Random(974).shuffle(orders)
    pairs = []
    for order in orders:
        row = {"first": order[0]}
        for name in order:
            proc = run([work / name, *files], stdout=DEVNULL, stderr=PIPE, check=True, timeout=30)
            row[name] = float(proc.stderr)
        pairs.append(row)
    for name in ("before", "after"):
        results[name]["median_us"] = median(r[name] for r in pairs)
    results["wins"] = sum(r["after"] < r["before"] for r in pairs)
    results["cpu_us"] = pairs
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path, help="extracted 0.4.0-dev research tree")
    parser.add_argument("--candidate", type=Path, default=ROOT)
    args = parser.parse_args()
    with TemporaryDirectory(prefix="goodboy-emit41-") as temp:
        print(json.dumps(experiment(args.baseline.resolve(), args.candidate.resolve(), Path(temp)),
                         indent=2))
