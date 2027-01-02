#!/usr/bin/env python3
"""Fit locality tests on synthetic sorts, freeze C dispatch, then time unseen layouts."""
import argparse
import csv
import io
import math
from pathlib import Path
import random
import statistics as st
import subprocess
import tempfile

FAMILIES = {"down": "D", "jump": "J", "pages": "P", "pair": "DJ", "full": "DJP", "drop": "JP"}
NAMES = ["shuffle", "few", "local", "blocks", "streams", "zigzag", "short-runs"]


def cases(part):
    if part == "witness":
        return [(49152, 200003, 49152, 0, 1, 2803946615), (49152, 200003, 49152, 1, 1, 2685760959)]
    if part == "train":
        sizes, widths, repeats = [28000, 42800, 60416], [132019, 207073], [1, 4]
        layouts = [(0, 1), (1, 1), (2, 64), (3, 128), (4, 2), (6, 8)]
    else:
        sizes, widths, repeats = [32261, 51307, 71671], [151981, 248309], [1, 3]
        layouts = [(0, 1), (1, 1), (2, 257), (3, 23), (4, 5), (5, 2), (6, 17)]
    rng = random.Random(42377 + (part != "train"))
    out = [(n, w, n // mult, k, b, rng.randrange(1, 2**32)) for n in sizes
           for w in widths for mult in repeats for k, b in layouts]
    rng.shuffle(out)
    return out


def fit(rows, features, depth=2):
    # No n, span, seed or layout available to this learner.
    def leaf(group):
        return min((sum(math.log(r[k]) for r in group), label) for k, label in
                   [("count", "C"), ("wide", "W")])

    best, action = leaf(rows)
    if not depth:
        return action
    best -= math.log(1.01) * len(rows)
    split = None
    for name in features:
        values = sorted({r[name] for r in rows})
        for x, y in zip(values, values[1:]):
            cut = (x + y) // 2
            left, right = [], []
            for r in rows:
                (left if r[name] <= cut else right).append(r)
            if min(len(left), len(right)) < 4:
                continue
            loss = leaf(left)[0] + leaf(right)[0]
            if loss < best:
                best, split = loss, (name, cut, left, right)
    if not split:
        return action
    name, cut, left, right = split
    yes, no = fit(left, features, depth-1), fit(right, features, depth-1)
    return f"({name} <= {cut} ? {yes} : {no})"


def rules(train):
    return {key: fit(train, features) for key, features in FAMILIES.items()}


def measure(path, part, policies):
    flags = [f"-D{k.upper()}={v}" for k, v in policies.items()]
    subprocess.run(["cc", "-std=c11", "-O3", "-Wall", "-Wextra", "-Werror", *flags,
                    "tools/locality_probe.c", "runtime/order.c", "-o", path], check=True)
    batch = cases(part)
    reps = 7 if part == "witness" else 3
    data = "".join(" ".join(map(str, (*x, reps))) + "\n" for x in batch)
    output = subprocess.check_output([path], input=data, text=True)
    raw = list(csv.DictReader(io.StringIO(output)))
    if len(raw) != len(batch) * reps:
        raise ValueError("incomplete trial")
    rows = []
    for i, case in enumerate(batch):
        group = raw[i*reps:(i+1)*reps]
        fields = ("n", "width", "levels", "kind", "block", "seed", "D", "J", "P")
        row = {k: int(group[0][k]) for k in fields}
        if tuple(row.values())[:6] != case:
            raise ValueError("input order mismatch")
        keys = ("auto", "count", "wide", *policies)
        timings = {k: st.median(float(r[k]) for r in group) for k in keys}
        rows.append({"part": part, **row, **timings})
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    flags = parser.add_mutually_exclusive_group()
    flags.add_argument("--csv", type=Path)
    flags.add_argument("--replay", type=Path)
    args = parser.parse_args()
    if args.replay:
        with args.replay.open() as f:
            rows = [{k: v if k == "part" else int(v) if k in ("n", "width", "levels", "kind", "block", "seed", "D", "J", "P")
                     else float(v) for k, v in row.items() if v} for row in csv.DictReader(f)]
        policies = rules([r for r in rows if r["part"] == "train"])
    else:
        with tempfile.TemporaryDirectory(prefix="rc-locality-") as tmp:
            path = Path(tmp) / "test"
            rows = measure(path, "train", {})
            policies = rules(rows)
            for part in ("blind", "witness"):
                rows.extend(measure(path, part, policies))
        if args.csv:
            with args.csv.open("w") as f:
                writer = csv.DictWriter(f, fieldnames=rows[-1].keys())
                writer.writeheader()
                writer.writerows(rows)
    for name, policy in policies.items():
        print(name, policy)
    blind = [r for r in rows if r["part"] == "blind"]
    print("blind, geometric mean time of AUTO / candidate")
    for k in ["count", "wide", *policies]:
        ratios = [r["auto"]/r[k] for r in blind]
        print(f"{k:8} {st.geometric_mean(ratios):.3f}x median {st.median(ratios):.3f} {sum(x>1 for x in ratios)}/{len(ratios)}")
    print("layout        D    J    P    count/wide  AUTO/down  AUTO/jump  AUTO/pages  AUTO/full")
    for i, name in enumerate(NAMES):
        sub = [r for r in blind if r["kind"] == i]
        values = [st.median(r[k] for r in sub) for k in "DJP"]
        ratios = [st.geometric_mean(r[a]/r[b] for r in sub) for a, b in
                  [("count", "wide"), ("auto", "down"), ("auto", "jump"), ("auto", "pages"), ("auto", "full")]]
        print(f"{name:11}", *(f"{v:4.0f}" for v in values), *(f"{v:10.3f}" for v in ratios))
    for r in rows:
        if r["part"] == "witness":
            print("witness", r)


if __name__ == "__main__":
    main()
