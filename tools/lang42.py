#!/usr/bin/env python3
"""Isolate the 0.4.2 translator changes on a frozen 0.4.1 research tree."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from random import Random
from shutil import copyfile, copytree
from subprocess import run
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
FILES = ("frontend.c", "checked.h", "expressions.h")


def experiment(baseline, work):
    candidate = copytree(baseline / "compiler", work / "compiler")
    for source in FILES:
        copyfile(ROOT / "compiler" / source, candidate / source)
    compilers = []
    for src in (baseline / "compiler", candidate):
        exe = work / f"cc{len(compilers)}"
        run(["cc", "-std=c11", "-Wall", "-Wextra", "-Werror", "-O2",
             src / "frontend.c", "-o", exe], check=True, timeout=60)
        compilers.append(exe)

    def compare(sources):
        outcomes = []
        for exe in compilers:
            p = run([exe, *sources], capture_output=True, timeout=20)
            outcomes.append((p.returncode, p.stdout, p.stderr))
        if outcomes[0] != outcomes[1] or outcomes[0][0] not in (0, 1):
            summary = [(code, sha256(out).hexdigest(), err[:250]) for code, out, err in outcomes]
            raise ValueError(f"Differential failure at {current}: {summary}")
        return outcomes[0]

    root = baseline / "fighters/goodboy"
    jobs = sorted((root / "jobs").glob("*.boy"))
    if not jobs:
        raise SystemExit("Expected an extracted 0.4.1 research tree.")
    changes = [root / "changes" / p.name for p in jobs]
    results = dict(files=len(jobs), seed=42032, accepted=0, rejected=0)
    for current, sources in (("jobs", jobs), ("changed", [p if p.exists() else j
                                                          for p, j in zip(changes, jobs)])):
        code, generated, err = compare(sources)
        if code or err or not generated:
            raise ValueError(f"Failed to translate {current}: {err[:250]}")
        results[current] = dict(bytes=len(generated), sha256=sha256(generated).hexdigest())

    rng = Random(results["seed"])
    edits = (b"", b"\0", b"\x90", b"#", b"==", b".", b"->", b"=>", b"&&", b"&&&",
             b"1.23", b"/*", b"//", b"*/", b"{", b"}", b"\r\n", b'"hi"', b"!=",
             b'"', b"\n\n", b"\t", b"/* }\n { */", b"0", b"1.2.3", b" ", b"\v")
    mutant = work / "mutant.boy"
    for current in range(240):
        i = rng.randrange(len(jobs))
        data = jobs[i].read_bytes()
        start = rng.randrange(len(data))
        end = start + rng.randrange(6)
        mutant.write_bytes(data[:start] + rng.choice(edits) + data[end:])
        code, _, _ = compare([*jobs[:i], mutant, *jobs[i + 1:]])
        results["rejected" if code else "accepted"] += 1
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path, help="extracted 0.4.1 research tree")
    args = parser.parse_args()
    with TemporaryDirectory(prefix="goodboy-lang42-") as temp:
        print(json.dumps(experiment(args.baseline.resolve(), Path(temp)), indent=2))
