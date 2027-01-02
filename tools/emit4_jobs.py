#!/usr/bin/env python3
"""Compare the checked 0.4 frontend before and after the two emitter patches."""
import argparse
import csv
import hashlib
import shutil
from pathlib import Path
from random import Random
from statistics import median
from subprocess import DEVNULL, PIPE, run
from tempfile import TemporaryDirectory

TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parent


def summarize(folder):
    with (folder / "emit-jobs.csv").open(newline="") as stream:
        rows = [row for row in csv.DictReader(stream) if int(row["round"]) > 0]
    before, after = [[float(r[k]) for r in rows] for k in ("B", "FPL")]
    wins = sum(b < a for a, b in zip(before, after))
    print((folder / "emit-jobs-sizes.txt").read_text(), end="")
    print(f"Frontend process CPU medians {median(before):.3f} and {median(after):.3f} ms")
    print(f"FPL faster in {wins}/{len(rows)} pairs")


def experiment(root, jobs, output, work):
    compiler = work / "compiler"
    compiler.mkdir()
    for path in [root / "compiler/frontend.c", *sorted((root / "compiler").glob("*.h"))]:
        shutil.copyfile(path, compiler / path.name)
    corpus = work / "jobs"
    corpus.mkdir()
    for path in sorted(jobs.glob("*.boy")):
        shutil.copyfile(path, corpus / path.name)
    files = sorted(corpus.glob("*.boy"))
    if not files:
        raise SystemExit(f"no .boy programs under {jobs}")
    manifest = []
    for path in [*sorted(compiler.iterdir()), *files]:
        manifest.append(f"{hashlib.sha256(path.read_bytes()).hexdigest()}  {path.relative_to(work)}")
    sizes = [f"source {len(files)} files {sum(x.stat().st_size for x in files)} bytes"]
    variants = ("FPL", "B")
    for name in variants:
        if name == "B":
            for change in ("emit4-self.patch", "emit4.patch"):
                patch = (TOOLS / change).read_bytes()
                # The later buffer escape analysis added a final Expr field.
                # Match that layout without changing the archived 0.3 patches.
                if "struct Effect *born;" in (compiler/"checked.h").read_text():
                    patch = patch.replace(b"UINT32_MAX,0,{0}};", b"UINT32_MAX,0,{0},NULL};")
                run(["patch", "-R", "-f", "-p1"], cwd=work, input=patch, check=True)
            expr = compiler/"expressions.h"
            expr.write_text(expr.read_text().replace("direct_value(TY_F64,", "temporary(TY_F64,"))
        exe = work / name
        run(["cc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror",
             "-I" + str(compiler), TOOLS / "emit4_timer.c", "-o", exe], check=True, timeout=60)
        data = run([exe, *files], stdout=PIPE, stderr=PIPE, check=True, timeout=30).stdout
        sizes.append(f"{name} {len(data)} bytes {len(data.splitlines())} lines")
        run(["cc", "-Werror", "-std=c11", "-ffp-contract=off", "-O0", "-fsyntax-only",
             "-I" + str(root / "stdlib"), "-I" + str(root / "runtime"), "-x", "c", "-"],
            input=data, check=True, timeout=60)
    rng = Random(974)
    orders = [variants, tuple(reversed(variants))] * 10
    rng.shuffle(orders)
    rows = []
    for i, order in enumerate([variants, *orders]):
        row = {"round": i, "first": order[0]}
        for name in order:
            result = run([work / name, *files], stdout=DEVNULL, stderr=PIPE,
                         check=True, timeout=30)
            row[name] = float(result.stderr) / 1000
        rows.append(row)
    output.mkdir(parents=True)
    (output / "emit-jobs-sizes.txt").write_text("\n".join(sizes) + "\n")
    (output / "emit-jobs-sha256.txt").write_text("\n".join(manifest) + "\n")
    with (output / "emit-jobs.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=["round", "first", "B", "FPL"])
        writer.writeheader()
        writer.writerows(rows)
    summarize(output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--read", type=Path)
    action.add_argument("--out", type=Path)
    parser.add_argument("--source", type=Path, default=ROOT)
    parser.add_argument("--jobs", type=Path, default=ROOT / "fighters/goodboy/jobs")
    args = parser.parse_args()
    if args.read:
        summarize(args.read)
    else:
        if args.out.exists():
            parser.error("--out must be a new directory")
        with TemporaryDirectory(prefix="goodboy-emit-jobs-") as scratch:
            experiment(args.source.resolve(), args.jobs.resolve(), args.out.resolve(), Path(scratch))
