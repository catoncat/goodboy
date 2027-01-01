#!/usr/bin/env python3
"""Fit a small order policy on this CPU, then time the compiled rule on disjoint data.

Run from the project root. With --replay, refit and summarize a saved CSV without
compiling or timing anything. The external sort workload is never used to fit.
"""
import argparse
import csv
import io
import math
import os
from pathlib import Path
import random
import re
import statistics as stats
import subprocess
import tempfile

SEED = 390271
FIXED = ("radix", "count", "insert", "wide", "runs")
ORDER = ("auto", "legacy", *FIXED)
SOURCE = Path("runtime/order.c")


def examples(part):
    # Different sizes, spans, key multiplicities and RNG streams on either side.
    if part == "official":
        return [(100000, 4096, 4096, 5, 2774813107 + i * 7919) for i in range(24)]
    train = part == "train"
    rng = random.Random(SEED + {"train": 0, "blind": 1, "shift": 2}[part])
    sizes = [8, 24, 64, 192, 768, 3072, 12288, 49152] if train else [13, 41, 104, 359, 1531, 7717, 28001, 62003]
    spans = [19, 384, 7823, 200003, 4294967295] if train else [43, 911, 14009, 1000031, 2147483647]
    layouts = [4] if part == "shift" else [0, 1, 2, 3]
    cases = [(n, w, min(w, max(2, n // repeat)), layout, rng.randrange(1, 2**32))
             for n in sizes for w in spans for layout in layouts
             for repeat in ([1, 8] if train else [2, 13])]
    rng.shuffle(cases)
    return cases


def measure(folder, rule, parts):
    binary = folder / "probe"
    args = [os.getenv("CC", "cc"), "-std=c11", "-O3", "-Wall", "-Wextra", "-Werror",
            "-DRC_ORDER_RULE=" + rule, "tools/probe.c", str(SOURCE), "-o", str(binary)]
    subprocess.run(args, check=True)
    rows = []
    for part in parts:
        cases = examples(part)
        repeats = 5 if part == "official" else 3
        inputs = "".join(" ".join(map(str, (*case, repeats))) + "\n" for case in cases)
        result = subprocess.run([binary, "--learn"], input=inputs, text=True, check=True, stdout=subprocess.PIPE)
        raw = list(csv.DictReader(io.StringIO(result.stdout)))
        if len(raw) != len(cases) * repeats:
            raise ValueError(f"incomplete {part} measurements")
        for i, key in enumerate(cases):
            case = raw[i * repeats:(i + 1) * repeats]
            row = {k: int(case[0][k]) for k in ("n", "span", "levels", "layout", "seed", "width", "monotone")}
            if tuple(row.values())[:5] != key:
                raise ValueError(f"unexpected {part} case {i}")
            rows.append({"part": part, **row, **{a: stats.median(float(r[a]) for r in case) for a in ORDER}})
    return rows


def fit(rows):
    # Cost-sensitive greedy tree. Minimize the sum of log runtimes rather
    # than votes, so a 3x loss matters more than several near ties.
    cuts = [("(sorted || descending)", lambda r: r["monotone"])]
    for name in ("n", "width"):
        values = sorted({r[name] for r in rows})
        for lo, hi in zip(values, values[1:]):
            edge = math.isqrt(lo * hi)
            cuts.append((f"{name} <= {edge}u", lambda r, k=name, v=edge: r[k] <= v))
    for mult in (1, 2, 4, 8, 16, 32):
        cuts.append((f"width <= (uint64_t)n * {mult}", lambda r, m=mult: r["width"] <= m * r["n"]))

    def leaf(subset):
        return min((sum(math.log(r[a]) for r in subset), "RC_ORDER_" + a.upper()) for a in FIXED)

    def grow(subset, depth):
        loss, action = leaf(subset)
        if not depth:
            return action
        best, branch = loss - len(subset) * math.log(1.02), None
        for cond, test in cuts:
            yes, no = [], []
            for row in subset:
                (yes if test(row) else no).append(row)
            if min(len(yes), len(no)) < 8:
                continue
            cost = leaf(yes)[0] + leaf(no)[0]
            if cost < best:
                best, branch = cost, (cond, yes, no)
        if branch is None:
            return action
        cond, yes, no = branch
        return f"({cond} ? {grow(yes, depth-1)} : {grow(no, depth-1)})"

    return grow(rows, 4)


def summary(rows, rule):
    train = [r for r in rows if r["part"] == "train"]
    best = min(FIXED, key=lambda a: stats.geometric_mean(r[a] for r in train))
    print(f"seed {SEED}, {len(train)} train cases, best fixed on train: {best}")
    print(rule)
    for part in ("blind", "shift", "official"):
        subset = [r for r in rows if r["part"] == part]
        fastest = min(FIXED, key=lambda a: stats.geometric_mean(r[a] for r in subset))
        print(f"{part} ({len(subset)}), hindsight best fixed: {fastest}")
        for key in dict.fromkeys(("legacy", best, fastest)):
            ratios = [r[key] / r["auto"] for r in subset]
            print(f"  {key}/auto  geomean {stats.geometric_mean(ratios):.3f}x  "
                  f"median {stats.median(ratios):.3f}x  wins {sum(v>1 for v in ratios)}/{len(ratios)}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    dest = parser.add_mutually_exclusive_group()
    dest.add_argument("--csv", type=Path, help="write median timings in microseconds")
    dest.add_argument("--replay", type=Path, help="refit a recorded sweep")
    parser.add_argument("--install", action="store_true", help="replace the checked-in RC_ORDER_RULE")
    args = parser.parse_args()
    if args.replay:
        with args.replay.open() as f:
            rows = [{k: v if k == "part" else float(v) if k in ORDER else int(v)
                     for k, v in r.items()} for r in csv.DictReader(f)]
        for part in ("train", "blind", "shift", "official"):
            actual = [(r["n"], r["span"], r["levels"], r["layout"], r["seed"])
                      for r in rows if r["part"] == part]
            if actual != examples(part):
                parser.error(f"{part} cases differ from the recorded experiment design")
        rule = fit([r for r in rows if r["part"] == "train"])
    else:
        with tempfile.TemporaryDirectory(prefix="goodboy-order-") as tmp:
            rows = measure(Path(tmp), "RC_ORDER_LEGACY", ["train"])
            rule = fit(rows)
            rows += measure(Path(tmp), rule, ["blind", "shift", "official"])
        if args.csv:
            with args.csv.open("w") as f:
                writer = csv.DictWriter(f, fieldnames=rows[0].keys())
                writer.writeheader()
                writer.writerows(rows)
    summary(rows, rule)
    if args.install:
        src = SOURCE.read_text()
        text, n = re.subn(r"(?m)^#define RC_ORDER_RULE .*$", "#define RC_ORDER_RULE " + rule, src)
        if n != 1:
            raise ValueError("RC_ORDER_RULE not found")
        SOURCE.write_text(text)


if __name__ == "__main__":
    main()
